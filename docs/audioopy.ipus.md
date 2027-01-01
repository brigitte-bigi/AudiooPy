# audioopy.ipus module

## List of classes

## Class `ChannelSilences`

### Description

*Silence search on a channel of an audio file.*

Silences are stored in a list of (from_pos,to_pos) values, indicating
the frame from which each silence is starting and ending. The rms -
root-mean-square, is estimated in windows of 10 ms by default. The silence
versus sounding intervals are stamped depending on a rms threshold value.
Consecutive silences then sounding intervals are then grouped and compared
to given minimum durations allowing to get tracks.


### Constructor

#### __init__

```python
def __init__(self, channel: Channel, win_len: float=0.01, vagueness: float=0.005):
    """Create a ChannelSilence instance.

    The duration of a window (win_len) is relevant for the estimation of the rms values.
    The maximum value of vagueness is win_len.

    :param channel: (Channel) Input channel object
    :param win_len: (float) Duration of a window for the estimation of the volume values
    :param vagueness: (float) Windows length to estimate the silence boundaries

    """
    self._channel = None
    self._win_len = 0.01
    self._vagueness = 0.0
    self.set_win_length(win_len)
    self._vagueness = min(float(vagueness), self._win_len)
    self.__volume_stats = None
    self.__silences = list()
    self.__threshold = 0
    if channel is not None:
        self.set_channel(channel)
```

*Create a ChannelSilence instance.*

The duration of a window (win_len) is relevant for the estimation of the rms values.
The maximum value of vagueness is win_len.

##### Parameters

- **channel**: (Channel) Input channel object
- **win_len**: (*float*) Duration of a window for the estimation of the volume values
- **vagueness**: (*float*) Windows length to estimate the silence boundaries



### Public functions

#### get_win_length

```python
def get_win_length(self) -> float:
    """Return the window length used to estimate the RMS."""
    return self._win_len
```

*Return the window length used to estimate the RMS.*

#### set_win_length

```python
def set_win_length(self, w: float) -> None:
    """Set a new length of window and perform estimation of volume values.

        It cancels any previous estimation of volume and silence search.
        The vagueness is reduced if it is higher than the new length.

        :param w: (float) between 0.001 and 0.05.
        :raises: ValueError: if w is not a float

        """
    win_len = float(w)
    if ChannelSilences.MIN_WIN_LEN <= win_len <= ChannelSilences.MAX_WIN_LEN:
        self._win_len = win_len
    elif win_len > ChannelSilences.MAX_WIN_LEN:
        self._win_len = ChannelSilences.MAX_WIN_LEN
    else:
        self._win_len = ChannelSilences.MIN_WIN_LEN
    self._vagueness = min(self._vagueness, self._win_len)
    if self._channel is not None:
        self.set_channel(self._channel)
```

*Set a new length of window and perform estimation of volume values.*

It cancels any previous estimation of volume and silence search.
The vagueness is reduced if it is higher than the new length.

##### Parameters

- **w**: (*float*) between 0.001 and 0.05.


##### Raises

- *ValueError*: if w is not a float

#### get_vagueness

```python
def get_vagueness(self) -> float:
    """Return the vagueness value."""
    return self._vagueness
```

*Return the vagueness value.*

#### set_vagueness

```python
def set_vagueness(self, vagueness: float) -> None:
    """Fix the windows length to estimate the boundaries.

        :param vagueness: (float) Maximum value of vagueness is win_len.

        """
    vagueness = float(vagueness)
    if vagueness > 0.0:
        self._vagueness = min(vagueness, self._win_len)
    else:
        self._vagueness = 0.0
```

*Fix the windows length to estimate the boundaries.*

##### Parameters

- **vagueness**: (*float*) Maximum value of vagueness is win_len.

#### get_channel

```python
def get_channel(self) -> Channel:
    """Return the channel."""
    return self._channel
```

*Return the channel.*

#### set_channel

```python
def set_channel(self, channel: Channel) -> None:
    """Set a channel, then reset all previous results.

        :param channel: (Channel) The channel to be used to search for silences
        :raises: TypeError: Given parameter is not a Channel

        """
    if isinstance(channel, Channel) is False:
        raise TypeError('Expected a Channel, got {:s} instead.'.format(str(type(channel))))
    self._channel = channel
    self.__volume_stats = ChannelVolume(channel, self._win_len)
    self.__silences = list()
    self.__threshold = 0
```

*Set a channel, then reset all previous results.*

##### Parameters

- **channel**: (Channel) The channel to be used to search for silences


##### Raises

- *TypeError*: Given parameter is not a Channel

#### get_volstats

```python
def get_volstats(self) -> ChannelVolume | None:
    """Return the RMS values estimated on the channel."""
    return self.__volume_stats
```

*Return the RMS values estimated on the channel.*

#### set_silences

```python
def set_silences(self, silences: list) -> None:
    """Fix manually silences; to be use carefully.

        Assign manually the list of tuples (start, end) of each silence.

        :param silences: (list of tuples (start_pos, end_pos))
        :raises: TypeError: Invalid given parameter

        """
    if isinstance(silences, (list, tuple)) is False:
        raise TypeError('Expected a list, got {:s} instead'.format(str(type(silences))))
    for v in silences:
        if isinstance(v, (list, tuple)) is False:
            raise TypeError('Expected a list or tuple, got {} instead'.format(v))
        try:
            if len(v) != 2:
                raise ValueError
            int(v[0])
            int(v[1])
        except ValueError:
            raise TypeError('Expected a list of 2 int values, got {} instead'.format(v))
    self.__silences = silences
```

