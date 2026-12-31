# -*- coding: UTF-8 -*-
"""
:filename: audioopy.aio.waveio.py
:author: Brigitte Bigi
:contributor: Nicolas Chazeau
:contact: contact@sppas.org
:summary: Microsoft WAV support.

.. _This file was initially part of SPPAS: <https://sppas.org>
.. _This file is now part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024-2026  Brigitte Bigi, CNRS
    Laboratoire Parole et Langage, Aix-en-Provence, France

    This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU Affero General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU Affero General Public License for more details.

    You should have received a copy of the GNU Affero General Public License
    along with this program. If not, see <https://www.gnu.org/licenses/>.

    This banner notice must not be removed.

    ---------------------------------------------------------------------

"""

from __future__ import annotations
import struct
import wave

from ..audio import AudioPCM
from ..audioconvert import AudioConverter
from ..audioframes import AudioFrames
from .sphereio import _SphereFile

# ---------------------------------------------------------------------------
# Fallback reader for IEEE 754 float WAV files (format tag 3)
# ---------------------------------------------------------------------------

_WAVE_FORMAT_PCM = 0x0001
_WAVE_FORMAT_IEEE_FLOAT = 0x0003
_WAVE_FORMAT_ALAW = 0x0006
_WAVE_FORMAT_MULAW = 0x0007
_WAVE_FORMAT_EXTENSIBLE = 0xFFFE


class _FloatWavFile:
    """Fallback WAV reader for IEEE 754 float32/float64 files.

    Python's wave module rejects format tag 3 (IEEE float).  This reader
    parses the RIFF/WAV header manually and converts float samples to int16
    on the fly, so the rest of AudiooPy sees ordinary 16-bit PCM.

    Supported input: float32 (4 bytes/sample) and float64 (8 bytes/sample).
    Output sampwidth is always 2 (int16, little-endian).

    """

    def __init__(self, filename: str):
        self._fp = open(filename, 'rb')
        self._nchannels = 0
        self._sampwidth_in = 0      # float width in bytes (4 or 8)
        self._framerate = 0
        self._nframes = 0
        self._data_offset = 0
        self._pos = 0
        try:
            self._parse_header()
        except Exception:
            self._fp.close()
            raise

    # -----------------------------------------------------------------------

    def _parse_header(self) -> None:
        header = self._fp.read(12)
        if len(header) < 12:
            raise OSError("Not a WAV file: too short.")
        riff_id, _, wave_id = struct.unpack('<4sI4s', header)
        if riff_id != b'RIFF' or wave_id != b'WAVE':
            raise OSError("Not a WAV file: RIFF/WAVE marker not found.")

        fmt_found = False
        data_size = 0

        while True:
            chunk_hdr = self._fp.read(8)
            if len(chunk_hdr) < 8:
                break
            chunk_id, chunk_size = struct.unpack('<4sI', chunk_hdr)
            chunk_start = self._fp.tell()

            if chunk_id == b'fmt ':
                self._parse_fmt(chunk_size)
                fmt_found = True
            elif chunk_id == b'data':
                self._data_offset = self._fp.tell()
                data_size = chunk_size

            self._fp.seek(chunk_start + chunk_size + (chunk_size & 1))

        if not fmt_found:
            raise OSError("WAV file is missing the fmt chunk.")
        if not self._data_offset:
            raise OSError("WAV file is missing the data chunk.")

        frame_bytes = self._nchannels * self._sampwidth_in
        self._nframes = data_size // frame_bytes if frame_bytes else 0

    def _read_fmt(self, size: int) -> tuple:
        """Assign the number of channels and the frame rate from the fmt chunk.

        :param size: (int) size of the chunk
        :return: (int, int) format tag and number of bits of a sample

        """
        data = self._fp.read(size)
        fmt_tag = struct.unpack('<H', data[0:2])[0]
        self._nchannels = struct.unpack('<H', data[2:4])[0]
        self._framerate = struct.unpack('<I', data[4:8])[0]
        bits = struct.unpack('<H', data[14:16])[0]

        # Extensible format: actual sub-format starts at byte 24
        if fmt_tag == _WAVE_FORMAT_EXTENSIBLE and size >= 40:
            fmt_tag = struct.unpack('<H', data[24:26])[0]

        return fmt_tag, bits

    def _parse_fmt(self, size: int) -> None:
        fmt_tag, bits = self._read_fmt(size)
        if fmt_tag != _WAVE_FORMAT_IEEE_FLOAT:
            raise OSError(
                "Expected IEEE float WAV (format 3), got format %d. "
                "Use wave.open() for integer PCM files." % fmt_tag
            )
        if bits not in (32, 64):
            raise OSError("Float WAV with %d-bit samples is not supported." % bits)

        self._sampwidth_in = bits // 8

    # -----------------------------------------------------------------------
    # wave.Wave_read-compatible interface
    # -----------------------------------------------------------------------

    def readframes(self, nframes: int) -> bytes:
        nframes = min(int(nframes), self._nframes - self._pos)
        if nframes <= 0:
            return b''
        byte_count = nframes * self._nchannels * self._sampwidth_in
        self._fp.seek(self._data_offset + self._pos * self._nchannels * self._sampwidth_in)
        raw = self._fp.read(byte_count)
        # The last sample is ignored if some of its bytes are missing in the file
        n_samples = len(raw) // self._sampwidth_in
        raw = raw[:n_samples * self._sampwidth_in]
        self._pos += nframes

        fmt_char = 'f' if self._sampwidth_in == 4 else 'd'
        floats = struct.unpack('<%d%s' % (n_samples, fmt_char), raw)

        ints = []
        for v in floats:
            # NaN/Inf guard: neither comparison is True for NaN
            if not (-1.0 <= v <= 1.0):
                if v > 1.0:
                    v = 1.0
                elif v < -1.0:
                    v = -1.0
                else:
                    v = 0.0     # NaN
            ints.append(int(round(v * 32767.0)))

        return struct.pack('<%dh' % n_samples, *ints)

    def getsampwidth(self) -> int:
        return 2        # always int16 output

    def getframerate(self) -> int:
        return self._framerate

    def getnframes(self) -> int:
        return self._nframes

    def getnchannels(self) -> int:
        return self._nchannels

    def setpos(self, pos: int) -> None:
        if pos < 0 or pos > self._nframes:
            raise OSError("Position %d out of range." % pos)
        self._pos = pos

    def tell(self) -> int:
        return self._pos

    def rewind(self) -> None:
        self._pos = 0

    def close(self) -> None:
        self._fp.close()

