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

WARNING: THE FORMAT OF THE FOLLOWING FILES IS CHANGED IF THEY ARE SAVED.

- 24-bit files are converted to 32 bits when they are read. No information
is lost, BUT THE SAVED FILE IS A 32-BIT ONE.
- A-law and u-law files are decoded to 16 bits when they are read. No
information is lost, BUT THE SAVED FILE IS A 16-BIT PCM ONE.
- 32-bit and 64-bit float files are converted to 16 bits when they are
read. The precision is lower, AND THE SAVED FILE IS A 16-BIT ONE.
- Uncompressed NIST SPHERE files with the extension of a WAV file can be
read, BUT THE SAVED FILE IS A REAL WAV ONE, NOT A SPHERE ONE.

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

        WARNING: 24-bit files are converted to 32 bits; float, A-law and u-law
        files are converted to 16 bits. They will be SAVED WITH THIS NEW FORMAT.
        A NIST SPHERE file can be opened too, but it will be SAVED AS A WAV ONE.

        :param filename (str) input file name.
        :raises: wave.Error: if the file cannot be opened.

        """
    try:
        self._audio_fp = wave.open(filename, 'r')
        if self._audio_fp.getsampwidth() == 1:
            self._audio_fp = _UnsignedWavFile(self._audio_fp)
        elif self._audio_fp.getsampwidth() == 3:
            self._audio_fp.close()
            self._audio_fp = _IntWavFile(filename)
    except wave.Error:
        self._audio_fp = self._open_other_format(filename)
```

*Get an audio from a Waveform Audio File Format file.*

WARNING: 24-bit files are converted to 32 bits; float, A-law and u-law
files are converted to 16 bits. They will be SAVED WITH THIS NEW FORMAT.
A NIST SPHERE file can be opened too, but it will be SAVED AS A WAV ONE.

##### Parameters

filename(*str*) input file name.


##### Raises

- *wave.Error*: if the file cannot be opened.

#### save

```python
def save(self, filename: str) -> None:
    """Write an audio content as a Waveform Audio File Format file.

        WARNING: a 24-bit file is SAVED AS A 32-BIT ONE; a float, A-law or
        u-law file is SAVED AS A 16-BIT PCM ONE; a NIST SPHERE file is SAVED AS
        A WAV ONE.

        :param filename (str) output filename.
        :raises: MixChannelError: the channels have not the same parameters

        """
    if self._audio_fp is not None:
        self.rewind()
        frames = self.read()
        self.save_fragment(filename, frames)
    elif len(self._channels) == 1:
        self.save_fragment(filename, self._channels[0].get_frames())
    else:
        self.save_fragment(filename, self._interleave_channels())
```

*Write an audio content as a Waveform Audio File Format file.*

WARNING: a 24-bit file is SAVED AS A 32-BIT ONE; a float, A-law or
u-law file is SAVED AS A 16-BIT PCM ONE; a NIST SPHERE file is SAVED AS
A WAV ONE.

##### Parameters

filename(*str*) output filename.


##### Raises

- *MixChannelError*: the channels have not the same parameters

#### save_fragment

```python
def save_fragment(self, filename: str, frames: bytes) -> None:
    """Write an audio content as a Waveform Audio File Format file.

        The samples of the given frames are signed, whatever the sample width.

        :param filename: (str) output filename.
        :param frames: (bytes) the frames to write

        """
    if self.get_sampwidth() == 1:
        frames = AudioConverter.change_sign(frames)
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

The samples of the given frames are signed, whatever the sample width.

##### Parameters

- **filename**: (*str*) output filename.
- **frames**: (*bytes*) the frames to write



### Private functions

#### _open_other_format

```python
@staticmethod
def _open_other_format(filename: str) -> _FloatWavFile | _SphereFile:
    """Return the reader of a file which is not supported by the wave module.

        :param filename: (str) input file name.
        :raises: OSError: if the format is not supported.

        """
    if _SphereFile.is_sphere(filename) is True:
        return _SphereFile(filename)
    for reader in (_IntWavFile, _LawWavFile):
        try:
            return reader(filename)
        except OSError:
            continue
    return _FloatWavFile(filename)
```

*Return the reader of a file which is not supported by the wave module.*

##### Parameters

- **filename**: (*str*) input file name.


##### Raises

- *OSError*: if the format is not supported.



## Class `AiffIO`

### Description

*Opening and saving Audio Interchange File Format (AIFF / AIFF-C) files.*

Pure-Python implementation — no dependency on the removed aifc stdlib module.
Supports uncompressed AIFF and AIFF-C (compression types NONE and sowt).
PCM data is always stored as signed samples (8, 16, or 32 bits).

WARNING: THE FORMAT OF THE 24-BIT FILES IS CHANGED IF THEY ARE SAVED.
They are converted to 32 bits when they are read. No information is lost,
BUT THE SAVED FILE IS A 32-BIT ONE.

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

        WARNING: 24-bit files are converted to 32 bits. They will be SAVED
        WITH THIS NEW SAMPLE WIDTH.

        :param filename: (str) input file name
        :raises: OSError if the file is not valid uncompressed AIFF/AIFF-C

        """
    self._audio_fp = _AiffFile(filename)