*Fix manually silences; to be use carefully.*

Assign manually the list of tuples (start, end) of each silence.

##### Parameters

- **silences**: (*list* of *tuple*s (start_pos, end_pos))


##### Raises

- *TypeError*: Invalid given parameter

#### reset_silences

```python
def reset_silences(self) -> None:
    """Reset silences to an empty list."""
    self.__silences = list()
```

*Reset silences to an empty list.*

#### refine

```python
def refine(self, pos: int, threshold: int, win_length: float=0.005, direction: int=1, max_dur: float=0.0) -> int:
    """Improve the precision of the given position of a silence.

        The window of sound which is the closest to the silence is searched
        around the position. But speech neither starts nor stops suddenly: its
        first and last windows have a volume lower than the threshold. Then,
        the slope of the volumes is followed from the window of sound to the
        silence, during max_dur seconds at most.

        :param pos: (int) Initial position of the silence
        :param threshold: (int) rms threshold value for a silence
        :param win_length: (float) Windows duration to estimate the rms
        :param direction: (int) 1 for the end of a silence, -1 for its beginning
        :param max_dur: (float) Maximum duration of the slope, in seconds
        :return: (int) updated position

        """
    win_length = max(win_length, ChannelSilences.MIN_WIN_LEN)
    delta = int(self.__volume_stats.get_winlen() * self._channel.get_framerate())
    from_pos = max(pos - delta, 0)
    self._channel.seek(from_pos)
    frames = self._channel.get_frames(delta * 2)
    c = Channel(self._channel.get_framerate(), self._channel.get_sampwidth(), frames)
    vol_stats = ChannelVolume(c, win_length)
    if direction == 1:
        for i, v in enumerate(vol_stats):
            if v > threshold:
                new_pos = from_pos + i * int(win_length * self._channel.get_framerate())
                return self.__follow_slope(new_pos, threshold, win_length, direction, max_dur)
    if direction == -1:
        i = len(vol_stats)
        for v in reversed(vol_stats):
            if v > threshold:
                new_pos = from_pos + i * int(win_length * self._channel.get_framerate())
                return self.__follow_slope(new_pos, threshold, win_length, direction, max_dur)
            i -= 1
    return pos
```

*Improve the precision of the given position of a silence.*

The window of sound which is the closest to the silence is searched
around the position. But speech neither starts nor stops suddenly: its
first and last windows have a volume lower than the threshold. Then,
the slope of the volumes is followed from the window of sound to the
silence, during max_dur seconds at most.

##### Parameters

- **pos**: (*int*) Initial position of the silence
- **threshold**: (*int*) rms threshold value for a silence
- **win_length**: (*float*) Windows duration to estimate the rms
- **direction**: (*int*) 1 for the end of a silence, -1 for its beginning
- **max_dur**: (*float*) Maximum duration of the slope, in seconds


##### Returns

- (*int*) updated position

#### extract_tracks

```python
def extract_tracks(self, min_track_dur: float, shift_dur_start: float, shift_dur_end: float) -> list:
    """Return the tracks, deduced from the silences and track constrains.

        Without silences, there is only one track: the whole channel. But there
        is no track if the channel is empty or if all its samples are 0.

        The boundaries are moved to the real beginning and the real end of the
        speech: see refine(). The shift durations are the maximum ones. If a
        shift duration is negative, the tracks are systematically reduced.

        :param min_track_dur: (float) The minimum duration for a track
        :param shift_dur_start: (float) The maximum time to remove to the start bound
        :param shift_dur_end: (float) The maximum time to add to the end boundary
        :return: list of tuples (from_pos,to_pos)

        Duration is in seconds.

        """
    if self._channel is None:
        return []
    tracks = list()
    if len(self.__silences) == 0:
        if self.__volume_stats.max() > 0:
            tracks.append((0, self._channel.get_nframes()))
        return tracks
    delta = int(min_track_dur * self._channel.get_framerate())
    from_pos = 0
    for to_pos, next_from in self.__silences:
        if to_pos - from_pos >= delta:
            shift_from_pos = self.__shift_bound(from_pos, shift_dur_start, direction=1)
            shift_to_pos = self.__shift_bound(to_pos, shift_dur_end, direction=-1)
            tracks.append((int(shift_from_pos), int(shift_to_pos)))
        from_pos = next_from
    to_pos = self._channel.get_nframes()
    if to_pos - from_pos >= delta:
        shift_from_pos = self.__shift_bound(from_pos, shift_dur_start, direction=1)
        tracks.append((int(shift_from_pos), int(to_pos)))
    return tracks
```

*Return the tracks, deduced from the silences and track constrains.*

Without silences, there is only one track: the whole channel. But there
is no track if the channel is empty or if all its samples are 0.

The boundaries are moved to the real beginning and the real end of the
speech: see refine(). The shift durations are the maximum ones. If a
shift duration is negative, the tracks are systematically reduced.

##### Parameters

- **min_track_dur**: (*float*) The minimum duration for a track
- **shift_dur_start**: (*float*) The maximum time to remove to the start bound
- **shift_dur_end**: (*float*) The maximum time to add to the end boundary


##### Returns

- list of tuples(from_pos,to_pos)

Duration is in seconds.

#### fix_threshold_vol

