# audioopy module

## List of classes

## Class `AudioPCM`

### Description

*An audio manager.*

Pulse-code modulation (PCM) is a method used to digitally represent
sampled analog signals. A PCM signal is a sequence of digital audio
samples containing the data providing the necessary information to
reconstruct the original analog signal. Each sample represents the
amplitude of the signal at a specific point in time, and the samples
are uniformly spaced in time.
The amplitude is the only information explicitly stored in the sample.

A PCM stream has two basic properties that determine the stream's
fidelity to the original analog signal: the sampling rate, which is the
number of times per second that samples are taken; and the bit depth,
which determines the number of possible digital values that can be used
to represent each sample.

For speech analysis, recommended sampling rate are 16000 (for automatic
analysis) or 48000 (for manual analysis); and recommended sample depths
are 16 per sample.

These variables are user gettable through appropriate methods:
- nchannels -- the number of audio channels
- framerate -- the sampling frequency
- sampwidth -- the number of bytes per audio sample (1, 2 or 4)
- nframes   -- the number of frames
- params    -- parameters of the wave file
- filename  -- the name of the wave file

The audiofp member is assigned by the IO classes (WaveIO only).
It is expected that it can access the following methods:
- readframes()
- writeframes()
- getsampwidth()
- getframerate()
- getnframes()
- getnchannels()
- setpos()
- tell()
- rewind()


### Constructor

#### __init__

```python
def __init__(self):
    """Create a new AudioPCM instance."""
    super(AudioPCM, self).__init__()
    self._audio_fp = None
    self._channels = list()
```

*Create a new AudioPCM instance.*



### Public functions

#### set

```python
def set(self, other):
    """Set from another AudioPCM() instance.

        It can be set either with an audio file pointer, or a list of
        channels or both.

        :param other: (AudioPCM) the other AudioPCM to set

        """
    self._audio_fp = other.get_audiofp()
    self._channels = other.get_channels()
```

*Set from another AudioPCM() instance.*

It can be set either with an audio file pointer, or a list of
channels or both.

##### Parameters

- **other**: (AudioPCM) the other AudioPCM to set

#### get_channels

```python
def get_channels(self):
    """Return the list of uploaded channels.

        :return: (list) channels

        """
    return self._channels
```

*Return the list of uploaded channels.*

##### Returns

- (*list*) channels

#### get_audiofp

```python
def get_audiofp(self):
    """Return the audio file pointer.

        :return: audio file pointer

        """
    return self._audio_fp
```

*Return the audio file pointer.*

##### Returns

- audio file pointer

#### remove_channel

```python
def remove_channel(self, channel):
    """Remove a channel from the list of uploaded channels.

        :param channel: (Channel) the channel to remove

        """
    self._channels.remove(channel)
```

*Remove a channel from the list of uploaded channels.*

##### Parameters

- **channel**: (Channel) the channel to remove

#### pop_channel

```python
def pop_channel(self, idx):
    """Pop a channel at the position given from the list of uploaded channels.

        :param idx: (int) the index of the channel to remove

        """
    idx = int(idx)
    self._channels.pop(idx)
```

*Pop a channel at the position given from the list of uploaded channels.*

##### Parameters

- **idx**: (*int*) the index of the channel to remove

#### insert_channel

```python
def insert_channel(self, idx, channel):
    """Insert a channel at the position given in the list of uploaded channels.

        :param idx: (int) the index where the channel has to be inserted
        :param channel: (Channel) the channel to insert

        """
    idx = int(idx)
    self._channels.insert(idx, channel)
```

*Insert a channel at the position given in the list of uploaded channels.*

##### Parameters

- **idx**: (*int*) the index where the channel has to be inserted
- **channel**: (Channel) the channel to insert

#### get_channel

```python
def get_channel(self, idx):
    """Get an uploaded channel.

        :param idx: (int) the index of the channel to return
        :returns: (Channel)

        """
    idx = int(idx)
    return self._channels[idx]
```

*Get an uploaded channel.*

##### Parameters

- **idx**: (*int*) the index of the channel to return


##### Returns

- (Channel)

#### append_channel

```python
def append_channel(self, channel):
    """Append a channel to the list of uploaded channels.

        :param channel: (Channel) the channel to append
        :return: index of the channel

        """
    self._channels.append(channel)
    return len(self._channels) - 1
```

*Append a channel to the list of uploaded channels.*

##### Parameters

- **channel**: (Channel) the channel to append


##### Returns

- index of the channel

#### extract_channel

```python
def extract_channel(self, index=0):
    """Extract a channel from the Audio File Pointer.

        Append the channel into the list of channels.

        Frames are stored into a Channel() instance.
        Index of the channel in the audio file:
        0 = 1st channel (left); 1 = 2nd channel (right); 2 = 3rd channel...

        :param index: (int) The index of the channel to extract
        :return: the index of the Channel() in the list

        """
    if self._audio_fp is None:
        raise AudioError
    index = int(index)
    if index < 0:
        raise ChannelIndexError(index)
    nc = self.get_nchannels()
    self.seek(0)
    data = self.read_frames(self.get_nframes())
    if nc == 0:
        raise AudioDataError
    if index + 1 > nc:
        raise ChannelIndexError(index)
    if nc == 1:
        channel = Channel(self.get_framerate(), self.get_sampwidth(), data)
        return self.append_channel(channel)
    frames = b''
    sw = self.get_sampwidth()
    for i in range(index * sw, len(data), nc * sw):
        frames += data[i:i + sw]
    channel = Channel(self.get_framerate(), self.get_sampwidth(), frames)
    return self.append_channel(channel)
```

*Extract a channel from the Audio File Pointer.*

Append the channel into the list of channels.

Frames are stored into a Channel() instance.
Index of the channel in the audio file:
0 = 1st channel (left); 1 = 2nd channel (right); 2 = 3rd channel...

##### Parameters

- **index**: (*int*) The index of the channel to extract


##### Returns

- the index of the Channel() in the list

#### extract_channels

```python
def extract_channels(self):
    """Extract all channels from the Audio File Pointer.

        Append the extracted channels to the list of channels.

        """
    if self._audio_fp is None:
        raise AudioError
    nc = self.get_nchannels()
    sw = self.get_sampwidth()
    self.seek(0)
    data = self.read_frames(self.get_nframes())
    if nc == 0:
        raise AudioDataError
    for index in range(nc):
        frames = b''
        for i in range(index * sw, len(data), nc * sw):
            frames = frames + data[i:i + sw]
        channel = Channel(self.get_framerate(), self.get_sampwidth(), frames)
        self.append_channel(channel)
```

*Extract all channels from the Audio File Pointer.*

Append the extracted channels to the list of channels.

#### read

```python
def read(self):
    """Read all frames of the audio file.

        :return: (str) frames

        """
    return self.read_frames(self.get_nframes())
```

*Read all frames of the audio file.*

##### Returns

- (*str*) frames

#### read_frames

```python
def read_frames(self, nframes):
    """Read n frames from the audio file.

        :param nframes: (int) the number of frames to read
        :return: (str) frames

        """
    if self._audio_fp is None:
        raise AudioError
    return self._audio_fp.readframes(nframes)
```

*Read n frames from the audio file.*

##### Parameters

- **nframes**: (*int*) the number of frames to read


##### Returns

- (*str*) frames

#### read_samples

```python
def read_samples(self, nframes):
    """Read the samples from the audio file.

        :param nframes: (int) the number of frames to read
        :return: (list of list) list of samples of each channel

        """
    if self._audio_fp is None:
        raise AudioError
    nframes = int(nframes)
    return AudioConverter().unpack_data(self.read_frames(nframes), self.get_sampwidth(), self.get_nchannels())
```

*Read the samples from the audio file.*

##### Parameters

- **nframes**: (*int*) the number of frames to read


##### Returns

- (*list* of *list*) list of samples of each channel

#### get_sampwidth

```python
def get_sampwidth(self):
    """Return the sample width of the Audio File Pointer.

        :return: (int) sample width of the audio file

        """
    if self._audio_fp is None:
        if len(self._channels) > 0:
            return self._channels[0].get_sampwidth()
        else:
            raise AudioDataError
    return self._audio_fp.getsampwidth()
```

*Return the sample width of the Audio File Pointer.*

##### Returns

- (*int*) sample width of the audio file

#### get_framerate

```python
def get_framerate(self):
    """Return the frame rate of the Audio File Pointer.

        :return: (int) frame rate of the audio file

        """
    if self._audio_fp is None:
        if len(self._channels) > 0:
            return self._channels[0].get_framerate()
        else:
            raise AudioDataError
    return self._audio_fp.getframerate()
```

*Return the frame rate of the Audio File Pointer.*

##### Returns

- (*int*) frame rate of the audio file

#### get_nframes

```python
def get_nframes(self):
    """Return the number of frames of the Audio File Pointer.

        :return: (int) number of frames of the audio file

        """
    if self._audio_fp is None:
        if len(self._channels) > 0:
            return self._channels[0].get_nframes()
        else:
            raise AudioDataError
    return self._audio_fp.getnframes()
```

*Return the number of frames of the Audio File Pointer.*

##### Returns

- (*int*) number of frames of the audio file

#### get_nchannels

```python
def get_nchannels(self):
    """Return the number of channels of the Audio File Pointer.

        :return: (int) number of channels of the audio file

        """
    if self._audio_fp is None:
        if len(self._channels) > 0:
            return len(self._channels)
        else:
            raise AudioDataError
    return self._audio_fp.getnchannels()
```

*Return the number of channels of the Audio File Pointer.*

##### Returns

- (*int*) number of channels of the audio file

#### get_duration

```python
def get_duration(self):
    """Return the duration of the Audio File Pointer.

        :return: (float) duration of the audio file (in seconds)

        """
    if self._audio_fp is None:
        if len(self._channels) > 0:
            return self._channels[0].get_duration()
        else:
            raise AudioDataError
    return float(self.get_nframes()) / float(self.get_framerate())
```

*Return the duration of the Audio File Pointer.*

##### Returns

- (*float*) duration of the audio file (in seconds)

#### rms

```python
def rms(self):
    """Return the root-mean-square of the whole file.

        :return: (float) rms of the audio file

        """
    pos = self.tell()
    self.seek(0)
    a = AudioFrames(self.read_frames(self.get_nframes()), self.get_sampwidth(), self.get_nchannels())
    self.seek(pos)
    return a.rms()
```

*Return the root-mean-square of the whole file.*

##### Returns

- (*float*) rms of the audio file

#### clipping_rate

```python
def clipping_rate(self, factor):
    """Return the clipping rate of the frames.

        :param factor: (float) An interval to be more precise on clipping rate.
        It will consider that all frames outside the interval are clipped.
        Factor has to be between 0 and 1.
        :return: (float)

        """
    pos = self.tell()
    self.seek(0)
    a = AudioFrames(self.read_frames(self.get_nframes()), self.get_sampwidth())
    self.seek(pos)
    return a.clipping_rate(factor)
```

