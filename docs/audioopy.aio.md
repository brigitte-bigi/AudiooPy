# audioopy.aio module

## List of classes

## Class `WaveIO`

### Description

*Opening and saving Waveform Audio File Format (WAV) files.*

It extends the AudioPCM class to provide functionality for opening and
saving audio files in the Waveform Audio File Format (WAV).
Waveform Audio File Format is a Microsoft and IBM audio file format
standard for storing an audio bitstream on PCs. It is an application of
the Resource Interchange File Format (RIFF) bitstream format method for
storing data in "chunks".

##### Example

    >>> # Create an instance and open the WAV file
    >>> wave_io = WaveIO()
    >>> wave_io.open("input.wav")
    >>> # Save the audio content to a new WAV file
    >>> wave_io.save("output.wav")
    >>> # Save a fragment of the audio content to a new WAV file
    >>> frames = wave_io.read_frames(1000)
    >>> wave_io.save_fragment("fragment.wav", frames)


### Constructor

#### __init__

```python
def __init__(self):
    """Create a WaveIO instance."""
    super(WaveIO, self).__init__()
```

*Create a WaveIO instance.*



### Public functions

#### open

```python
def open(self, filename: str) -> None:
    """Get an audio from a Waveform Audio File Format file.

        :param filename (str) input file name.
        :raises: wave.Error: if the file cannot be opened.

        """
    try:
        self._audio_fp = wave.open(filename, 'r')
    except wave.Error:
        self._audio_fp = _FloatWavFile(filename)
```

*Get an audio from a Waveform Audio File Format file.*

##### Parameters

filename(*str*) input file name.


##### Raises

- *wave.Error*: if the file cannot be opened.

#### save

```python
def save(self, filename: str) -> None:
    """Write an audio content as a Waveform Audio File Format file.

        :param filename (str) output filename.

        """
    if self._audio_fp is not None:
        self.rewind()
        frames = self._audio_fp.readframes(self._audio_fp.getnframes())
        self.save_fragment(filename, frames)
    elif len(self._channels) == 1:
        channel = self._channels[0]
        f = wave.Wave_write(filename)
        f.setnchannels(1)
        f.setsampwidth(channel.get_sampwidth())
        f.setframerate(channel.get_framerate())
        try:
            f.writeframes(channel.get_frames())
        finally:
            f.close()
    else:
        self.verify_channels()
        sw = self._channels[0].get_sampwidth()
        frames = b''
        for _ in range(0, self._channels[0].get_nframes() * sw, sw):
            for j in range(len(self._channels)):
                frames += self._channels[j].get_frames(sw)
        f = wave.Wave_write(filename)
        f.setnchannels(len(self._channels))
        f.setsampwidth(self._channels[0].get_sampwidth())
        f.setframerate(self._channels[0].get_framerate())
        try:
            f.writeframes(frames)
        finally:
            f.close()
```

*Write an audio content as a Waveform Audio File Format file.*

##### Parameters

filename(*str*) output filename.

#### save_fragment

```python
def save_fragment(self, filename: str, frames: bytes) -> None:
    """Write an audio content as a Waveform Audio File Format file.

        :param filename: (str) output filename.
        :param frames: (bytes) the frames to write

        """
    f = wave.Wave_write(filename)
    f.setnchannels(self.get_nchannels())
    f.setsampwidth(self.get_sampwidth())
    f.setframerate(self.get_framerate())
    try:
        f.writeframes(frames)
    finally:
        f.close()
```

*Write an audio content as a Waveform Audio File Format file.*

##### Parameters

- **filename**: (*str*) output filename.
- **frames**: (*bytes*) the frames to write



## Class `AiffIO`

### Description

*Opening and saving Audio Interchange File Format (AIFF / AIFF-C) files.*

Pure-Python implementation — no dependency on the removed aifc stdlib module.
Supports uncompressed AIFF and AIFF-C (compression types NONE and sowt).
PCM data is always stored as signed samples (8, 16, or 32 bits).