```python
def fix_threshold_vol(self) -> int:
    """Fix automatically the threshold for optimizing tracks/silences search.

        This is an observation of the distribution of rms values.

        :return: (int) volume value, at least 1

        """
    vmin = max(self.__volume_stats.min(), 0)
    vmean = self.__volume_stats.mean()
    vmedian = self.__volume_stats.median()
    vvar = self.__volume_stats.coefvariation()
    if vmedian > vmean:
        logging.warning(' ... Due to unexpected outlier values, the automatic threshold estimation requires the rms distribution to be normalized.')
        vol_stats = ChannelVolume(self._channel, self._win_len)
        vol_stats.normalize_volumes()
        vmean = vol_stats.mean()
        vmedian = vol_stats.median()
        vvar = vol_stats.coefvariation()
        volumes = sorted(vol_stats.volumes())
    else:
        volumes = sorted(self.__volume_stats.volumes())
    logging.info('- rms min={:.2f}'.format(vmin))
    logging.info('- rms mean={:.2f}'.format(vmean))
    logging.info('- rms median={:.2f}'.format(vmedian))
    logging.info('- rms coef. var={:.2f}'.format(vvar))
    vcvar = 1.5 * vvar
    if vmedian > vmean:
        median_index = 0.55 * len(volumes)
        threshold = int(volumes[int(median_index)])
        logging.info(' ... Un-expected audio quality. Threshold with estimator exception 1 - median > mean: {:d}'.format(threshold))
    elif vcvar > vmean:
        if vmedian < vmean * 0.2:
            threshold = int(vmin) + int(vmean - vmedian)
            logging.info(' ... Un-expected audio quality. Threshold with estimator exception 2 - median < 0.2*mean: {:d}'.format(threshold))
        else:
            threshold = int(vmin) + int(0.2 * float(vmean))
            logging.info(' ... Un-expected audio quality. Threshold with estimator exception 3 - vcvar > mean: {:d}'.format(threshold))
    else:
        threshold = int(vmin) + int(vmean - vcvar)
        logging.info('Audio of expected quality. Threshold uses the normal estimator: {:d}'.format(threshold))
    return max(threshold, 1)
```

*Fix automatically the threshold for optimizing tracks/silences search.*

This is an observation of the distribution of rms values.

##### Returns

- (*int*) volume value, at least 1

#### search_silences

```python
def search_silences(self, threshold: int=0) -> int:
    """Search windows with a volume lesser than a given threshold.

        This is then a search for silences. All windows with a volume
        higher than the threshold are considered as tracks and not included
        in the result. Block of silences lesser than min_sil_dur are
        also considered tracks.
        If threshold is set to 0, a value is automatically assigned.

        :param threshold: (int) Expected minimum volume (rms value).
        :return: (int) The actual threshold value

        """
    if self._channel is None:
        return 0
    if threshold == 0:
        threshold = self.fix_threshold_vol()
    self.__threshold = threshold
    self.__silences = list()
    inside = False
    idx_begin = 0
    nframes = int(self.__volume_stats.get_winlen() * self._channel.get_framerate())
    i = 0
    for v in self.__volume_stats:
        if v < threshold:
            if inside is False:
                idx_begin = i
                inside = True
        elif inside is True:
            from_pos = idx_begin * nframes
            to_pos = (i - 1) * nframes
            self.__silences.append((from_pos, to_pos))
            inside = False
        i += 1
    if inside is True:
        start_pos = idx_begin * nframes
        end_pos = self._channel.get_nframes()
        self.__silences.append((start_pos, end_pos))
    self.__filter_silences(2.0 * self._win_len)
    return threshold
```

*Search windows with a volume lesser than a given threshold.*

This is then a search for silences. All windows with a volume
higher than the threshold are considered as tracks and not included
in the result. Block of silences lesser than min_sil_dur are
also considered tracks.
If threshold is set to 0, a value is automatically assigned.

##### Parameters

- **threshold**: (*int*) Expected minimum volume (rms value).


##### Returns

- (*int*) The actual threshold value

#### filter_silences

```python
def filter_silences(self, threshold: int, min_sil_dur: float=0.25) -> int:
    """Filter the current silences.

        :param threshold: (int) Expected minimum volume (rms value)
        :param min_sil_dur: (float) Minimum silence duration in seconds
        :return: (int) Number of silences with the expected minimum duration

        """
    if len(self.__silences) == 0:
        return 0
    if threshold == 0:
        threshold = self.fix_threshold_vol()
    self.__threshold = threshold
    adjusted = list()
    for from_pos, to_pos in self.__silences:
        adjusted_from = self.__adjust_bound(from_pos, threshold, direction=-1)
        adjusted_to = self.__adjust_bound(to_pos, threshold, direction=1)
        adjusted.append((adjusted_from, adjusted_to))
    self.__silences = adjusted
    self.__filter_silences(min_sil_dur)
    return len(self.__silences)
```

*Filter the current silences.*

##### Parameters

- **threshold**: (*int*) Expected minimum volume (rms value)
- **min_sil_dur**: (*float*) Minimum silence duration in seconds


##### Returns

- (*int*) Number of silences with the expected minimum duration

#### filter_silences_from_tracks