*Return the clipping rate of the frames.*

##### Parameters

- **factor**: (*float*) An interval to be more precise on clipping rate. It will consider that all frames outside the interval are clipped. Factor has to be between 0 and 1.


##### Returns

- (*float*)

#### seek

```python
def seek(self, pos):
    """Fix the reader pointer position.

        :param pos: (int) the position to set.

        """
    if self._audio_fp is None:
        raise AudioError
    try:
        self._audio_fp.setpos(pos)
    except:
        raise Exception('pos {} not in range (0, {}).'.format(pos, self.get_nframes()))
```

*Fix the reader pointer position.*

##### Parameters

- **pos**: (*int*) the position to set.

#### tell

```python
def tell(self):
    """Get the reader pointer position.

        :return: (int) the current position

        """
    if self._audio_fp is None:
        raise AudioError
    return self._audio_fp.tell()
```

*Get the reader pointer position.*

##### Returns

- (*int*) the current position

#### rewind

```python
def rewind(self):
    """Set reader position at the beginning of the file."""
    if self._audio_fp is None:
        raise AudioError
    return self._audio_fp.rewind()
```

*Set reader position at the beginning of the file.*

#### verify_channels

```python
def verify_channels(self):
    """Check that the uploaded channels have the same parameters.

        Check the frame rate, sample width and number of frames.

        :return: (bool)

        """
    mixer = ChannelMixer()
    f = 1.0 / len(self._channels)
    for c in self._channels:
        mixer.append_channel(c, f)
    try:
        mixer.check_channels()
    except MixChannelError:
        return False
    return True
```

*Check that the uploaded channels have the same parameters.*

Check the frame rate, sample width and number of frames.

##### Returns

- (*bool*)

#### open

```python
def open(self, filename):
    """Open an audio file."""
    name = self.__class__.__name__
    raise NotImplementedError('{:s} does not support open().'.format(name))
```

*Open an audio file.*

#### save

```python
def save(self, filename):
    """Save an audio file."""
    name = self.__class__.__name__
    raise NotImplementedError('{:s} does not support save().'.format(name))
```

*Save an audio file.*

#### save_fragments

```python
def save_fragments(self, filename):
    """Save a fragment of an audio file."""
    name = self.__class__.__name__
    raise NotImplementedError('{:s} does not support save_fragments().'.format(name))
```

*Save a fragment of an audio file.*

#### close

```python
def close(self):
    """Close the audio file."""
    if self._audio_fp is None:
        raise AudioError
    self._audio_fp.close()
    self._audio_fp = None
```

*Close the audio file.*



### Overloads

#### __len__

```python
def __len__(self):
    return len(self._channels)
```



#### __iter__

```python
def __iter__(self):
    for x in self._channels:
        yield x
```



#### __getitem__

```python
def __getitem__(self, i):
    return self._channels[i]
```





## Class `AudioFrames`

### Description

*A utility class for audio frames.*

Initially based on audioop (2011-2023), this class is self-implemented
in 02-2024 due to PEP 594 (dead batteries). Actually, 'audioop' is one
of the 19 removed libraries with no proposed alternative.

##### Example

    >>> frames = b'    '
    >>> a = AudioFrames(frames, sampwidth=2, nchannels=1)
    >>> a.rms()
    > 3
    >>> a.minmax()
    > (1,5)

Supported sample width is only either 1 (8bits) or 2 (16bits) or 4 (32bits).

Note that operations such as rms() or mul() make no distinction between
mono and stereo fragments, i.e. all samples are treated equal. If this is
a problem the stereo fragment should be split into two mono fragments first
and recombined later.


### Constructor

#### __init__

```python
def __init__(self, frames=b'', sampwidth=2, nchannels=1):
    """Create an instance.

    :param frames: (str) input frames
    :param sampwidth: (int) sample width of the frames (1, 2 or 4)
    :param nchannels: (int) number of channels in the samples

    """
    sampwidth = int(sampwidth)
    if sampwidth not in [1, 2, 4]:
        raise SampleWidthError(sampwidth)
    nchannels = int(nchannels)
    if nchannels < 1:
        raise ChannelIndexError(nchannels)
    bytes_per_frame = sampwidth * nchannels
    if len(frames) % bytes_per_frame != 0:
        raise NumberFramesError(len(frames), sampwidth, nchannels)
    self._frames = frames
    self._sampwidth = sampwidth
    self._nchannels = nchannels
```

*Create an instance.*

##### Parameters

- **frames**: (*str*) input frames
- **sampwidth**: (*int*) sample width of the frames (1, 2 or 4)
- **nchannels**: (*int*) number of channels in the samples



### Public functions

#### save

```python
def save(self, filename: str, framerate: int):
    """Save the audio frames to a file.

        :param filename: (str) output filename
        :param framerate: (int) frames per second

        """
    f = wave.Wave_write(filename)
    f.setnchannels(self.get_nchannels())
    f.setsampwidth(self.get_sampwidth())
    f.setframerate(framerate)
    try:
        f.writeframes(self._frames)
    finally:
        f.close()
```

*Save the audio frames to a file.*

##### Parameters

- **filename**: (*str*) output filename
- **framerate**: (*int*) frames per second

#### get_minval

```python
@staticmethod
def get_minval(size, signed=True):
    """Return the min value for a given sampwidth.

        :param size: (int) the sampwidth
        :param signed: (bool) if the values will be signed or not
        :raise: SampleWidthError: Invalid given size.
        :return: (int) the min value

        """
    if not signed:
        return 0
    elif size == 1:
        return -128
    elif size == 2:
        return -32768
    elif size == 4:
        return -2147483648
    raise SampleWidthError(size)
```

*Return the min value for a given sampwidth.*

##### Parameters

- **size**: (*int*) the sampwidth
- **signed**: (*bool*) if the values will be signed or not


##### Raises

- *SampleWidthError*: Invalid given size.


##### Returns

- (*int*) the min value

#### get_maxval

```python
@staticmethod
def get_maxval(size, signed=True):
    """Return the max value for a given sampwidth.

        :param size: (int) the sampwidth
        :param signed: (bool) if the values will be signed or not
        :raise: SampleWidthError: Invalid given size.
        :return: (int) the max value

        """
    if signed and size == 1:
        return 127
    elif size == 1:
        return 255
    elif signed and size == 2:
        return 32767
    elif size == 2:
        return 65535
    elif signed and size == 4:
        return 2147483647
    elif size == 4:
        return 4294967295
    raise SampleWidthError(size)
```

*Return the max value for a given sampwidth.*

##### Parameters

- **size**: (*int*) the sampwidth
- **signed**: (*bool*) if the values will be signed or not


##### Raises

- *SampleWidthError*: Invalid given size.


##### Returns

- (*int*) the max value

#### get_nchannels

```python
def get_nchannels(self):
    """Return the number of channels in the frames."""
    return self._nchannels
```

*Return the number of channels in the frames.*

#### get_sampwidth

```python
def get_sampwidth(self):
    """Return the size of the frames in (1, 2, 4)."""
    return self._sampwidth
```

*Return the size of the frames in (1, 2, 4).*

#### get_sample

```python
def get_sample(self, i):
    """Return the value of given sample index.

        :param i: (int) index of the sample to get value
        :return: (int) value
        :raises: IndexError: Invalid sample index.

        """
    start = i * self._sampwidth
    end = start + self._sampwidth
    if end > len(self._frames):
        raise IndexError('Sample index out of range')
    return self.__frame_to_sample(self._frames[start:end])
```

*Return the value of given sample index.*

##### Parameters

- **i**: (*int*) index of the sample to get value


##### Returns

- (*int*) value


##### Raises

- *IndexError*: Invalid sample index.

#### minmax

```python
def minmax(self):
    """Return the minimum and maximum values of all samples in the frames.

        :return: (int, int) Min and max amplitude values, or (0,0) if empty frames.

        """
    if len(self._frames) > 0:
        val_min = self.get_maxval(self._sampwidth)
        val_max = self.get_minval(self._sampwidth)
        for i in range(len(self._frames) // self._sampwidth):
            val = self.get_sample(i)
            if val > val_max:
                val_max = val
            if val < val_min:
                val_min = val
        return (val_min, val_max)
    return (0, 0)
```

*Return the minimum and maximum values of all samples in the frames.*

##### Returns

- (*int*, *int*) Min and max amplitude values, or (0,0) if empty frames.

#### min

```python
def min(self):
    """Return the minimum of the values of all samples in the frames."""
    return self.minmax()[0]
```

*Return the minimum of the values of all samples in the frames.*

#### max

```python
def max(self):
    """Return the maximum of the values of all samples in the frames."""
    return self.minmax()[1]
```

*Return the maximum of the values of all samples in the frames.*

#### absmax

```python
def absmax(self):
    """Return the maximum of the *absolute value* of all samples in the frames."""
    (val_min, val_max) = self.minmax()
    return max(abs(val_min), abs(val_max))
```

*Return the maximum of the *absolute value* of all samples in the frames.*

#### avg

```python
def avg(self):
    """Return the average over all samples in the frames.

        :return: (float) Average value rounded to 2 digits.

        """
    if len(self._frames) == 0:
        return 0
    samples_sum = 0.0
    nb_samples = len(self._frames) / self._sampwidth
    for i in range(int(nb_samples)):
        samples_sum += self.get_sample(i)
    return round(samples_sum / nb_samples, 2)
```

*Return the average over all samples in the frames.*

##### Returns

- (*float*) Average value rounded to 2 digits.

#### rms

```python
def rms(self):
    """Return the root-mean-square of the frames.

        :return: (float) sqrt(sum(S_i^2) / n) rounded to 2 digits

        """
    if len(self._frames) == 0:
        return 0.0
    square_sum = 0.0
    nb_samples = len(self._frames) / self._sampwidth
    for i in range(int(nb_samples)):
        val = self.get_sample(i)
        square_sum += val * val
    return round(math.sqrt(square_sum / nb_samples), 2)
```

*Return the root-mean-square of the frames.*

##### Returns

- (*float*) sqrt(sum(S_i^2) / n) rounded to 2 digits

#### cross

```python
def cross(self):
    """Return the number of zero crossings in frames.

        :return: (int) Number of zero crossing or -1 if empty frames

        """
    n_cross = -1
    prev_val = 17
    for i in range(len(self._frames) // self._sampwidth):
        val = self.get_sample(i) < 0
        if val != prev_val:
            n_cross += 1
        prev_val = val
    return n_cross
```

*Return the number of zero crossings in frames.*

##### Returns

- (*int*) Number of zero crossing or -1 if empty frames

#### clip