##### Example

    >>> aiff_io = AiffIO()
    >>> aiff_io.open("input.aiff")
    >>> aiff_io.save("output.aiff")


### Constructor

#### __init__

```python
def __init__(self):
    """Create an AiffIO instance."""
    super(AiffIO, self).__init__()
```

*Create an AiffIO instance.*



### Public functions

#### open

```python
def open(self, filename: str) -> None:
    """Open an AIFF or AIFF-C file.

        :param filename: (str) input file name
        :raises: OSError if the file is not valid uncompressed AIFF/AIFF-C

        """
    self._audio_fp = _AiffFile(filename)
```

*Open an AIFF or AIFF-C file.*

##### Parameters

- **filename**: (*str*) input file name


##### Raises

OSError if the file is not valid uncompressed AIFF/AIFF-C

#### save

```python
def save(self, filename: str) -> None:
    """Write audio content as an AIFF file.

        :param filename: (str) output file name

        """
    if self._audio_fp is not None:
        self.rewind()
        frames = self._audio_fp.readframes(self._audio_fp.getnframes())
        if self._audio_fp.getsampwidth() > 1:
            frames = _byteswap(frames, self._audio_fp.getsampwidth())
        self._write_aiff(filename, frames)
    elif len(self._channels) == 1:
        channel = self._channels[0]
        frames = channel.get_frames()
        if channel.get_sampwidth() > 1:
            frames = _byteswap(frames, channel.get_sampwidth())
        self._write_aiff(filename, frames)
    else:
        self.verify_channels()
        sw = self._channels[0].get_sampwidth()
        interleaved = b''
        for _ in range(int(self._channels[0].get_nframes())):
            for ch in self._channels:
                interleaved += ch.get_frames(1)
        if sw > 1:
            interleaved = _byteswap(interleaved, sw)
        self._write_aiff(filename, interleaved)
```

*Write audio content as an AIFF file.*

##### Parameters

- **filename**: (*str*) output file name

#### save_fragment

```python
def save_fragment(self, filename: str, frames: bytes) -> None:
    """Write a fragment of frames as an AIFF file.

        The frames are assumed to be in AudiooPy's internal little-endian format.

        :param filename: (str) output file name
        :param frames: (bytes) PCM frames to write

        """
    sw = self.get_sampwidth()
    be_frames = _byteswap(frames, sw) if sw > 1 else frames
    self._write_aiff(filename, be_frames)
```

*Write a fragment of frames as an AIFF file.*

The frames are assumed to be in AudiooPy's internal little-endian format.

##### Parameters

- **filename**: (*str*) output file name
- **frames**: (*bytes*) PCM frames to write



### Private functions

#### _write_aiff

```python
def _write_aiff(self, filename: str, be_frames: bytes) -> None:
    """Write a complete AIFF file from big-endian PCM frames.

        :param filename: (str) output file name
        :param be_frames: (bytes) PCM data in big-endian byte order

        """
    nchannels = self.get_nchannels()
    sampwidth = self.get_sampwidth()
    framerate = self.get_framerate()
    nframes = len(be_frames) // (nchannels * sampwidth)
    comm_data = struct.pack('>h', nchannels) + struct.pack('>I', nframes) + struct.pack('>H', sampwidth * 8) + _int_to_float80(framerate)
    comm_chunk = b'COMM' + struct.pack('>I', len(comm_data)) + comm_data
    ssnd_data = struct.pack('>II', 0, 0) + be_frames
    ssnd_size = len(ssnd_data)
    ssnd_chunk = b'SSND' + struct.pack('>I', ssnd_size) + ssnd_data
    if ssnd_size & 1:
        ssnd_chunk += b'\x00'
    form_data = b'AIFF' + comm_chunk + ssnd_chunk
    with open(filename, 'wb') as f:
        f.write(b'FORM')
        f.write(struct.pack('>I', len(form_data)))
        f.write(form_data)
```

*Write a complete AIFF file from big-endian PCM frames.*

##### Parameters