```python
def filter_silences_from_tracks(self, min_track_dur: float=0.6) -> None:
    """Filter the given silences to remove very small tracks.

        A removed track is included in the silence around it. There is only
        one silence, during the whole channel, if all the tracks are removed.

        :param min_track_dur: (float) Minimum duration of a track

        """
    if len(self.__silences) < 3:
        return
    tracks = self.extract_tracks(min_track_dur, 0.0, 0.0)
    keep_tracks = list()
    for from_track, to_track in tracks:
        delta = float(to_track - from_track) / float(self._channel.get_framerate())
        if delta >= min_track_dur:
            keep_tracks.append((from_track, to_track))
    filtered_sil = list()
    prev_track_end = 0
    for from_track, to_track in keep_tracks:
        if from_track > prev_track_end:
            filtered_sil.append((int(prev_track_end), int(from_track)))
        prev_track_end = to_track
    to_pos = self._channel.get_nframes()
    if to_pos > prev_track_end:
        filtered_sil.append((int(prev_track_end), int(to_pos)))
    self.__silences = filtered_sil
```

*Filter the given silences to remove very small tracks.*

A removed track is included in the silence around it. There is only
one silence, during the whole channel, if all the tracks are removed.

##### Parameters

- **min_track_dur**: (*float*) Minimum duration of a track



### Private functions

#### _filter_shifted_silences

```python
def _filter_shifted_silences(self, min_sil_dur: float, shift_dur_start: float, shift_dur_end: float) -> None:
    """Remove the silences which are too short between the shifted tracks.

        The boundaries of the silences are not changed: they are shifted by
        extract_tracks(), with the same shift durations.

        :param min_sil_dur: (float) Minimum silence duration in seconds
        :param shift_dur_start: (float) The maximum time to remove to the start bound of a track
        :param shift_dur_end: (float) The maximum time to add to the end boundary of a track

        """
    filtered_sil = list()
    for from_pos, to_pos in self.__silences:
        shift_from_pos = from_pos
        shift_to_pos = to_pos
        if from_pos > 0:
            shift_from_pos = self.__shift_bound(from_pos, shift_dur_end, direction=-1)
        if to_pos < self._channel.get_nframes():
            shift_to_pos = self.__shift_bound(to_pos, shift_dur_start, direction=1)
        duration = float(shift_to_pos - shift_from_pos) / float(self._channel.get_framerate())
        if duration >= min_sil_dur:
            filtered_sil.append((from_pos, to_pos))
    self.__silences = filtered_sil
```

*Remove the silences which are too short between the shifted tracks.*

The boundaries of the silences are not changed: they are shifted by
extract_tracks(), with the same shift durations.

##### Parameters

- **min_sil_dur**: (*float*) Minimum silence duration in seconds
- **shift_dur_start**: (*float*) The maximum time to remove to the start bound of a track
- **shift_dur_end**: (*float*) The maximum time to add to the end boundary of a track



### Protected functions

#### __filter_silences

```python
def __filter_silences(self, min_sil_dur: float=0.25) -> None:
    """Filter the given silences.

        :param min_sil_dur: (float) Minimum silence duration in seconds

        """
    filtered_sil = list()
    for start_pos, end_pos in self.__silences:
        sil_dur = float(end_pos - start_pos) / float(self._channel.get_framerate())
        if sil_dur > min_sil_dur:
            filtered_sil.append((start_pos, end_pos))
    self.__silences = filtered_sil
```

*Filter the given silences.*

##### Parameters

- **min_sil_dur**: (*float*) Minimum silence duration in seconds

#### __adjust_bound

```python
def __adjust_bound(self, pos: int, threshold: int, direction: int=0) -> int:
    """Adjust the position of a silence around a given position.

        Here "around" the position means in a range of 18 windows,
        i.e. 6 before + 12 after the given position.

        :param pos: (int) Initial position of the silence
        :param threshold: (int) RMS threshold value for a silence
        :param direction: (int)
        :return: (int) estimated position

        """
    vagueness = max(self._vagueness, ChannelSilences.MIN_WIN_LEN)
    if vagueness == self._win_len:
        return pos
    if direction not in (-1, 1):
        return pos
    delta = int(1.5 * self.__volume_stats.get_winlen() * self._channel.get_framerate())
    start_pos = int(max(pos - delta, 0))
    self._channel.seek(start_pos)
    frames = self._channel.get_frames(int(delta * 3))
    c = Channel(self._channel.get_framerate(), self._channel.get_sampwidth(), frames)
    vol_stats = ChannelVolume(c, vagueness)
    new_pos = pos
    if direction == 1:
        for idx, v in enumerate(vol_stats):
            shift = idx * int(vagueness * self._channel.get_framerate())
            if v > threshold:
                new_pos = start_pos + int(shift)
                break
    elif direction == -1:
        idx = len(vol_stats)
        for v in reversed(vol_stats):
            if v >= threshold:
                shift = idx * int(vagueness * self._channel.get_framerate())
                new_pos = start_pos + int(shift)
                break
            idx -= 1
    return new_pos
```

*Adjust the position of a silence around a given position.*

Here "around" the position means in a range of 18 windows,
i.e. 6 before + 12 after the given position.

##### Parameters

- **pos**: (*int*) Initial position of the silence
- **threshold**: (*int*) RMS threshold value for a silence
- **direction**: (*int*)


##### Returns

- (*int*) estimated position

#### __shift_bound