```

*Open an AIFF or AIFF-C file.*

WARNING: 24-bit files are converted to 32 bits. They will be SAVED
WITH THIS NEW SAMPLE WIDTH.

##### Parameters

- **filename**: (*str*) input file name


##### Raises

OSError if the file is not valid uncompressed AIFF/AIFF-C

#### save

```python
def save(self, filename: str) -> None:
    """Write audio content as an AIFF file.

        WARNING: a 24-bit file is SAVED AS A 32-BIT ONE.

        :param filename: (str) output file name
        :raises: MixChannelError: the channels have not the same parameters

        """
    if self._audio_fp is not None:
        self.rewind()
        frames = self.read()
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
        sw = self._channels[0].get_sampwidth()
        interleaved = self._interleave_channels()
        if sw > 1:
            interleaved = _byteswap(interleaved, sw)
        self._write_aiff(filename, interleaved)
```

*Write audio content as an AIFF file.*

WARNING: a 24-bit file is SAVED AS A 32-BIT ONE.

##### Parameters

- **filename**: (*str*) output file name


##### Raises

- *MixChannelError*: the channels have not the same parameters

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
The 24-bit, u-law and A-law files can only be read.

WARNING: THE FORMAT OF THE FOLLOWING FILES IS CHANGED IF THEY ARE SAVED.

- 24-bit files are converted to 32 bits when they are read. No information
is lost, BUT THE SAVED FILE IS A 32-BIT ONE.
- u-law and A-law files are decoded to 16 bits when they are read. No
information is lost, BUT THE SAVED FILE IS A 16-BIT PCM ONE.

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

        WARNING: 24-bit files are converted to 32 bits, and u-law and A-law
        files are decoded to 16 bits. They will be SAVED WITH THIS NEW FORMAT.

        :param filename: (str) input file name
        :raises: OSError if the file is not valid uncompressed AU

        """
    self._audio_fp = _AuFile(filename)
```

*Open an AU or SND file.*

WARNING: 24-bit files are converted to 32 bits, and u-law and A-law
files are decoded to 16 bits. They will be SAVED WITH THIS NEW FORMAT.

##### Parameters

- **filename**: (*str*) input file name


##### Raises

OSError if the file is not valid uncompressed AU

#### save

```python
def save(self, filename: str) -> None:
    """Write audio content as an AU file.

        WARNING: a 24-bit file is SAVED AS A 32-BIT ONE, and a u-law or A-law
        file is SAVED AS A 16-BIT PCM ONE.

        :param filename: (str) output file name
        :raises: MixChannelError: the channels have not the same parameters

        """
    if self._audio_fp is not None:
        self.rewind()
        frames = self.read()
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
        sw = self._channels[0].get_sampwidth()
        interleaved = self._interleave_channels()
        if sw > 1:
            interleaved = _byteswap(interleaved, sw)
        self._write_au(filename, interleaved)
```

*Write audio content as an AU file.*

WARNING: a 24-bit file is SAVED AS A 32-BIT ONE, and a u-law or A-law
file is SAVED AS A 16-BIT PCM ONE.

##### Parameters

- **filename**: (*str*) output file name


##### Raises

- *MixChannelError*: the channels have not the same parameters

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



## Class `SphereIO`

### Description

*Opening NIST SPHERE files.*

Supports uncompressed files with 8-bit, 16-bit, 24-bit and 32-bit linear
PCM, u-law and A-law. The compressed files (shorten) are not supported.

WARNING: THE SPHERE FILES CAN ONLY BE READ. THEY CAN'T BE SAVED AS SPHERE.
The audio can be saved in another format, like WAV.

WARNING: THE SAMPLES OF THE FOLLOWING FILES ARE CONVERTED.

- 24-bit samples are converted to 32 bits, without any loss.
- u-law and A-law codes are decoded to 16 bits, without any loss.

##### Example

    >>> sphere_io = SphereIO()
    >>> sphere_io.open("input.sph")
    >>> audioopy.aio.save("output.wav", sphere_io)


### Constructor

#### __init__

```python
def __init__(self):
    """Create a SphereIO instance."""
    super(SphereIO, self).__init__()
```

*Create a SphereIO instance.*



### Public functions

#### open

```python
def open(self, filename: str) -> None:
    """Open a NIST SPHERE file.

        WARNING: 24-bit samples are converted to 32 bits; u-law and A-law
        codes are decoded to 16 bits.

        :param filename: (str) input file name
        :raises: OSError: if the file is not a valid uncompressed SPHERE one

        """
    self._audio_fp = _SphereFile(filename)
```

*Open a NIST SPHERE file.*

WARNING: 24-bit samples are converted to 32 bits; u-law and A-law
codes are decoded to 16 bits.

##### Parameters

- **filename**: (*str*) input file name


##### Raises

- *OSError*: if the file is not a valid uncompressed SPHERE one

#### save

```python
def save(self, filename: str) -> None:
    """Raise an error: the SPHERE files can only be read.

        :param filename: (str) output file name
        :raises: NotImplementedError

        """
    raise NotImplementedError('SphereIO does not support save(). Use another format, like WAV.')
```

*Raise an error: the SPHERE files can only be read.*

##### Parameters

- **filename**: (*str*) output file name


##### Raises

NotImplementedError

#### save_fragment

```python
def save_fragment(self, filename: str, frames: bytes) -> None:
    """Raise an error: the SPHERE files can only be read.

        :param filename: (str) output file name
        :param frames: (bytes) PCM frames to write
        :raises: NotImplementedError

        """
    raise NotImplementedError('SphereIO does not support save_fragment(). Use another format, like WAV.')
```

*Raise an error: the SPHERE files can only be read.*

##### Parameters

- **filename**: (*str*) output file name
- **frames**: (*bytes*) PCM frames to write


##### Raises

NotImplementedError





~ Created using [Clamming](https://github.com/brigitte-bigi/ClammingPy) version 3.3 ~