```python
def clip(self, factor=0.5):
    """Return the number of frames with a value higher than the one of the factor.

        :param factor: (float) All frames outside the interval are clipped.
        :return: (int)

        """
    max_val = int(AudioFrames.get_maxval(self._sampwidth) * float(factor))
    min_val = int(AudioFrames.get_minval(self._sampwidth) * float(factor))
    n_clip = 0
    for i in range(len(self._frames) // self._sampwidth):
        val = self.get_sample(i)
        if val >= max_val or val <= min_val:
            n_clip += 1
    return n_clip
```

*Return the number of frames with a value higher than the one of the factor.*

##### Parameters

- **factor**: (*float*) All frames outside the interval are clipped.


##### Returns

- (*int*)

#### clipping_rate

```python
def clipping_rate(self, factor=0.5):
    """Return the clipping rate of the frames.

        Percentage of samples with a value higher than the one corresponding
        to the factor. Factor has to be between 0 and 1.

        :param factor: (float) All frames outside the interval are clipped.
        :return: (float) clipping rate value. To be multiplied by 100 to get the percentage!

        """
    if len(self._frames) == 0:
        return 0.0
    return float(self.clip(factor)) / (len(self._frames) // self._sampwidth)
```

*Return the clipping rate of the frames.*

Percentage of samples with a value higher than the one corresponding
to the factor. Factor has to be between 0 and 1.

##### Parameters

- **factor**: (*float*) All frames outside the interval are clipped.


##### Returns

- (*float*) clipping rate value. To be multiplied by 100 to get the percentage!

#### get_frames

```python
def get_frames(self):
    """Return the stored frames."""
    return self._frames
```

*Return the stored frames.*

#### byteswap

```python
def byteswap(self):
    """Converts big-endian samples to little-endian and vice versa."""
    try:
        import audioop
        audioop.byteswap(self._frames, self._sampwidth)
    except ModuleNotFoundError:
        raise NotImplementedError
```

*Converts big-endian samples to little-endian and vice versa.*

#### findfactor

```python
def findfactor(self, reference):
    """Return a factor F such that rms(add(mul(reference, -F))) is minimal.

        Estimates the factor with which you should multiply reference to make
        it match as well as possible to the frames.

        """
    try:
        import audioop
        audioop.findfactor(self._frames, reference)
    except ModuleNotFoundError:
        raise NotImplementedError
```

*Return a factor F such that rms(add(mul(reference, -F))) is minimal.*

Estimates the factor with which you should multiply reference to make
it match as well as possible to the frames.

#### reverse

```python
def reverse(self):
    """Reverse the samples in the frames."""
    try:
        import audioop
        audioop.reverse(self._frames, self._sampwidth)
    except ModuleNotFoundError:
        raise NotImplementedError
```

*Reverse the samples in the frames.*

#### mul

```python
def mul(self, factor):
    """Return frames for which all samples are multiplied by factor.

        All samples in the original frames are multiplied by the floating-point
        value factor. Samples are truncated in case of overflow.

        :param factor: (float) the factor which will be applied to each sample.
        :return: (bytes) converted frames

        """
    if len(self._frames) == 0:
        return b''
    factor = float(factor)
    val_min = self.get_minval(self._sampwidth)
    val_max = self.get_maxval(self._sampwidth)
    mul_frames = self.__zero_frames()
    for i in range(len(self._frames) // self._sampwidth):
        val = float(self.get_sample(i))
        mul_val = max(val_min, min(val_max, int(val * factor)))
        mul_frames[i] = self.__sample_to_frame(mul_val)
    return b''.join(mul_frames)
```

*Return frames for which all samples are multiplied by factor.*

All samples in the original frames are multiplied by the floating-point
value factor. Samples are truncated in case of overflow.

##### Parameters

- **factor**: (*float*) the factor which will be applied to each sample.


##### Returns

- (*bytes*) converted frames

#### bias

```python
def bias(self, value):
    """Return frames that is the original ones with a bias added to each sample.

        All samples in the original frames are summed with the given value.
        Samples are truncated in case of overflow.

        :param value: (int) the bias which will be applied to each sample.
        :return: (str) converted frames

        """
    if len(self._frames) == 0:
        return b''
    value = int(value)
    val_min = self.get_minval(self._sampwidth)
    val_max = self.get_maxval(self._sampwidth)
    mul_frames = self.__zero_frames()
    for i in range(len(self._frames) // self._sampwidth):
        val = self.get_sample(i)
        mul_val = max(val_min, min(val_max, val + value))
        mul_frames[i] = self.__sample_to_frame(mul_val)
    return b''.join(mul_frames)
```

*Return frames that is the original ones with a bias added to each sample.*

All samples in the original frames are summed with the given value.
Samples are truncated in case of overflow.

##### Parameters

- **value**: (*int*) the bias which will be applied to each sample.


##### Returns

- (*str*) converted frames

#### change_sampwidth

```python
def change_sampwidth(self, size):
    """Return frames with the given number of bytes.

        :param size: (int) new sample width of the frames.
            (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)
        :return: (bytes) converted frames

        """
    if size not in (1, 2, 4):
        raise SampleWidthError(size)
    zero_byte = b'\x00' * size
    size_frames = [zero_byte] * (len(self._frames) // self._sampwidth)
    for i in range(len(self._frames) // self._sampwidth):
        val = self.get_sample(i)
        val = val << (4 - self._sampwidth) * 8
        if size == 2:
            size_frames[i] = struct.pack('<h', val >> 16)
        elif size == 4:
            size_frames[i] = struct.pack('<l', val)
        elif size == 1:
            size_frames[i] = struct.pack('<b', val >> 24)
    return b''.join(size_frames)
```

*Return frames with the given number of bytes.*

##### Parameters

- **size**: (*int*) new sample width of the frames. (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)


##### Returns

- (*bytes*) converted frames

#### resample

```python
def resample(self, in_rate, out_rate=16000):
    """Return re-sampled frames with the given new framerate.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to
        :return: (bytes) the resampled audio frames.
        :raise: FrameRateError: invalid given in_rate
        :raise: FrameRateError: invalid given out_rate
        :raise: NotImplementedError: can't resample from in_rate to out_rate

        """
    if len(self._frames) == 0:
        return b''
    in_rate = int(in_rate)
    out_rate = int(out_rate)
    if in_rate < 8000:
        raise FrameRateError(in_rate)
    if out_rate < 8000:
        raise FrameRateError(out_rate)
    if in_rate == out_rate:
        return self._frames
    try:
        frames = self._re_sample(in_rate, out_rate)
        return frames
    except NotImplementedError as e:
        logging.warning("Deprecated. Since 'audioop' is removed of the Python standard library, re-sampling is not fully available from Python 3.13. ")
        try:
            import audioop
            return audioop.ratecv(self._frames, self._sampwidth, self._nchannels, in_rate, out_rate, None)[0]
        except ModuleNotFoundError:
            raise e
```

*Return re-sampled frames with the given new framerate.*

##### Parameters

- **in_rate**: (*int*) The original sample rate of the audio frames
- **out_rate**: (*int*) The desired sample rate to resample the audio frames to


##### Returns

- (*bytes*) the resampled audio frames.


##### Raises

- *FrameRateError*: invalid given in_rate
- *FrameRateError*: invalid given out_rate
- *NotImplementedError*: can't resample from in_rate to out_rate



### Private functions

#### _re_sample

```python
def _re_sample(self, in_rate, out_rate):
    """Do re-sampling, or not if in a not implemented condition.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to
        :return: (bytes) the resampled audio frames.

        """
    in_nsamples = len(self._frames) // self._sampwidth
    out_nsamples = math.ceil(float(len(self._frames)) / float(self._sampwidth) * float(out_rate) / float(in_rate))
    if in_nsamples == 0:
        return b''
    if AudioFrames._re_sample_valid_16kHz_rates(in_rate, out_rate) is False:
        frames_out = self._ratecv(in_rate, out_rate, in_nsamples, out_nsamples)
    else:
        frames_out = self._re_sample_for_down16kHz(in_rate, out_rate, in_nsamples, out_nsamples)
    return b''.join(frames_out)
```

*Do re-sampling, or not if in a not implemented condition.*

##### Parameters

- **in_rate**: (*int*) The original sample rate of the audio frames
- **out_rate**: (*int*) The desired sample rate to resample the audio frames to


##### Returns

- (*bytes*) the resampled audio frames.

#### _ratecv

```python
def _ratecv(self, in_rate, out_rate, in_nsamples, out_nsamples, state=None, weightA=1, weightB=0):
    """Interpolate input samples to produce output samples.

        This method is a python implementation of the audioop.ratecv function.
        This function adjusts the rate of audio samples by interpolating the samples
        from an input number of samples (in_nsamples) to an output number of samples
        (out_nsamples). It also performs a simple digital filter using the weights
        `weightA` and `weightB`.

        Known bug: the first frame is not properly interpolated.

        :param in_nsamples: (int) The total number of input samples
        :param out_nsamples: (int) The desired number of output samples
        :return: (list of bytes) Resampled audio frames

        """
    if in_rate * out_rate * in_nsamples * out_nsamples == 0:
        raise ValueError('Unexpected zero rate.')
    if weightA < 1 or weightB < 0:
        raise ValueError('weightA should be >= 1, weightB should be >= 0')
    gcd_rates = gcd(in_rate, out_rate)
    in_n = in_rate // gcd_rates
    in_nsamples = min(in_n, in_nsamples)
    out_n = out_rate // gcd_rates
    out_nsamples = min(out_n, out_nsamples)
    bytes_per_frame = self._sampwidth * self._nchannels
    if len(self._frames) % bytes_per_frame != 0:
        raise ValueError('Fragment is not a whole number of frames')
    num_frames = len(self._frames) // bytes_per_frame
    if state is None:
        prev_i = [0] * self._nchannels
        cur_i = [0] * self._nchannels
    else:
        if not isinstance(state, tuple):
            raise TypeError('State must be a tuple or None')
        if len(state) != self._nchannels:
            raise ValueError('State tuple size must match number of channels')
        (prev_i, cur_i) = zip(*state)
        prev_i = list(prev_i)
        cur_i = list(cur_i)
    output_length = math.ceil(num_frames * out_nsamples / in_nsamples)
    zero_byte = b'\x00' * self._sampwidth
    output_frames = [zero_byte] * output_length
    input_idx = 0
    output_idx = 0
    d_accumulator = -in_nsamples
    while input_idx < num_frames:
        while d_accumulator < 0:
            for chan in range(self._nchannels):
                prev_i[chan] = cur_i[chan]
                first_frame = input_idx * bytes_per_frame
                last_frame = input_idx * bytes_per_frame + (chan + 1) * self._sampwidth
                frame = self._frames[first_frame:last_frame]
                try:
                    if len(frame) > 0:
                        cur_i[chan] = self.__frame_to_sample(frame)
                        cur_i[chan] = (weightA * cur_i[chan] + weightB * prev_i[chan]) // (weightA + weightB)
                except:
                    pass
            input_idx += 1
            d_accumulator += out_nsamples
        while d_accumulator >= 0:
            for chan in range(self._nchannels):
                val = round((prev_i[chan] * d_accumulator + cur_i[chan] * (out_nsamples - d_accumulator)) / out_nsamples)
                try:
                    output_frames[output_idx] = self.__sample_to_frame(val)
                except IndexError:
                    pass
                output_idx += 1
            d_accumulator -= in_n
    return output_frames
```