```python
def __shift_bound(self, pos: int, shift_dur: float, direction: int) -> int:
    """Return the boundary of a track, moved into the silence.

        :param pos: (int) Position of the boundary between a track and a silence
        :param shift_dur: (float) Maximum duration, or systematic one if negative
        :param direction: (int) 1 for the start of a track, -1 for its end
        :return: (int) Position in the channel

        """
    shift = int(shift_dur * self._channel.get_framerate())
    if shift > 0:
        if self.__threshold == 0:
            self.__threshold = self.fix_threshold_vol()
        vagueness = max(self._vagueness, ChannelSilences.MIN_WIN_LEN)
        new_pos = self.refine(pos, self.__threshold, vagueness, direction, shift_dur)
        if direction == 1:
            shift = min(max(pos - new_pos, 0), shift)
        else:
            shift = min(max(new_pos - pos, 0), shift)
    if direction == 1:
        return max(pos - shift, 0)
    return min(pos + shift, self._channel.get_nframes())
```

*Return the boundary of a track, moved into the silence.*

##### Parameters

- **pos**: (*int*) Position of the boundary between a track and a silence
- **shift_dur**: (*float*) Maximum duration, or systematic one if negative
- **direction**: (*int*) 1 for the start of a track, -1 for its end


##### Returns

- (*int*) Position in the channel

#### __follow_slope

```python
def __follow_slope(self, pos: int, threshold: int, win_length: float, direction: int, max_dur: float) -> int:
    """Return the position where the speech really starts or stops.

        From the window of sound to the silence, the volumes are followed while
        they are falling or higher than the usual volume of the silence.

        :param pos: (int) Boundary of the window of sound, on the side of the silence
        :param threshold: (int) RMS threshold value for a silence
        :param win_length: (float) Windows duration to estimate the rms
        :param direction: (int) 1 for the end of a silence, -1 for its beginning
        :param max_dur: (float) Maximum duration of the slope, in seconds
        :return: (int) Position in the channel

        """
    nframes = int(win_length * self._channel.get_framerate())
    nb_windows = round(max_dur * self._channel.get_framerate()) // nframes
    if direction == 1:
        nb_windows = min(nb_windows, pos // nframes)
    if nb_windows <= 0:
        return pos
    if direction == 1:
        self._channel.seek(pos - nb_windows * nframes)
    else:
        self._channel.seek(max(pos - nframes, 0))
    frames = self._channel.get_frames((nb_windows + 1) * nframes)
    c = Channel(self._channel.get_framerate(), self._channel.get_sampwidth(), frames)
    volumes = ChannelVolume(c, win_length).volumes()
    if direction == 1:
        volumes.reverse()
    floor = self.__silence_volume(pos, threshold, direction)
    idx = 0
    while idx + 1 < len(volumes):
        if volumes[idx + 1] >= volumes[idx] and volumes[idx + 1] <= floor:
            break
        idx += 1
    if idx > 0 and volumes[idx] <= floor:
        idx -= 1
    if direction == 1:
        return pos - idx * nframes
    return min(pos + idx * nframes, self._channel.get_nframes())
```

*Return the position where the speech really starts or stops.*

From the window of sound to the silence, the volumes are followed while
they are falling or higher than the usual volume of the silence.

##### Parameters

- **pos**: (*int*) Boundary of the window of sound, on the side of the silence
- **threshold**: (*int*) RMS threshold value for a silence
- **win_length**: (*float*) Windows duration to estimate the rms
- **direction**: (*int*) 1 for the end of a silence, -1 for its beginning
- **max_dur**: (*float*) Maximum duration of the slope, in seconds


##### Returns

- (*int*) Position in the channel

#### __silence_volume

```python
def __silence_volume(self, pos: int, threshold: int, direction: int) -> float:
    """Return the usual volume of the silence at the given position.

        It is the median of the volumes from the position to the next window
        of sound.

        :param pos: (int) Position of a boundary of the silence
        :param threshold: (int) RMS threshold value for a silence
        :param direction: (int) 1 for the end of a silence, -1 for its beginning
        :return: (float) Median, or the threshold if there is no window of silence

        """
    nframes = int(self.__volume_stats.get_winlen() * self._channel.get_framerate())
    if direction == 1:
        indexes = range(pos // nframes - 1, -1, -1)
    else:
        indexes = range((pos + nframes - 1) // nframes, len(self.__volume_stats))
    silence = list()
    for i in indexes:
        if self.__volume_stats[i] >= threshold:
            break
        silence.append(self.__volume_stats[i])
    if len(silence) == 0:
        return threshold
    return statistics.median(silence)
```

*Return the usual volume of the silence at the given position.*

It is the median of the volumes from the position to the next window
of sound.

##### Parameters

- **pos**: (*int*) Position of a boundary of the silence
- **threshold**: (*int*) RMS threshold value for a silence
- **direction**: (*int*) 1 for the end of a silence, -1 for its beginning


##### Returns

- (*float*) Median, or the threshold if there is no window of silence



### Overloads

#### __len__

```python
def __len__(self) -> int:
    return len(self.__silences)
```



#### __iter__

```python
def __iter__(self):
    for x in self.__silences:
        yield x
```



#### __getitem__

```python
def __getitem__(self, i: int) -> tuple:
    return self.__silences[i]
```





## Class `SearchForIPUs`

### Description

*An automatic silence versus sounding segments segmentation system.*

This segmentation aims at finding IPUs - Inter-Pausal Units, also called
sounding segments, in speech. IPUs are blocks of speech bounded by silent
pauses of more than X ms, and time-aligned on the speech signal.

See the following reference publication:

> Brigitte Bigi, Béatrice Priego-Valverde (2022).
> The automatic search for sounding segments of SPPAS: application to Cheese! corpus.
> Human Language Technology. Challenges for Computer Science and Linguistics, LNAI,
> LNCS 13212, pp. 16-27.
> <https://hal.archives-ouvertes.fr/hal-03697808>


### Constructor

#### __init__

```python
def __init__(self, channel: Channel, win_len: float=0.02):
    """Create a new SearchIPUs instance.

    The class is particularly useful for identifying segments of speech
    bounded by silent pauses.

    Fields:

    - _win_len (inherited): Window length for RMS estimation.
    - _vagueness (inherited): Windows length to refine the silence boundaries estimation.
    - _channel (inherited): Channel instance to use.
    - _min_sil_dur: Minimum duration for a silence.
    - _min_ipu_dur: Minimum duration for an IPU.
    - _max_ipu_dur: Maximum duration for an IPU (0 = no maximum).
    - _vol_threshold: Volume threshold for silence detection.
    - _auto_threshold: Automatically estimated volume threshold for silence detection.
    - _shift_start: Maximum shift value of the start of an IPU.
    - _shift_end: Maximum shift value of the end of an IPU.

    :param channel: (Channel)

    """
    super(SearchForIPUs, self).__init__(channel, win_len, win_len / 4.0)
    self._min_sil_dur = SearchForIPUs.DEFAULT_MIN_SIL_DUR
    self._min_ipu_dur = SearchForIPUs.DEFAULT_MIN_IPU_DUR
    self._max_ipu_dur = SearchForIPUs.DEFAULT_MAX_IPU_DUR
    self._vol_threshold = SearchForIPUs.DEFAULT_VOL_THRESHOLD
    self._auto_threshold = SearchForIPUs.DEFAULT_VOL_THRESHOLD
    self._shift_start = SearchForIPUs.DEFAULT_SHIFT_START
    self._shift_end = SearchForIPUs.DEFAULT_SHIFT_END
```

*Create a new SearchIPUs instance.*

The class is particularly useful for identifying segments of speech
bounded by silent pauses.

Fields:

- _win_len (inherited): Window length for RMS estimation.
- _vagueness (inherited): Windows length to refine the silence boundaries estimation.
- _channel (inherited): Channel instance to use.
- _min_sil_dur: Minimum duration for a silence.
- _min_ipu_dur: Minimum duration for an IPU.
- _max_ipu_dur: Maximum duration for an IPU (0 = no maximum).
- _vol_threshold: Volume threshold for silence detection.
- _auto_threshold: Automatically estimated volume threshold for silence detection.
- _shift_start: Maximum shift value of the start of an IPU.
- _shift_end: Maximum shift value of the end of an IPU.

##### Parameters

- **channel**: (Channel)



### Public functions

#### get_track_data

```python
def get_track_data(self, tracks: list) -> list:
    """Return the audio data of tracks.

        :param tracks: List of tracks. A track is a tuple (start, end).
        :return: List of audio data

        """
    return self.__track_data(tracks)
```

*Return the audio data of tracks.*

##### Parameters

- **tracks**: List of tracks. A track is a tuple(start, end).


##### Returns

- List of audio data

#### get_vol_threshold

```python
def get_vol_threshold(self) -> int:
    """Return the initial volume threshold used to search for silences."""
    return self._vol_threshold
```

*Return the initial volume threshold used to search for silences.*

#### get_effective_threshold

```python
def get_effective_threshold(self) -> int:
    """Return the threshold volume estimated automatically to search for silences."""
    return self._auto_threshold
```

*Return the threshold volume estimated automatically to search for silences.*

#### get_min_sil_dur

```python
def get_min_sil_dur(self) -> float:
    """Return the minimum duration of a silence."""
    return self._min_sil_dur
```

*Return the minimum duration of a silence.*

#### get_min_ipu_dur

```python
def get_min_ipu_dur(self) -> float:
    """Return the minimum duration of an IPU."""
    return self._min_ipu_dur
```

*Return the minimum duration of an IPU.*

#### get_max_ipu_dur

```python
def get_max_ipu_dur(self) -> float:
    """Return the maximum duration of an IPU (0 = no maximum)."""
    return self._max_ipu_dur
```

*Return the maximum duration of an IPU (0 = no maximum).*

#### get_shift_start

```python
def get_shift_start(self) -> float:
    return self._shift_start
```



#### get_shift_end

```python
def get_shift_end(self) -> float:
    return self._shift_end
```



#### set_vol_threshold

```python
def set_vol_threshold(self, vol_threshold: int) -> None:
    """Fix the default minimum volume value to find silences.

        It won't affect the current list of silence values. Use search_sil().

        :param vol_threshold: (int) RMS value

        """
    vol_threshold = int(vol_threshold)
    if vol_threshold < 0:
        self._vol_threshold = SearchForIPUs.DEFAULT_VOL_THRESHOLD
    else:
        self._vol_threshold = vol_threshold
```

*Fix the default minimum volume value to find silences.*

It won't affect the current list of silence values. Use search_sil().

##### Parameters

- **vol_threshold**: (*int*) RMS value

#### set_min_sil

```python
def set_min_sil(self, min_sil_dur: float) -> None:
    """Fix the default minimum duration of a silence.

        :param min_sil_dur: (float) Duration in seconds.
        :raises: ValueError: Invalid given min_sil_dur value.

        """
    min_sil_dur = float(min_sil_dur)
    self._min_sil_dur = max(float(min_sil_dur), SearchForIPUs.MIN_SIL_DUR)
```