# ---------------------------------------------------------------------------
# Reader for 8-bit, 16-bit, 24-bit and 32-bit PCM WAV files
# ---------------------------------------------------------------------------


class _IntWavFile(_FloatWavFile):
    """Reader of the PCM WAV files, with or without an extensible format.

    Supported input: 8, 16, 24 and 32 bits. On the fly, the 8-bit samples are
    converted from unsigned to signed ones, and the 24-bit samples are converted
    to 32 bits, without any loss, so the rest of AudiooPy sees ordinary PCM.
    The wave module can't be used for the files with an extensible format
    because it rejects them before Python 3.12.

    """

    def _parse_fmt(self, size: int) -> None:
        fmt_tag, bits = self._read_fmt(size)
        if fmt_tag != _WAVE_FORMAT_PCM or bits not in (8, 16, 24, 32):
            raise OSError("Expected 8, 16, 24 or 32-bit PCM WAV, got format %d with %d bits." % (fmt_tag, bits))

        self._sampwidth_in = bits // 8

    # -----------------------------------------------------------------------

    def readframes(self, nframes: int) -> bytes:
        nframes = min(int(nframes), self._nframes - self._pos)
        if nframes <= 0:
            return b''
        frame_bytes = self._nchannels * self._sampwidth_in
        self._fp.seek(self._data_offset + self._pos * frame_bytes)
        raw = self._fp.read(nframes * frame_bytes)
        self._pos += nframes
        if self._sampwidth_in == 1:
            return AudioConverter.change_sign(raw)
        if self._sampwidth_in == 3:
            return AudioConverter.frames24to32(raw)
        return raw

    # -----------------------------------------------------------------------

    def getsampwidth(self) -> int:
        if self._sampwidth_in == 3:
            return 4        # 24-bit samples are converted to int32
        return self._sampwidth_in

# ---------------------------------------------------------------------------
# Reader for A-law and u-law WAV files
# ---------------------------------------------------------------------------