*Interpolate input samples to produce output samples.*

This method is a python implementation of the audioop.ratecv function.
This function adjusts the rate of audio samples by interpolating the samples
from an input number of samples (in_nsamples) to an output number of samples
(out_nsamples). It also performs a simple digital filter using the weights
`weightA` and `weightB`.

Known bug: the first frame is not properly interpolated.

##### Parameters

- **in_nsamples**: (*int*) The total number of input samples
- **out_nsamples**: (*int*) The desired number of output samples


##### Returns

- (*list* of *bytes*) Resampled audio frames

#### _re_sample_valid_16kHz_rates

```python
@staticmethod
def _re_sample_valid_16kHz_rates(in_rate, out_rate):
    """Check if given frame rates are supported for simple re-sampling.

        :return: (bool) False if interpolation needed

        """
    if in_rate < out_rate:
        return False
    if out_rate != 16000:
        return False
    if in_rate not in (192000, 96000, 48000, 32000, 16000):
        return False
    return True
```

*Check if given frame rates are supported for simple re-sampling.*

##### Returns

- (*bool*) False if interpolation needed

#### _re_sample_for_down16kHz

```python
def _re_sample_for_down16kHz(self, in_rate, out_rate, in_nsamples, out_nsamples):
    """Do re-sampling to 16kHz from a multiple.

        Get actual frames, turn into samples, and reduce into the new expected
        number of samples. Implemented solution algorithm is:

        1. add "in_n" samples into a buffer from frames;
        2. reduce the buffer to "out_n" samples;
        3. Go to 1. until the end of the frames is reached.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to (expected 16kHz)
        :param in_nsamples: (int) The number of samples required for re-sampling
        :param out_nsamples: (int) The number of re-sampled samples
        :return: (bytes) the resampled audio frames.

        """
    gcd_rates = gcd(in_rate, out_rate)
    in_n = in_rate // gcd_rates
    in_n = min(in_n, in_nsamples)
    out_n = out_rate // gcd_rates
    out_n = min(out_n, out_nsamples)
    zero_byte = b'\x00' * self._sampwidth
    size_frames = [zero_byte] * out_nsamples
    in_buffer = [0] * in_n
    cur_n = 0
    i = 0
    while i < in_nsamples:
        in_buffer[cur_n] = self.get_sample(i)
        cur_n = cur_n + 1
        i = i + 1
        if cur_n == in_n or i == in_nsamples:
            if cur_n == in_n and in_n % out_n == 0:
                out_buffer = self._down_sample(in_buffer, out_n)
            else:
                while in_n % out_n != 0:
                    in_n += 1
                    in_buffer.append(in_buffer[cur_n - 1])
                while cur_n < in_n:
                    in_buffer[cur_n] = in_buffer[cur_n - 1]
                    cur_n = cur_n + 1
                    i = i + 1
                out_buffer = self._down_sample(in_buffer, out_n)
            for x in range(len(out_buffer)):
                val = out_buffer[x]
                size_frames[i // in_n - 1 + x] = self.__sample_to_frame(val)
            cur_n = 0
    return size_frames
```

*Do re-sampling to 16kHz from a multiple.*

Get actual frames, turn into samples, and reduce into the new expected
number of samples. Implemented solution algorithm is:

1. add "in_n" samples into a buffer from frames;
2. reduce the buffer to "out_n" samples;
3. Go to 1. until the end of the frames is reached.

##### Parameters

- **in_rate**: (*int*) The original sample rate of the audio frames
- **out_rate**: (*int*) The desired sample rate to resample the audio frames to (expected 16kHz)
- **in_nsamples**: (*int*) The number of samples required for re-sampling
- **out_nsamples**: (*int*) The number of re-sampled samples


##### Returns

- (*bytes*) the resampled audio frames.

#### _down_sample

```python
@staticmethod
def _down_sample(samples, n):
    """Reduce the given samples to n items.

        Down-sample is not applicable if not len(samples) % n.

        :param samples: (list) List of sample values
        :param n: number of expected sample values in the returned list
        :return: (list) reduced list of samples

        """
    if len(samples) % n == 0:
        down = [0] * n
        step = len(samples) // n
        buffer = list()
        cur = 0
        for i in range(len(samples) + 1):
            if len(buffer) == step:
                down[cur] = int(sum(buffer) / len(buffer))
                buffer = list()
                cur = cur + 1
            if i < len(samples):
                buffer.append(samples[i])
    else:
        raise NotImplementedError('Down-sample is not applicable {:d}%{:d} != 0.'.format(len(samples), n))
    return down
```

*Reduce the given samples to n items.*

Down-sample is not applicable if not len(samples) % n.

##### Parameters

- **samples**: (*list*) List of sample values
- **n**: number of expected sample values in the returned list


##### Returns

- (*list*) reduced list of samples



### Protected functions

#### __frame_to_sample

```python
def __frame_to_sample(self, frame):
    """Unpack a frame into its sample value.

        Make no distinction between mono and stereo frames.

        :param frame: (bytes) Frames with a length equal to the sample width (1, 2 or 4).
        :raise: SampleWidthError: if len(frame) != sample width
        :return: (int) value or 0

        """
    if self._sampwidth == 2 and len(frame) == 2:
        return struct.unpack('<%uh' % 1, frame)[0]
    elif self._sampwidth == 1 and len(frame) == 1:
        return struct.unpack('<%ub' % 1, frame)[0]
    elif self._sampwidth == 4 and len(frame) == 4:
        return struct.unpack('<%ul' % 1, frame)[0]
    raise SampleWidthError(len(frame))
```

*Unpack a frame into its sample value.*

Make no distinction between mono and stereo frames.

##### Parameters

- **frame**: (*bytes*) Frames with a length equal to the sample width (1, 2 or 4).


##### Raises

- *SampleWidthError*: if len(frame) != sample width


##### Returns

- (*int*) value or 0

#### __sample_to_frame

```python
def __sample_to_frame(self, sample):
    """Pack a sample value into a frame.

        Make no distinction between mono and stereo frames.

        :param sample: Sample value
        :return: (bytes) Frame

        """
    if isinstance(sample, int) is False:
        raise TypeError('Given sample must be an integer. Got {}'.format(type(sample)))
    if self._sampwidth == 2:
        return struct.pack('<h', sample)
    elif self._sampwidth == 4:
        return struct.pack('<l', sample)
    elif self._sampwidth == 1:
        return struct.pack('<b', sample)
    return b''
```

*Pack a sample value into a frame.*

Make no distinction between mono and stereo frames.

##### Parameters

- **sample**: Sample value


##### Returns

- (*bytes*) Frame

#### __zero_frames

```python
def __zero_frames(self):
    """Return a list of frames with 0 bytes values."""
    zero_byte = b'\x00' * self._sampwidth
    return [zero_byte] * (len(self._frames) // self._sampwidth)
```

*Return a list of frames with 0 bytes values.*



### Overloads

#### __len__

```python
def __len__(self):
    return len(self._frames) // self._sampwidth
```





## Class `AudioConverter`

### Description

*A utility to convert data formats.*




### Constructor

#### __init__

```python
def __init__(self):
    """Create an AudioConverter instance."""
    pass
```

*Create an AudioConverter instance.*



### Public functions

#### unpack_data

```python
@staticmethod
def unpack_data(frames, samples_width, nchannels=1):
    """Turn frames into samples.

        Unpack the data frames depending on their sample width.

        :param frames: (str) Audio frames
        :param samples_width: (int)
        :param nchannels: (int) number of channels in the frames

        """
    samples_width = int(samples_width)
    if samples_width == 4:
        data = list(struct.unpack('<%ul' % (len(frames) // 4), frames))
    elif samples_width == 2:
        data = list(struct.unpack('<%uh' % (len(frames) // 2), frames))
    elif samples_width == 1:
        tmp_data = struct.unpack('%uB' % len(frames), frames)
        data = [s - 128 for s in tmp_data]
    else:
        raise SampleWidthError(samples_width)
    samples = list()
    if nchannels > 1:
        for i in range(nchannels):
            samples.append([data[j] for j in range(i, len(data), nchannels)])
    else:
        samples.append(list(data))
    return samples
```

*Turn frames into samples.*

Unpack the data frames depending on their sample width.

##### Parameters

- **frames**: (*str*) Audio frames
- **samples_width**: (*int*)
- **nchannels**: (*int*) number of channels in the frames

#### samples2frames

```python
@staticmethod
def samples2frames(samples, samples_width, nchannels=1):
    """Turn samples into frames.

        :param samples: (int[][]) samples list,
        first index is the index of the channel, second is the index of the sample.
        :param samples_width: (int) sample width of the frames.
        :param nchannels: (int) number of channels in the samples
        :return: (bytes) frames

        """
    samples_width = int(samples_width)
    nchannels = int(nchannels)
    if nchannels < 1:
        raise ChannelIndexError(nchannels)
    nframes = len(samples[0])
    frames = b''
    if samples_width == 4:
        for i in range(nframes):
            for j in range(nchannels):
                frames += struct.pack('<l', samples[j][i])
        return frames
    if samples_width == 2:
        for i in range(nframes):
            for j in range(nchannels):
                frames += struct.pack('<h', samples[j][i])
        return frames
    if samples_width == 1:
        for i in range(nframes):
            for j in range(nchannels):
                frames += struct.pack('<b', samples[j][i])
        return frames
    raise SampleWidthError(samples_width)
```

*Turn samples into frames.*

##### Parameters

- **samples**: (*int*[][]) samples list, first index is the index of the channel, second is the index of the sample.
- **samples_width**: (*int*) sample width of the frames.
- **nchannels**: (*int*) number of channels in the samples


##### Returns

- (*bytes*) frames

#### hz2mel

```python
@staticmethod
def hz2mel(value):
    """Return the equivalent value in a mel scale, from a frequency value.

        Mel is a unit of pitch proposed by Stevens, Volkmann and Newmann in
        1937. The mel scale is a scale of pitches judged by listeners to be
        equal in distance one from another.
        The name mel comes from the word melody to indicate that the scale
        is based on pitch comparisons.

        :param value: (int|float) the value to convert
        :return: (int) the value in mel

        """
    return 2595 * math.log10(1.0 + float(value) / 700.0)
```

*Return the equivalent value in a mel scale, from a frequency value.*