*Fix the default minimum duration of a silence.*

##### Parameters

- **min_sil_dur**: (*float*) Duration in seconds.


##### Raises

- *ValueError*: Invalid given min_sil_dur value.

#### set_min_ipu

```python
def set_min_ipu(self, min_ipu_dur: float) -> None:
    """Fix the default minimum duration of an IPU.

        :param min_ipu_dur: (float) Duration in seconds.
        :raises: ValueError: Invalid given min_ipu_dur value.

        """
    min_ipu_dur = float(min_ipu_dur)
    self._min_ipu_dur = max(min_ipu_dur, SearchForIPUs.MIN_IPU_DUR)
```

*Fix the default minimum duration of an IPU.*

##### Parameters

- **min_ipu_dur**: (*float*) Duration in seconds.


##### Raises

- *ValueError*: Invalid given min_ipu_dur value.

#### set_max_ipu

```python
def set_max_ipu(self, max_ipu_dur: float) -> None:
    """Fix the maximum duration of an IPU.

        When a track exceeds this duration, get_tracks() re-segments by
        progressively lowering the minimum silence duration until all tracks
        fit within this limit or no further reduction is possible.

        Set to 0 to disable the maximum (default behaviour).

        :param max_ipu_dur: (float) Maximum duration in seconds; 0 disables.

        """
    max_ipu_dur = float(max_ipu_dur)
    if max_ipu_dur < 0.0:
        self._max_ipu_dur = SearchForIPUs.DEFAULT_MAX_IPU_DUR
    elif 0.0 < max_ipu_dur < self._min_ipu_dur:
        self._max_ipu_dur = self._min_ipu_dur
    else:
        self._max_ipu_dur = max_ipu_dur
```

*Fix the maximum duration of an IPU.*

When a track exceeds this duration, get_tracks() re-segments by
progressively lowering the minimum silence duration until all tracks
fit within this limit or no further reduction is possible.

Set to 0 to disable the maximum (default behaviour).

##### Parameters

- **max_ipu_dur**: (*float*) Maximum duration in seconds; 0 disables.

#### set_shift_start

```python
def set_shift_start(self, s: float) -> None:
    """Fix the maximum shift value of the start of an IPU.

        The boundary is moved to the real beginning of the speech, during this
        duration at most. With a negative value, the IPU is systematically
        reduced.

        :param s: (float) Duration in seconds.
        :raises: ValueError: Invalid given s value.

        """
    s = float(s)
    if -self._min_ipu_dur < s < self._min_sil_dur:
        self._shift_start = s
```

*Fix the maximum shift value of the start of an IPU.*

The boundary is moved to the real beginning of the speech, during this
duration at most. With a negative value, the IPU is systematically
reduced.

##### Parameters

- **s**: (*float*) Duration in seconds.


##### Raises

- *ValueError*: Invalid given s value.

#### set_shift_end

```python
def set_shift_end(self, s: float) -> None:
    """Fix the maximum shift value of the end of an IPU.

        The boundary is moved to the real end of the speech, during this
        duration at most. With a negative value, the IPU is systematically
        reduced.

        :param s: (float) Duration in seconds.

        """
    s = float(s)
    if -self._min_ipu_dur < s < self._min_sil_dur:
        self._shift_end = s
```

*Fix the maximum shift value of the end of an IPU.*

The boundary is moved to the real end of the speech, during this
duration at most. With a negative value, the IPU is systematically
reduced.

##### Parameters

- **s**: (*float*) Duration in seconds.

#### min_channel_duration

```python
def min_channel_duration(self) -> float:
    """Return the minimum duration we expect for a channel."""
    d = max(self._min_sil_dur, self._min_ipu_dur)
    return d + self._shift_start + self._shift_end
```

*Return the minimum duration we expect for a channel.*

#### get_rms_stats

```python
def get_rms_stats(self) -> list:
    """Return min, max, mean, median, stdev of the RMS."""
    vs = self.get_volstats()
    return [vs.min(), vs.max(), vs.mean(), vs.median(), vs.coefvariation()]
```

*Return min, max, mean, median, stdev of the RMS.*

#### get_tracks

```python
def get_tracks(self, time_domain: bool=False) -> list:
    """Return a list of tuples (from,to) of tracks.

        Using this method requires the following members to be fixed:
            - the volume threshold
            - the minimum duration for a silence,
            - the minimum duration for a track,
            - the maximum duration to remove to the start boundary,
            - the maximum duration to add to the end boundary.

        If max_ipu_dur > 0, any track that exceeds it triggers a re-segmentation
        pass (see __segment_with_max_constraint).

        :param time_domain: (bool) Convert from/to values in seconds
        :return: (list of tuples) with (from,to) of the tracks

        """
    self._auto_threshold = self.search_silences(self._vol_threshold)
    tracks = self.__segment_with_max_constraint(self._auto_threshold // 2)
    if time_domain:
        fr = float(self._channel.get_framerate())
        return [(float(s) / fr, float(e) / fr) for s, e in tracks]
    return tracks
```

*Return a list of tuples (from,to) of tracks.*

Using this method requires the following members to be fixed:
- the volume threshold
- the minimum duration for a silence,
- the minimum duration for a track,
- the maximum duration to remove to the start boundary,
- the maximum duration to add to the end boundary.