class _LawWavFile(_FloatWavFile):
    """Reader of the A-law and u-law (G.711) WAV files.

    The codes of 8 bits are decoded to 16-bit samples on the fly, so the rest
    of AudiooPy sees ordinary 16-bit PCM.

    """

    def _parse_fmt(self, size: int) -> None:
        self._fmt_tag, bits = self._read_fmt(size)
        if self._fmt_tag not in (_WAVE_FORMAT_ALAW, _WAVE_FORMAT_MULAW) or bits != 8:
            raise OSError("Expected A-law or u-law WAV, got format %d with %d bits." % (self._fmt_tag, bits))

        self._sampwidth_in = 1

    # -----------------------------------------------------------------------

    def readframes(self, nframes: int) -> bytes:
        nframes = min(int(nframes), self._nframes - self._pos)
        if nframes <= 0:
            return b''
        self._fp.seek(self._data_offset + self._pos * self._nchannels)
        codes = AudioFrames(self._fp.read(nframes * self._nchannels), 1)
        self._pos += nframes
        if self._fmt_tag == _WAVE_FORMAT_ALAW:
            return codes.alaw2lin(2)
        return codes.ulaw2lin(2)

# ---------------------------------------------------------------------------
# Reader for 8-bit PCM WAV files
# ---------------------------------------------------------------------------


class _UnsignedWavFile:
    """Reader of the 8-bit PCM WAV files.

    The 8-bit samples are unsigned in a WAV file, while they are signed in the
    other formats. This reader converts them on the fly, so the rest of
    AudiooPy sees ordinary signed samples.

    """

    def __init__(self, wave_fp: wave.Wave_read):
        self._fp = wave_fp

    # -----------------------------------------------------------------------
    # wave.Wave_read-compatible interface
    # -----------------------------------------------------------------------

    def readframes(self, nframes: int) -> bytes:
        return AudioConverter.change_sign(self._fp.readframes(nframes))

    def getsampwidth(self) -> int:
        return self._fp.getsampwidth()

    def getframerate(self) -> int:
        return self._fp.getframerate()

    def getnframes(self) -> int:
        return self._fp.getnframes()

    def getnchannels(self) -> int:
        return self._fp.getnchannels()

    def setpos(self, pos: int) -> None:
        self._fp.setpos(pos)

    def tell(self) -> int:
        return self._fp.tell()

    def rewind(self) -> None:
        self._fp.rewind()

    def close(self) -> None:
        self._fp.close()

# ---------------------------------------------------------------------------


class WaveIO(AudioPCM):
    """Opening and saving Waveform Audio File Format (WAV) files.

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

    :example:
    >>> # Create an instance and open the WAV file
    >>> wave_io = WaveIO()
    >>> wave_io.open("input.wav")
    >>> # Save the audio content to a new WAV file
    >>> wave_io.save("output.wav")
    >>> # Save a fragment of the audio content to a new WAV file
    >>> frames = wave_io.read_frames(1000)
    >>> wave_io.save_fragment("fragment.wav", frames)

    """
    def __init__(self):
        """Create a WaveIO instance."""
        super(WaveIO, self).__init__()

    # -----------------------------------------------------------------------

    def open(self, filename: str) -> None:
        """Get an audio from a Waveform Audio File Format file.

        WARNING: 24-bit files are converted to 32 bits; float, A-law and u-law
        files are converted to 16 bits. They will be SAVED WITH THIS NEW FORMAT.
        A NIST SPHERE file can be opened too, but it will be SAVED AS A WAV ONE.

        :param filename (str) input file name.
        :raises: wave.Error: if the file cannot be opened.

        """
        try:
            self._audio_fp = wave.open(filename, "r")
            if self._audio_fp.getsampwidth() == 1:
                self._audio_fp = _UnsignedWavFile(self._audio_fp)
            elif self._audio_fp.getsampwidth() == 3:
                self._audio_fp.close()
                self._audio_fp = _IntWavFile(filename)
        except wave.Error:
            self._audio_fp = self._open_other_format(filename)

    # -----------------------------------------------------------------------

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
                # Not the format of this reader
                continue

        return _FloatWavFile(filename)

    # -----------------------------------------------------------------------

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

    # -----------------------------------------------------------------------

    def save_fragment(self, filename: str, frames: bytes) -> None:
        """Write an audio content as a Waveform Audio File Format file.

        The samples of the given frames are signed, whatever the sample width.

        :param filename: (str) output filename.
        :param frames: (bytes) the frames to write

        """
        if self.get_sampwidth() == 1:
            # The 8-bit samples are unsigned in a WAV file
            frames = AudioConverter.change_sign(frames)

        f = wave.Wave_write(filename)
        f.setnchannels(self.get_nchannels())
        f.setsampwidth(self.get_sampwidth())
        f.setframerate(self.get_framerate())
        try:
            f.writeframes(frames)
        finally:
            f.close()