Mel is a unit of pitch proposed by Stevens, Volkmann and Newmann in
1937. The mel scale is a scale of pitches judged by listeners to be
equal in distance one from another.
The name mel comes from the word melody to indicate that the scale
is based on pitch comparisons.

##### Parameters

- **value**: (*int*|*float*) the value to convert


##### Returns

- (*int*) the value in mel

#### mel2hz

```python
@staticmethod
def mel2hz(value):
    """Return the equivalent value in frequency, from a mel value.

        :param value: (int) the value in mel to convert
        :return: (int) the value in dB

        """
    return round(700 * (10 ** (float(value) / 2595) - 1), 2)
```

*Return the equivalent value in frequency, from a mel value.*

##### Parameters

- **value**: (*int*) the value in mel to convert


##### Returns

- (*int*) the value in dB

#### amp2db

```python
@staticmethod
def amp2db(value: int):
    """Return the equivalent value in a dB scale, from an amplitude value.

        Decibels express a power ratio, not an amount. They tell how many times
        more (positive dB) or less (negative dB) but not how much in absolute terms.
        Decibels are logarithmic, not linear.
        Doubling of the value leads to an increase of 6.02dB.

        :param value: (int) the amplitude value to convert
        :return: (float) the value in dB

        """
    if value == 0:
        return 0.0
    if value < 3:
        return 0.0
    return round(20.0 * math.log10(value), 2)
```

*Return the equivalent value in a dB scale, from an amplitude value.*

Decibels express a power ratio, not an amount. They tell how many times
more (positive dB) or less (negative dB) but not how much in absolute terms.
Decibels are logarithmic, not linear.
Doubling of the value leads to an increase of 6.02dB.

##### Parameters

- **value**: (*int*) the amplitude value to convert


##### Returns

- (*float*) the value in dB



## Class `Channel`

### Description

*Manage data and information of a channel.*




### Constructor

#### __init__

```python
def __init__(self, framerate=16000, sampwidth=2, frames=b''):
    """Create a sppasChannel instance.

    :param framerate: (int) The frame rate of this channel, in Hertz.
    :param sampwidth: (int) 1 for 8 bits, 2 for 16 bits, 4 for 32 bits.
    :param frames: (bytes) The frames represented by a string.

    """
    self._framerate = 16000
    self._sampwidth = 2
    self._frames = b''
    self._position = 0
    self.set_framerate(framerate)
    self.set_sampwidth(sampwidth)
    self.set_frames(frames)
```

*Create a sppasChannel instance.*

##### Parameters

- **framerate**: (*int*) The frame rate of this channel, in Hertz.
- **sampwidth**: (*int*) 1 for 8 bits, 2 for 16 bits, 4 for 32 bits.
- **frames**: (*bytes*) The frames represented by a string.



### Public functions

#### set_frames

```python
def set_frames(self, frames):
    """Set new frames to the channel.

        It is supposed the sampwidth and framerate are the same as the 
        current ones.

        :param frames: (str) the new frames

        """
    self._frames = frames
```

*Set new frames to the channel.*

It is supposed the sampwidth and framerate are the same as the
current ones.

##### Parameters

- **frames**: (*str*) the new frames

#### set_sampwidth

```python
def set_sampwidth(self, sampwidth):
    """Set a new samples width to the channel.

        :param sampwidth: (int) 1 for 8 bits, 2 for 16 bits, 4 for 32 bits.

        """
    sampwidth = int(sampwidth)
    if sampwidth not in [1, 2, 4]:
        raise SampleWidthError(sampwidth)
    self._sampwidth = sampwidth
```

*Set a new samples width to the channel.*

##### Parameters

- **sampwidth**: (*int*) 1 for 8 bits, 2 for 16 bits, 4 for 32 bits.

#### set_framerate

```python
def set_framerate(self, framerate):
    """Set a new framerate to the channel.

        :param framerate: (int) The frame rate of this channel, in Hertz.
        A value between 8000 and 192000

        """
    framerate = int(framerate)
    if 8000 <= framerate <= 192000:
        self._framerate = framerate
    else:
        raise FrameRateError(framerate)
```

*Set a new framerate to the channel.*

##### Parameters

- **framerate**: (*int*) The frame rate of this channel, in Hertz. A value between 8000 and 192000

#### get_frames

```python
def get_frames(self, chunck_size=None):
    """Return some frames from the current position.

        :param chunck_size: (int) the size of the chunk to return.
        None for all frames of the channel.
        :return: (str) the frames

        """
    if chunck_size is None:
        return self._frames
    chunck_size = int(chunck_size)
    p = int(self._position)
    m = len(self._frames)
    s = p * self._sampwidth
    e = min(m, s + chunck_size * self._sampwidth)
    f = self._frames[s:e]
    self._position = p + chunck_size
    return f
```

*Return some frames from the current position.*

##### Parameters

- **chunck_size**: (*int*) the size of the chunk to return. None for all frames of the channel.


##### Returns

- (*str*) the frames

#### get_nframes

```python
def get_nframes(self):
    """Return the number of frames.

        A frame has a length of (sampwidth) bytes.

        :return: (int) the total number of frames

        """
    return len(self._frames) / self._sampwidth
```

*Return the number of frames.*

A frame has a length of (sampwidth) bytes.

##### Returns

- (*int*) the total number of frames

#### get_framerate

```python
def get_framerate(self):
    """Return the frame rate, in Hz.

        :return: (int) the frame rate of the channel

        """
    return self._framerate
```

*Return the frame rate, in Hz.*

##### Returns

- (*int*) the frame rate of the channel

#### get_sampwidth

```python
def get_sampwidth(self):
    """Return the sample width.

        :return: (int) the sample width of the channel

        """
    return self._sampwidth
```

*Return the sample width.*

##### Returns

- (*int*) the sample width of the channel

#### get_cross

```python
def get_cross(self):
    """Return the number of zero crossings.

        :return: (int) number of zero crossing

        """
    a = AudioFrames(self._frames, self._sampwidth, 1)
    return a.cross()
```

*Return the number of zero crossings.*

##### Returns

- (*int*) number of zero crossing

#### rms

```python
def rms(self):
    """Return the root-mean-square of the channel.

        :return: (float) the root-mean-square of the channel

        """
    a = AudioFrames(self._frames, self._sampwidth, 1)
    return a.rms()
```

*Return the root-mean-square of the channel.*

##### Returns

- (*float*) the root-mean-square of the channel

#### clipping_rate

```python
def clipping_rate(self, factor):
    """Return the clipping rate of the frames.

        :param factor: (float) An interval to be more precise on clipping rate.
        It will consider that all frames outside the interval are clipped.
        Factor has to be between 0 and 1.
        :return: (float) the clipping rate

        """
    a = AudioFrames(self._frames, self._sampwidth, 1)
    return a.clipping_rate(factor)
```

*Return the clipping rate of the frames.*

##### Parameters

- **factor**: (*float*) An interval to be more precise on clipping rate. It will consider that all frames outside the interval are clipped. Factor has to be between 0 and 1.


##### Returns

- (*float*) the clipping rate

#### get_duration

```python
def get_duration(self):
    """Return the duration of the channel, in seconds.

        :return: (float) the duration of the channel

        """
    return float(self.get_nframes()) / float(self.get_framerate())
```

*Return the duration of the channel, in seconds.*

##### Returns

- (*float*) the duration of the channel

#### extract_fragment

```python
def extract_fragment(self, begin=None, end=None):
    """Extract a fragment between the beginning and the end.

        :param begin: (int: number of frames) the beginning of the fragment to extract
        :param end: (int: number of frames) the end of the fragment to extract

        :return: (Channel) the fragment extracted.

        """
    nframes = self.get_nframes()
    if begin is None:
        begin = 0
    if end is None:
        end = nframes
    begin = int(begin)
    end = int(end)
    if end < 0 or end > nframes:
        end = nframes
    if begin > nframes:
        return Channel(self._framerate, self._sampwidth, b'')
    if begin < 0:
        begin = 0
    if begin == 0 and end == nframes:
        return Channel(self._framerate, self._sampwidth, self._frames)
    if begin > end:
        raise IntervalError(begin, end)
    pos_begin = int(begin * self._sampwidth)
    if end == self.get_nframes():
        frames = self._frames[pos_begin:]
    else:
        pos_end = int(end * self._sampwidth)
        frames = self._frames[pos_begin:pos_end]
    return Channel(self._framerate, self._sampwidth, frames)
```

*Extract a fragment between the beginning and the end.*

##### Parameters

- **begin**: (*int*: number of frames) the beginning of the fragment to extract
- **end**: (*int*: number of frames) the end of the fragment to extract

##### Returns

- (Channel) the fragment extracted.

#### tell

```python
def tell(self):
    """Return the current position."""
    return self._position
```

*Return the current position.*

#### rewind

```python
def rewind(self):
    """Set the position to 0."""
    self._position = 0
```

*Set the position to 0.*

#### seek

```python
def seek(self, position):
    """Fix the current position.

        :param position: (int)

        """
    self._position = max(0, min(position, len(self._frames) // self._sampwidth))
```

*Fix the current position.*

##### Parameters

- **position**: (*int*)



### Overloads

#### __str__

```python
def __str__(self):
    return 'Channel: framerate %d, sampleswidth %d, position %d, nframes %d' % (self._framerate, self._sampwidth, self._position, len(self._frames))
```





## Class `ChannelFrames`

### Description

*Data structure to deal with the frames of a channel.*




### Constructor

#### __init__

```python
def __init__(self, frames=b''):
    """Create a ChannelFrames instance.

    :param frames: (str) Frames that must be MONO ONLY.

    """
    self._frames = frames
```

*Create a ChannelFrames instance.*

##### Parameters

- **frames**: (*str*) Frames that must be MONO ONLY.



### Public functions

#### get_frames

```python
def get_frames(self):
    """Return the frames

        :return: (str) the frames

        """
    return self._frames
```

Return the frames

##### Returns

- (*str*) the frames

#### set_frames

```python
def set_frames(self, frames):
    """Set the frames.

        :param frames: (str) the frames to set

        """
    self._frames = frames
```

*Set the frames.*

##### Parameters

- **frames**: (*str*) the frames to set

#### append_silence

```python
def append_silence(self, nframes):
    """Create n frames of silence and append it to the frames.

        :param nframes: (int) the number of frames of silence to append

        """
    nframes = int(nframes)
    if nframes <= 0:
        return False
    self._frames += b' \x00' * nframes
    return True
```

*Create n frames of silence and append it to the frames.*

##### Parameters

- **nframes**: (*int*) the number of frames of silence to append

#### prepend_silence

```python
def prepend_silence(self, nframes):
    """Create n frames of silence and prepend it to the frames.

        :param nframes: (int) the number of frames of silence to append

        """
    nframes = int(nframes)
    if nframes <= 0:
        return False
    self._frames = b' \x00' * nframes + self._frames
    return True
```