- **filename**: (*str*) output file name
- **be_frames**: (*bytes*) PCM data in big-endian byte order



## Class `AuIO`

### Description

*Opening and saving AU / SND (Sun Audio) files.*

Pure-Python implementation — no dependency on the removed sunau stdlib module.
Supports uncompressed AU files with 8-bit, 16-bit, and 32-bit linear PCM.

##### Example

    >>> au_io = AuIO()
    >>> au_io.open("input.au")
    >>> au_io.save("output.au")


### Constructor

#### __init__

```python
def __init__(self):
    """Create an AuIO instance."""
    super(AuIO, self).__init__()
```

*Create an AuIO instance.*



### Public functions

#### open

```python
def open(self, filename: str) -> None:
    """Open an AU or SND file.

        :param filename: (str) input file name
        :raises: OSError if the file is not valid uncompressed AU

        """
    self._audio_fp = _AuFile(filename)
```

*Open an AU or SND file.*

##### Parameters

- **filename**: (*str*) input file name


##### Raises

OSError if the file is not valid uncompressed AU

#### save

```python
def save(self, filename: str) -> None:
    """Write audio content as an AU file.

        :param filename: (str) output file name

        """
    if self._audio_fp is not None:
        self.rewind()
        frames = self._audio_fp.readframes(self._audio_fp.getnframes())
        if self._audio_fp.getsampwidth() > 1:
            frames = _byteswap(frames, self._audio_fp.getsampwidth())
        self._write_au(filename, frames)
    elif len(self._channels) == 1:
        channel = self._channels[0]
        frames = channel.get_frames()
        if channel.get_sampwidth() > 1:
            frames = _byteswap(frames, channel.get_sampwidth())
        self._write_au(filename, frames)
    else:
        self.verify_channels()
        sw = self._channels[0].get_sampwidth()
        interleaved = b''
        for _ in range(int(self._channels[0].get_nframes())):
            for ch in self._channels:
                interleaved += ch.get_frames(1)
        if sw > 1:
            interleaved = _byteswap(interleaved, sw)
        self._write_au(filename, interleaved)
```

*Write audio content as an AU file.*

##### Parameters

- **filename**: (*str*) output file name

#### save_fragment

```python
def save_fragment(self, filename: str, frames: bytes) -> None:
    """Write a fragment of frames as an AU file.

        The frames are assumed to be in AudiooPy's internal little-endian format.

        :param filename: (str) output file name
        :param frames: (bytes) PCM frames to write

        """
    sw = self.get_sampwidth()
    be_frames = _byteswap(frames, sw) if sw > 1 else frames
    self._write_au(filename, be_frames)
```

*Write a fragment of frames as an AU file.*

The frames are assumed to be in AudiooPy's internal little-endian format.

##### Parameters

- **filename**: (*str*) output file name
- **frames**: (*bytes*) PCM frames to write



### Private functions

#### _write_au

```python
def _write_au(self, filename: str, be_frames: bytes) -> None:
    """Write a complete AU file from big-endian PCM frames.

        :param filename: (str) output file name
        :param be_frames: (bytes) PCM data in big-endian byte order

        """
    nchannels = self.get_nchannels()
    sampwidth = self.get_sampwidth()
    framerate = self.get_framerate()
    if sampwidth not in _SAMPWIDTH_TO_ENCODING:
        raise OSError('AU format does not support %d-byte samples.' % sampwidth)
    encoding = _SAMPWIDTH_TO_ENCODING[sampwidth]
    data_offset = 24
    data_size = len(be_frames)
    header = struct.pack('>4sIIIII', _AU_MAGIC, data_offset, data_size, encoding, framerate, nchannels)
    with open(filename, 'wb') as f:
        f.write(header)
        f.write(be_frames)
```

*Write a complete AU file from big-endian PCM frames.*

##### Parameters

- **filename**: (*str*) output file name
- **be_frames**: (*bytes*) PCM data in big-endian byte order





~ Created using [Clamming](https://github.com/brigitte-bigi/ClammingPy) version 3.3 ~