If max_ipu_dur > 0, any track that exceeds it triggers a re-segmentation
pass (see __segment_with_max_constraint).

##### Parameters

- **time_domain**: (*bool*) Convert from/to values in seconds


##### Returns

- (*list* of *tuple*s) with (from,to) of the tracks



### Protected functions

#### __one_pass

```python
def __one_pass(self, thr: int, min_sil_dur: float) -> list:
    """Filter silences and extract tracks for one min_sil_dur value.

        The minimum duration is the one of the silences between the shifted
        boundaries of the tracks.

        :param thr: (int) RMS threshold for silence boundary adjustment
        :param min_sil_dur: (float) Minimum silence duration for this pass
        :return: (list of tuples) (from_pos, to_pos) of each track

        """
    self.filter_silences(thr, 0.0)
    self._filter_shifted_silences(min_sil_dur, self._shift_start, self._shift_end)
    return self.extract_tracks(self._min_ipu_dur, self._shift_start, self._shift_end)
```

*Filter silences and extract tracks for one min_sil_dur value.*

The minimum duration is the one of the silences between the shifted
boundaries of the tracks.

##### Parameters

- **thr**: (*int*) RMS threshold for silence boundary adjustment
- **min_sil_dur**: (*float*) Minimum silence duration for this pass


##### Returns

- (*list* of *tuple*s) (from_pos, to_pos) of each track

#### __count_long_tracks

```python
def __count_long_tracks(self, tracks: list) -> int:
    """Return the number of tracks whose duration exceeds _max_ipu_dur."""
    framerate = self._channel.get_framerate()
    return sum((1 for fr, to in tracks if (to - fr) / framerate > self._max_ipu_dur))
```

*Return the number of tracks whose duration exceeds _max_ipu_dur.*

#### __segment_with_max_constraint

```python
def __segment_with_max_constraint(self, thr: int) -> list:
    """Filter silences and extract tracks, re-iterating if max_ipu_dur is active.

        When max_ipu_dur > 0 and one or more tracks exceed it, the minimum
        silence duration is lowered by one analysis window and the filter is
        re-applied, until all tracks comply, the duration floor is reached, or
        MAX_RESEGMENT_ITER passes have been made.

        :param thr: (int) RMS threshold passed to filter_silences
        :return: (list of tuples) (from_pos, to_pos) of each track

        """
    current_min_sil_dur = self._min_sil_dur
    tracks = self.__one_pass(thr, current_min_sil_dur)
    if self._max_ipu_dur <= 0.0:
        return tracks
    for _ in range(SearchForIPUs.MAX_RESEGMENT_ITER - 1):
        n_long = self.__count_long_tracks(tracks)
        if n_long == 0:
            return tracks
        new_dur = current_min_sil_dur - self._win_len
        if new_dur < SearchForIPUs.MIN_SIL_DUR:
            logging.warning(' ... Cannot split %d IPU(s) exceeding %.2fs: min_sil_dur is already at the minimum (%.3fs).', n_long, self._max_ipu_dur, current_min_sil_dur)
            return tracks
        current_min_sil_dur = new_dur
        logging.info(' ... %d IPU(s) exceed %.2fs; re-segmenting with min_sil_dur=%.3fs.', n_long, self._max_ipu_dur, current_min_sil_dur)
        self.search_silences(self._auto_threshold)
        tracks = self.__one_pass(thr, current_min_sil_dur)
    n_long = self.__count_long_tracks(tracks)
    if n_long:
        logging.warning(' ... Max re-segmentation iterations (%d) reached; %d IPU(s) still exceed %.2fs.', SearchForIPUs.MAX_RESEGMENT_ITER, n_long, self._max_ipu_dur)
    return tracks
```

*Filter silences and extract tracks, re-iterating if max_ipu_dur is active.*

When max_ipu_dur > 0 and one or more tracks exceed it, the minimum
silence duration is lowered by one analysis window and the filter is
re-applied, until all tracks comply, the duration floor is reached, or
MAX_RESEGMENT_ITER passes have been made.

##### Parameters

- **thr**: (*int*) RMS threshold passed to filter_silences


##### Returns

- (*list* of *tuple*s) (from_pos, to_pos) of each track

#### __track_data

```python
def __track_data(self, tracks: list) -> None:
    """Yield the tracks data: a set of frames for each track.

        :param tracks: (list of tuples) List of (from_pos,to_pos)
        :raises: TypeError: Invalid given tracks
        :raises: ValueError: Invalid frame position

        """
    if self._channel is None:
        return
    for v in tracks:
        try:
            if len(v) != 2:
                raise
            int(v[0])
            int(v[1])
        except:
            raise TypeError('Expected a list of 2 int values, got {} instead'.format(v))
    nframes = self._channel.get_nframes()
    for from_pos, to_pos in tracks:
        if nframes < from_pos:
            if nframes < from_pos - 10:
                raise ValueError('Position %d not in range(%d)' % (from_pos, nframes))
            else:
                from_pos = nframes
        self._channel.seek(from_pos)
        yield self._channel.get_frames(to_pos - from_pos)
```

*Yield the tracks data: a set of frames for each track.*

##### Parameters

- **tracks**: (*list* of *tuple*s) List of (from_pos,to_pos)


##### Raises

- *TypeError*: Invalid given tracks
- *ValueError*: Invalid frame position





~ Created using [Clamming](https://github.com/brigitte-bigi/ClammingPy) version 3.3 ~