*Create n frames of silence and prepend it to the frames.*

##### Parameters

- **nframes**: (*int*) the number of frames of silence to append

#### resample

```python
def resample(self, sampwidth, rate, newrate):
    """Resample the frames with a new frame rate.

        :param sampwidth: (int) sample width of the frames.
        :param rate: (int) current frame rate of the frames
        :param newrate: (int) new frame rate of the frames

        """
    if rate != newrate:
        a = AudioFrames(self._frames, sampwidth, 1)
        self._frames = a.resample(rate, newrate)
```

*Resample the frames with a new frame rate.*

##### Parameters

- **sampwidth**: (*int*) sample width of the frames.
- **rate**: (*int*) current frame rate of the frames
- **newrate**: (*int*) new frame rate of the frames

#### change_sampwidth

```python
def change_sampwidth(self, sampwidth, newsampwidth):
    """Change the number of bytes used to encode the frames.

        :param sampwidth: (int) current sample width of the frames.
        (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)
        :param newsampwidth: (int) new sample width of the frames.
        (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)

        """
    if sampwidth != newsampwidth:
        a = AudioFrames(self._frames, sampwidth, 1)
        self._frames = a.change_sampwidth(newsampwidth)
```

*Change the number of bytes used to encode the frames.*

##### Parameters

- **sampwidth**: (*int*) current sample width of the frames. (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)
- **newsampwidth**: (*int*) new sample width of the frames. (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)

#### get_minval

```python
@staticmethod
def get_minval(size, signed=True):
    return AudioFrames().get_minval(size, signed)
```



#### get_maxval

```python
@staticmethod
def get_maxval(size, signed=True):
    return AudioFrames().get_maxval(size, signed)
```





## Class `ChannelFormatter`

### Description

*Utility to format frames of a channel.*




### Constructor

#### __init__

```python
def __init__(self, channel: Channel):
    """Create a ChannelFormatter instance.

    :param channel: (Channel) The channel to work on.
    :raises: TypeError: if channel is not a Channel instance.

    """
    if isinstance(channel, Channel) is False:
        raise TypeError(f"Given 'channel' must be of type Channel. Got {type(channel)} instead.")
    self._channel = channel
    self._framerate = channel.get_framerate()
    self._sampwidth = channel.get_sampwidth()
```

*Create a ChannelFormatter instance.*

##### Parameters

- **channel**: (Channel) The channel to work on.


##### Raises

- *TypeError*: if channel is not a Channel instance.



### Public functions

#### get_channel

```python
def get_channel(self) -> Channel:
    """Return the Channel."""
    return self._channel
```

*Return the Channel.*

#### get_framerate

```python
def get_framerate(self) -> int:
    """Return the expected frame rate for the channel.

        Notice that while convert is not applied, it can be different of the
        current one of the channel.

        :return: (int) the frame rate that will be used by the converter

        """
    return self._framerate
```

*Return the expected frame rate for the channel.*

Notice that while convert is not applied, it can be different of the
current one of the channel.

##### Returns

- (*int*) the frame rate that will be used by the converter

#### get_sampwidth

```python
def get_sampwidth(self) -> int:
    """Return the expected sample width for the channel.

        Notice that while convert is not applied, it can be different of the
        current one  of the channel.

        :return: (int) the sample width that will be used by the converter

        """
    return self._sampwidth
```

*Return the expected sample width for the channel.*

Notice that while convert is not applied, it can be different of the
current one  of the channel.

##### Returns

- (*int*) the sample width that will be used by the converter

#### set_framerate

```python
def set_framerate(self, framerate: int):
    """Fix the expected frame rate for the channel.

        Notice that while convert is not applied, it can be different of the
        current one  of the channel.

        :param framerate: (int) Commonly 8000, 16000 or 48000

        """
    self._framerate = int(framerate)
```

*Fix the expected frame rate for the channel.*

Notice that while convert is not applied, it can be different of the
current one  of the channel.

##### Parameters

- **framerate**: (*int*) Commonly 8000, 16000 or 48000

#### set_sampwidth

```python
def set_sampwidth(self, sampwidth: int):
    """Fix the expected sample width for the channel.

        Notice that while convert is not applied, it can be different of the
        current one  of the channel.

        :param sampwidth: (int) 1, 2 or 4

        """
    self._sampwidth = int(sampwidth)
```

*Fix the expected sample width for the channel.*

Notice that while convert is not applied, it can be different of the
current one  of the channel.

##### Parameters

- **sampwidth**: (*int*) 1, 2 or 4

#### convert

```python
def convert(self):
    """Convert the channel.

        Convert to the expected (already) given sample width and frame rate.

        """
    new_channel = Channel()
    new_channel.set_frames(self.__convert_frames(self._channel.get_frames()))
    new_channel.set_sampwidth(self._sampwidth)
    new_channel.set_framerate(self._framerate)
    self._channel = new_channel
```

*Convert the channel.*

Convert to the expected (already) given sample width and frame rate.

#### bias

```python
def bias(self, bias_value: int):
    """Convert the channel with a bias added to each frame.

        Samples wrap around in case of overflow.

        :param bias_value: (int) the value to bias the frames

        """
    bias_value = int(bias_value)
    if bias_value == 0:
        return
    current_frames = self._channel.get_frames()
    a = AudioFrames(current_frames, self._channel.get_sampwidth(), 1)
    self._channel.set_frames(a.bias(bias_value))
```

*Convert the channel with a bias added to each frame.*

Samples wrap around in case of overflow.

##### Parameters

- **bias_value**: (*int*) the value to bias the frames

#### mul

```python
def mul(self, factor: float):
    """Convert the channel.

        All frames in the original channel are multiplied by the floating-point
        value factor.
        Samples are truncated in case of overflow.

        :param factor: (float) the factor to multiply the frames

        """
    factor = float(factor)
    if factor == 1.0:
        return
    current_frames = self._channel.get_frames()
    a = AudioFrames(current_frames, self._channel.get_sampwidth(), 1)
    self._channel.set_frames(a.mul(factor))
```

*Convert the channel.*

All frames in the original channel are multiplied by the floating-point
value factor.
Samples are truncated in case of overflow.

##### Parameters

- **factor**: (*float*) the factor to multiply the frames

#### remove_offset

```python
def remove_offset(self):
    """Convert the channel by removing the offset in the channel.

        """
    current_frames = self._channel.get_frames()
    a = AudioFrames(current_frames, self._channel.get_sampwidth(), 1)
    avg = round(a.avg(), 0)
    self._channel.set_frames(a.bias(-avg))
```

*Convert the channel by removing the offset in the channel.*



#### sync

```python
def sync(self, channel: Channel):
    """Convert the channel with the parameters from the channel put in input.

        :param channel: (Channel) the channel used as a model

        """
    if isinstance(channel, Channel) is not True:
        raise TypeError('Expected a channel, got %s' % type(channel))
    self._sampwidth = channel.get_sampwidth()
    self._framerate = channel.get_framerate()
    self.convert()
```

*Convert the channel with the parameters from the channel put in input.*

##### Parameters

- **channel**: (Channel) the channel used as a model

#### remove_frames

```python
def remove_frames(self, begin: int, end: int):
    """Convert the channel by removing frames.

        :param begin: (int) the position of the beginning of the frames to remove (included)
        :param end: (int) the position of the end of the frames to remove (included)
        :raises: ValueError: invalid begin or end

        """
    begin = int(begin)
    end = int(end)
    if begin > end:
        raise ValueError("The 'end' index must be greater than 'begin'.")
    if begin < 0 or end + 1 < 0:
        raise ValueError("Indices 'begin' and 'end' must be non-negative.")
    frame_length = len(self._channel.get_frames()) // self._sampwidth
    if end + 1 > frame_length:
        raise ValueError(f"'end' index {end} exceeds the number of frames {frame_length}.")
    byte_begin = begin * self._sampwidth
    byte_end = (end + 1) * self._sampwidth
    current_frames = self._channel.get_frames()
    updated_frames = current_frames[:byte_begin] + current_frames[byte_end:]
    self._channel.set_frames(updated_frames)
```

*Convert the channel by removing frames.*

##### Parameters

- **begin**: (*int*) the position of the beginning of the frames to remove (included)
- **end**: (*int*) the position of the end of the frames to remove (included)


##### Raises

- *ValueError*: invalid begin or end

#### add_frames

```python
def add_frames(self, frames: bytes, position: int):
    """Convert the channel by adding frames.

        :param frames: (bytes) Audio frames
        :param position: (int) the position where the frames will be inserted
        :raises: ValueError: invalid frames

        """
    position = int(position)
    if isinstance(frames, bytes) is False:
        raise TypeError("'frames' must be of type bytes.")
    if len(frames) % self._sampwidth != 0:
        raise ValueError(f"Length of 'frames' ({len(frames)}) must be a multiple of sampwidth ({self._sampwidth}).")
    if position < 0:
        raise ValueError('Position must be non-negative.')
    frame_length = len(self._channel.get_frames()) // self._sampwidth
    if position > frame_length:
        raise ValueError(f'Position {position} exceeds the number of frames {frame_length}.')
    byte_position = position * self._sampwidth
    current_frames = self._channel.get_frames()
    updated_frames = current_frames[:byte_position] + frames + current_frames[byte_position:]
    self._channel.set_frames(updated_frames)
```

*Convert the channel by adding frames.*

##### Parameters

- **frames**: (*bytes*) Audio frames
- **position**: (*int*) the position where the frames will be inserted


##### Raises

- *ValueError*: invalid frames

#### append_frames

```python
def append_frames(self, frames: bytes):
    """Convert the channel by appending frames.

        :param frames: (bytes) the frames to append

        """
    if isinstance(frames, bytes) is False:
        raise TypeError("'frames' must be of type bytes.")
    if len(frames) % self._sampwidth != 0:
        raise ValueError(f"Length of 'frames' ({len(frames)}) must be a multiple of sampwidth ({self._sampwidth}).")
    if len(frames) == 0:
        return
    current_frames = self._channel.get_frames()
    updated_frames = current_frames + frames
    self._channel.set_frames(updated_frames)
```

*Convert the channel by appending frames.*

##### Parameters

- **frames**: (*bytes*) the frames to append



### Protected functions

#### __convert_frames

```python
def __convert_frames(self, frames: str):
    """Convert frames to the expected sample width and frame rate.

        :param frames: (str) the frames to convert

        """
    f = frames
    fragment = ChannelFrames(f)
    if self._channel.get_sampwidth() != self._sampwidth:
        fragment.change_sampwidth(self._channel.get_sampwidth(), self._sampwidth)
    if self._channel.get_framerate() != self._framerate:
        fragment.resample(self._sampwidth, self._channel.get_framerate(), self._framerate)
    return fragment.get_frames()
```

*Convert frames to the expected sample width and frame rate.*

##### Parameters

- **frames**: (*str*) the frames to convert



## Class `ChannelMixer`

### Description

*A channel utility class to mix several channels in one.*




### Constructor

#### __init__

```python
def __init__(self):
    """Create a ChannelMixer instance."""
    self._channels = []
    self._factors = []
```

*Create a ChannelMixer instance.*



### Public functions

#### get_channel

```python
def get_channel(self, idx):
    """Return the channel of a given index.

        :param idx: (int) the index of the channel to return
        :returns: (Channel)

        """
    return self._channels[idx]
```

*Return the channel of a given index.*

##### Parameters

- **idx**: (*int*) the index of the channel to return


##### Returns

- (Channel)

#### append_channel

```python
def append_channel(self, channel, factor=1):
    """Append a channel and the corresponding factor for a mix.

        :param channel: (Channel object) the channel to append
        :param factor: (float) the factor associated to the channel

        """
    self._channels.append(channel)
    self._factors.append(factor)
```

*Append a channel and the corresponding factor for a mix.*

##### Parameters

- **channel**: (Channel *object*) the channel to append
- **factor**: (*float*) the factor associated to the channel

#### check_channels

```python
def check_channels(self):
    """Checking the conformity of the channels."""
    if len(self._channels) == 0:
        raise MixChannelError
    sampwidth = self._channels[0].get_sampwidth()
    framerate = self._channels[0].get_framerate()
    nframes = self._channels[0].get_nframes()
    for i in range(1, len(self._channels)):
        if self._channels[i].get_sampwidth() != sampwidth:
            raise MixChannelError(1)
        if self._channels[i].get_framerate() != framerate:
            raise MixChannelError(2)
        if self._channels[i].get_nframes() != nframes:
            raise MixChannelError(3)
```

*Checking the conformity of the channels.*

#### mix

```python
def mix(self, attenuator=1):
    """Mix the channels of the list in one.

        :param attenuator: (float) the factor to apply to each sample calculated
        :return: the result Channel

        """
    self.check_channels()
    sampwidth = self._channels[0].get_sampwidth()
    framerate = self._channels[0].get_framerate()
    frames = b''
    if sampwidth == 4:
        for s in range(0, len(self._channels[0].get_frames()), sampwidth):
            value = ChannelMixer._sample_calculator(self._channels, s, sampwidth, self._factors, attenuator)
            try:
                frames += struct.pack('<l', long(value))
            except:
                frames += struct.pack('<l', int(value))
    elif sampwidth == 2:
        for s in range(0, len(self._channels[0].get_frames()), sampwidth):
            value = ChannelMixer._sample_calculator(self._channels, s, sampwidth, self._factors, attenuator)
            frames += struct.pack('<h', int(value))
    else:
        for s in range(0, len(self._channels[0].get_frames()), sampwidth):
            value = ChannelMixer._sample_calculator(self._channels, s, sampwidth, self._factors, attenuator)
            frames += struct.pack('<b', int(value))
    return Channel(framerate, sampwidth, frames)
```

*Mix the channels of the list in one.*

##### Parameters

- **attenuator**: (*float*) the factor to apply to each sample calculated


##### Returns

- the result Channel

#### get_minmax

```python
def get_minmax(self):
    """Return a tuple with the minimum and the maximum samples values.

        :return: the tuple (minvalue, maxvalue)

        """
    self.check_channels()
    sampwidth = self._channels[0].get_sampwidth()
    minval = 0
    maxval = 0
    sampsum = 0
    for s in range(0, len(self._channels[0].get_frames()), sampwidth):
        value = ChannelMixer._sample_calculator(self._channels, s, sampwidth, self._factors, 1)
        try:
            sampsum = long(value)
        except:
            sampsum = int(value)
        maxval = max(sampsum, maxval)
        minval = min(sampsum, minval)
    return (minval, maxval)
```

*Return a tuple with the minimum and the maximum samples values.*

##### Returns

- the tuple(minvalue, maxvalue)

#### norm_length

```python
def norm_length(self):
    """Normalize the number of frames of all the channels,
        by appending silence at the end.

        """
    nframes = 0
    for i in range(len(self._channels)):
        nframes = max(nframes, self._channels[i].get_nframes())
    for i in range(len(self._channels)):
        if self._channels[i].get_nframes() < nframes:
            fragment = ChannelFrames(self._channels[i].get_frames())
            fragment.append_silence(nframes - self._channels[i].get_nframes())
            self._channels[i] = Channel(self._channels[i].get_framerate(), self._channels[i].get_sampwidth(), fragment.get_frames())
```

Normalize the number of frames of all the channels,
by appending silence at the end.



### Private functions

#### _sample_calculator

```python
@staticmethod
def _sample_calculator(channels, pos, sampwidth, factors, attenuator):
    """Return the sample value, applying a factor and an attenuator.

        :param channels: (Channel[]) the list of channels
        :param pos: (int) the position of the sample to calculate
        :param sampwidth: (int) the sample width
        :param factors: (float[]) the list of factors to apply to each sample of a channel (1 channel = 1 factor)
        :param attenuator: (float) a factor to apply to each sum of samples

        :return: (float) the value of the sample calculated

        """
    minval = float(ChannelFrames().get_minval(sampwidth))
    maxval = float(ChannelFrames().get_maxval(sampwidth))
    sampsum = 0
    for (factor, channel) in zip(factors, channels):
        data = channel.get_frames()[pos:pos + sampwidth]
        data = AudioConverter().unpack_data(data, sampwidth, 1)
        data = data[0]
        sampsum += data[0] * factor * attenuator
    if sampsum < 0:
        return max(sampsum, minval)
    elif sampsum > 0:
        return min(sampsum, maxval)
    return 0.0
```

*Return the sample value, applying a factor and an attenuator.*

##### Parameters

- **channels**: (Channel[]) the list of channels
- **pos**: (*int*) the position of the sample to calculate
- **sampwidth**: (*int*) the sample width
- **factors**: (*float*[]) the list of factors to apply to each sample of a channel (1 channel = 1 factor)
- **attenuator**: (*float*) a factor to apply to each sum of samples

##### Returns

- (*float*) the value of the sample calculated



## Class `BaseVolume`

### Description

*A base class to estimate the rms - root-mean-square.*

It provides a framework for estimating and analyzing the volume (rms)
of a signal over a specified window length. It includes methods to
calculate various statistical measures such as mean, median, variance,
standard deviation, and z-scores of the volume values.

The main functionalities of the BaseVolume class include:

- Estimating the volume (RMS) of a signal.
- Calculating statistical measures such as mean, median, variance,
standard deviation, and z-scores.
- Providing access to individual volume values and the entire list of volumes.

##### Example

    >>> bv = BaseVolume(win_len=0.02)
    >>> bv._volumes = [0.1, 0.2, 0.3, 0.4, 0.5]
    >>> print(bv.mean())
    > 0.3
    >>> print(bv.max())
    > 0.5
    >>> print(bv.zscores())
    > [-1.2649110640673518, -0.6324555320336759, 0.0, 0.6324555320336759, 1.2649110640673518]


### Constructor

#### __init__

```python
def __init__(self, win_len: float=0.01):
    """Create a BaseVolume instance.

    :param win_len: (float) Size of the window (in seconds)
    :raises: ValueError: if win_len is not a float

    """
    self._volumes = list()
    self._rms = 0.0
    self._winlen = 0.01
    self.set_winlen(win_len)
```

*Create a BaseVolume instance.*

##### Parameters

- **win_len**: (*float*) Size of the window (in seconds)


##### Raises

- *ValueError*: if win_len is not a float



### Public functions

#### get_winlen

```python
def get_winlen(self):
    """Return the windows length used to estimate the volume values.

        :return: (float) Duration in seconds.

        """
    return self._winlen
```

*Return the windows length used to estimate the volume values.*

##### Returns

- (*float*) Duration in seconds.

#### set_winlen

```python
def set_winlen(self, win_len: float):
    """Fix the windows length used to estimate the volume values.

        :param win_len: (float) Size of the window (in seconds)
        :return: (float) Assigned value for the window length.

        """
    win_len = float(win_len)
    if 0.002 <= win_len <= 0.2:
        self._winlen = win_len
    return self._winlen
```

*Fix the windows length used to estimate the volume values.*

##### Parameters

- **win_len**: (*float*) Size of the window (in seconds)


##### Returns

- (*float*) Assigned value for the window length.

#### volume

```python
def volume(self):
    """Return the global volume value (rms).

        :return: (float)

        """
    return self._rms
```

*Return the global volume value (rms).*

##### Returns

- (*float*)

#### volume_at

```python
def volume_at(self, index: int):
    """Return the value of the volume at a given index.

        :return: (float)
        :raise: IndexError: if index is out of range

        """
    return self._volumes[index]
```

*Return the value of the volume at a given index.*

##### Returns

- (*float*)


##### Raises

- *IndexError*: if index is out of range

#### volumes

```python
def volumes(self):
    """Return the list of volume values (rms).

        :return: (list of float)

        """
    return self._volumes
```

*Return the list of volume values (rms).*

##### Returns

- (*list* of *float*)

#### len

```python
def len(self):
    """Return the number of RMS values that were estimated.

        :return: (int)

        """
    return len(self._volumes)
```

*Return the number of RMS values that were estimated.*

##### Returns

- (*int*)

#### min

```python
def min(self):
    """Return the minimum of RMS values.

        :return: (float) Return the min rms or 0. if no values.

        """
    if len(self._volumes) == 0:
        return 0.0
    return min(self._volumes)
```

*Return the minimum of RMS values.*

##### Returns

- (*float*) Return the min rms or 0. if no values.

#### max

```python
def max(self):
    """Return the maximum of RMS values.

        :return: (float) Return the max rms or 0. if no values.

        """
    if len(self._volumes) == 0:
        return 0.0
    return max(self._volumes)
```

*Return the maximum of RMS values.*

##### Returns

- (*float*) Return the max rms or 0. if no values.

#### mean

```python
def mean(self):
    """Return the mean of RMS values.

        :return: (float) Return the mean rms or 0. if no values.

        """
    if len(self._volumes) == 0:
        return 0.0
    return math.fsum(self._volumes) / len(self._volumes)
```

*Return the mean of RMS values.*

##### Returns

- (*float*) Return the mean rms or 0. if no values.

#### median

```python
def median(self):
    """Return the median of RMS values.

        :return: (float) Return the median rms or 0. if no values.

        """
    if len(self._volumes) == 0:
        return 0.0
    middle = len(self._volumes) // 2
    if len(self._volumes) % 2:
        return self._volumes[middle]
    newlist = sorted(self._volumes)
    return float(newlist[middle] + newlist[middle - 1]) / 2.0
```

*Return the median of RMS values.*

##### Returns

- (*float*) Return the median rms or 0. if no values.

#### variance

```python
def variance(self):
    """Return the real variance of RMS values.

        variance is 1/N * sum[(i-rms_mean)^2]

        :return: (float) Return the variance or 0. if no values.

        """
    if len(self._volumes) == 0:
        return 0.0
    rms_mean = self.mean()
    return math.fsum((pow(i - rms_mean, 2) for i in self._volumes)) / float(len(self._volumes))
```

*Return the real variance of RMS values.*

variance is 1/N * sum[(i-rms_mean)^2]

##### Returns

- (*float*) Return the variance or 0. if no values.

#### stdev

```python
def stdev(self):
    """Return the standard deviation of RMS values.

        stdev is sqrt(variance)

        :return: (float) Return the stdev or 0. if no values.

        """
    if len(self._volumes) == 0:
        return 0.0
    return math.sqrt(self.variance())
```

*Return the standard deviation of RMS values.*

stdev is sqrt(variance)

##### Returns

- (*float*) Return the stdev or 0. if no values.

#### coefvariation

```python
def coefvariation(self):
    """Return the coefficient of variation of RMS values.

        :return: (float) coefficient of variation given as a percentage.

        """
    m = self.mean()
    if m < 0.001:
        return 0.0
    percent_mean = m * 100.0
    return self.stdev() / percent_mean
```

*Return the coefficient of variation of RMS values.*

##### Returns

- (*float*) coefficient of variation given as a percentage.

#### zscores

```python
def zscores(self):
    """Return the z-scores of RMS values.

        The z-score determines the relative location of a data value.

        :return: (list of float)

        """
    if len(self._volumes) == 0:
        return []
    all_scores = [0.0] * len(self._volumes)
    mean = self.mean()
    stdev = self.stdev()
    for (i, rms_value) in enumerate(self._volumes):
        all_scores[i] = (rms_value - mean) / stdev
    return all_scores
```

*Return the z-scores of RMS values.*

The z-score determines the relative location of a data value.

##### Returns

- (*list* of *float*)

#### stderr

```python
def stderr(self):
    """Calculate the standard error of the RMS values.

        :return: (float)

        """
    if len(self._volumes) == 0:
        return 0.0
    return self.stdev() / float(math.sqrt(len(self._volumes)))
```

*Calculate the standard error of the RMS values.*

##### Returns

- (*float*)



### Overloads

#### __len__

```python
def __len__(self):
    return len(self._volumes)
```



#### __iter__

```python
def __iter__(self):
    for x in self._volumes:
        yield x
```



#### __getitem__

```python
def __getitem__(self, i):
    return self._volumes[i]
```





## Class `AudioVolume`

### Description

*Estimate the volume of an audio file.*

The volume is the estimation of RMS values, sampled with a default
window of 10ms.


### Constructor

#### __init__

```python
def __init__(self, audio, win_len=0.01):
    """Create an AudioVolume instance.

    :param audio: (AudioPCM) The audio to work on.
    :param win_len: (float) Window length to estimate the volume.

    """
    super(AudioVolume, self).__init__(win_len)
    pos = audio.tell()
    audio.rewind()
    nb_frames = int(win_len * audio.get_framerate())
    nb_vols = int(audio.get_duration() / win_len) + 1
    self._volumes = [0.0] * nb_vols
    i = 0
    while audio.tell() < audio.get_nframes():
        frames = audio.read_frames(nb_frames)
        a = AudioFrames(frames, audio.get_sampwidth(), audio.get_nchannels())
        self._volumes[i] = a.rms()
        i += 1
    audio.seek(pos)
    self._rms = audio.rms()
```

*Create an AudioVolume instance.*

##### Parameters

- **audio**: (AudioPCM) The audio to work on.
- **win_len**: (*float*) Window length to estimate the volume.



## Class `ChannelVolume`

### Description

*Estimate stats of the volume of an audio channel.*

It extends the BaseVolume class to estimate and analyze the volume (rms)
of an audio channel over specified time windows. It calculates rms values
for segments of audio data and provides statistical measures for these
values.

Main functionalities:

- Estimate rms values for segments of an audio channel.
- Calculate statistical measures such as mean, median, variance, standard deviation, and z-scores for the calculated rms values.


### Constructor

#### __init__

```python
def __init__(self, channel: Channel, win_len: float=0.01):
    """Create a volume estimator for the given channel.

    Fields:

    - _channel: (Channel) The audio channel being analyzed.
    - _win_len: (float) The window length used for estimating rms values.
    - _volumes: (list) List of calculated rms values.
    - _rms: (float) The global rms value of the channel.

    :param channel: (Channel) The channel to work on.
    :param win_len: (float) Window length to estimate the volume.

    """
    super(ChannelVolume, self).__init__(win_len)
    pos = channel.tell()
    channel.rewind()
    self._channel = channel
    self._win_len = win_len
    self._volumes = ChannelVolume.calculate_volumes(channel, win_len)
    channel.seek(pos)
    self._rms = channel.rms()
```

*Create a volume estimator for the given channel.*

Fields:

- _channel: (Channel) The audio channel being analyzed.
- _win_len: (float) The window length used for estimating rms values.
- _volumes: (list) List of calculated rms values.
- _rms: (float) The global rms value of the channel.

##### Parameters

- **channel**: (Channel) The channel to work on.
- **win_len**: (*float*) Window length to estimate the volume.



### Public functions

#### set_volume_value

```python
def set_volume_value(self, index: int, value: float) -> None:
    """Set manually the rms at a given position.

        :param index: (int) The index of the value to set.
        :param value: (float) The value of the channel.

        """
    self._volumes[index] = value
```

*Set manually the rms at a given position.*

##### Parameters

- **index**: (*int*) The index of the value to set.
- **value**: (*float*) The value of the channel.

#### evaluate

```python
def evaluate(self, win_len: float=0.01) -> None:
    """Force to re-estimate the global rms value and re-assign all members.

        :param win_len: (float) Window length to estimate the volume.

        """
    pos = self._channel.tell()
    self._channel.rewind()
    '\n        nb_frames = int(win_len * self._channel.get_framerate())\n        nb_vols = int(self._channel.get_duration()/win_len) + 1\n        previous_rms = 0\n        for i in range(nb_vols):\n            frames = self._channel.get_frames(nb_frames)\n            a = AudioFrames(frames, self._channel.get_sampwidth(), 1)\n            rms = a.rms()\n            if rms > 0:  # provide negative values of corrupted audio files\n                self._volumes[i] = rms\n            elif rms < 0:\n                self._volumes[i] = previous_rms\n                logging.warning("Corrupted audio? The RMS shouldn\'t be a negative value. Got {}.".format(rms))\n            previous_rms = rms\n        '
    volumes = ChannelVolume.calculate_volumes(self._channel, self._win_len)
    self._channel.seek(pos)
    self._volumes = volumes
    self._rms = self._channel.rms()
    self._win_len = win_len
```

*Force to re-estimate the global rms value and re-assign all members.*

##### Parameters

- **win_len**: (*float*) Window length to estimate the volume.

#### calculate_volumes

```python
@staticmethod
def calculate_volumes(channel: Channel, win_len: float=0.01) -> list:
    """Estimate the volume values of an audio channel.

        Computes the Root Mean Square (RMS) values of audio frames in a given
        channel over specified time windows. It handles corrupted audio by
        logging warnings and using the previous RMS value for negative RMS
        readings.

        Flow:

        1. Calculate the number of frames per window and the total number of windows.
        2. Initialize a list to store RMS values and set the initial previous_rms to 0.
        3. Loop through each window, extract frames, and compute the RMS value.
        4. If the RMS value is positive, store it; if negative, log a warning and use the previous RMS value.
        5. Return the list of RMS values.

        :example:
        >>> channel = Channel(framerate=16000, sampwidth=2, frames=b'\x01\x00\x02\x00\x03\x00\x04\x00')
        >>> volumes = ChannelVolume.calculate_volumes(channel, win_len=0.01)
        >>> print(volumes)
        [2.74]

        :param channel: (Channel) The channel to work on.
        :param win_len: (float) Window length to estimate the volume.
        :return: (list) The volume values.

        """
    nb_frames = int(win_len * channel.get_framerate())
    nb_vols = int(channel.get_duration() / win_len) + 1
    volumes = [0.0] * nb_vols
    previous_rms = 0
    for i in range(nb_vols):
        frames = channel.get_frames(nb_frames)
        a = AudioFrames(frames, channel.get_sampwidth(), 1)
        rms = a.rms()
        if rms > 0:
            volumes[i] = rms
        elif rms < 0:
            volumes[i] = previous_rms
            logging.warning("Corrupted audio? The RMS shouldn't be a negative value but got {}".format(rms))
        previous_rms = rms
    if len(volumes) > 0 and volumes[-1] == 0:
        volumes.pop()
    return volumes
```

*Estimate the volume values of an audio channel.*

Computes the Root Mean Square (RMS) values of audio frames in a given
channel over specified time windows. It handles corrupted audio by
logging warnings and using the previous RMS value for negative RMS
readings.

Flow:

1. Calculate the number of frames per window and the total number of windows.
2. Initialize a list to store RMS values and set the initial previous_rms to 0.
3. Loop through each window, extract frames, and compute the RMS value.
4. If the RMS value is positive, store it; if negative, log a warning and use the previous RMS value.
5. Return the list of RMS values.

##### Example

    >>> channel = Channel(framerate=16000, sampwidth=2, frames=b'    ')
    >>> volumes = ChannelVolume.calculate_volumes(channel, win_len=0.01)
    >>> print(volumes)
    > [2.74]

##### Parameters

- **channel**: (Channel) The channel to work on.
- **win_len**: (*float*) Window length to estimate the volume.


##### Returns

- (*list*) The volume values.

#### normalize_volumes

```python
def normalize_volumes(self) -> int:
    """Remove outliers from the volume statistics of the channel.

        It sorts the volume values, determines a threshold at the 85th percentile,
        and caps any volume values above this threshold to the threshold value.

        :return: (int) Number of modified outliers.

        """
    if len(self._volumes) == 0:
        return 0
    nb = 0
    sorted_volumes = sorted(self._volumes)
    rms_threshold = sorted_volumes[int(0.85 * len(sorted_volumes))]
    for (i, v) in enumerate(self._volumes):
        if v > rms_threshold:
            self._volumes[i] = rms_threshold
            nb += 1
    return nb
```

*Remove outliers from the volume statistics of the channel.*

It sorts the volume values, determines a threshold at the 85th percentile,
and caps any volume values above this threshold to the threshold value.

##### Returns

- (*int*) Number of modified outliers.



### Overloads

#### __repr__

```python
def __repr__(self):
    return str(self._volumes)
```







~ Created using [Clamming](https://clamming.sf.net) version 2.0 ~
