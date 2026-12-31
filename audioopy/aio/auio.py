# -*- coding: UTF-8 -*-
"""
:filename: audioopy.aio.auio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Pure-Python AU / SND (Sun Audio) support.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024-2026  Brigitte Bigi, CNRS
    Laboratoire Parole et Langage, Aix-en-Provence, France

    Use of this software is governed by the GNU Affero Public License, version 3.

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

from ..audio import AudioPCM
from ..audioconvert import AudioConverter
from ..audioframes import AudioFrames

# ---------------------------------------------------------------------------
# AU encoding constants
# ---------------------------------------------------------------------------

_AU_MAGIC = b'.snd'

# Supported AU encoding IDs → sample width in bytes
_AU_ENCODINGS = {
    2: 1,   # 8-bit linear PCM
    3: 2,   # 16-bit linear PCM
    5: 4,   # 32-bit linear PCM
}

# AU encoding IDs which are decoded to 16-bit linear PCM: they can only be read
_AU_ULAW = 1
_AU_ALAW = 27

# AU encoding ID of the 24-bit linear PCM, converted to 32 bits: it can only be read
_AU_PCM24 = 4

# Reverse map: sample width → encoding ID
_SAMPWIDTH_TO_ENCODING = {v: k for k, v in _AU_ENCODINGS.items()}

# ---------------------------------------------------------------------------
# Byte-swap helper (shared logic with aiffio, duplicated to keep modules independent)
# ---------------------------------------------------------------------------


def _byteswap(data: bytes, sampwidth: int) -> bytes:
    """Reverse byte order of each sample (BE ↔ LE).

    :param data: (bytes) raw PCM bytes
    :param sampwidth: (int) bytes per sample (2, 3 or 4)
    :return: (bytes) byte-swapped PCM

    """
    if sampwidth == 1:
        return data
    if sampwidth == 3:
        # Only the first and the last bytes of each sample are exchanged
        end = (len(data) // 3) * 3
        swapped = bytearray(data[:end])
        swapped[0::3] = data[2:end:3]
        swapped[2::3] = data[0:end:3]
        return bytes(swapped)
    n = len(data) // sampwidth
    fmt_map = {2: 'H', 4: 'I'}
    fmt_be = '>%d%s' % (n, fmt_map[sampwidth])
    values = struct.unpack(fmt_be, data)
    fmt_le = '<%d%s' % (n, fmt_map[sampwidth])
    return struct.pack(fmt_le, *values)

# ---------------------------------------------------------------------------


class _AuFile:
    """Pure-Python reader for uncompressed AU / SND files.

    Exposes the same interface as wave.Wave_read so that AudioPCM can use it
    transparently via _audio_fp.

    Supported encodings: 2 (8-bit PCM), 3 (16-bit PCM), 4 (24-bit PCM),
    5 (32-bit PCM), 1 (u-law) and 27 (A-law).
    All AU PCM data is big-endian; samples are converted to little-endian on read.
    The u-law and A-law codes are decoded to 16-bit samples on read, and the
    24-bit samples are converted to 32 bits.

    """

    def __init__(self, filename: str):
        self._fp = open(filename, 'rb')
        self._nchannels = 0
        self._encoding = 0
        self._sampwidth = 0         # width in bytes of the samples in the file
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
        header = self._fp.read(24)
        if len(header) < 24:
            raise OSError("Not an AU file: file too short.")
        magic, data_offset, data_size, encoding, framerate, nchannels = \
            struct.unpack('>4sIIIII', header)

        if magic != _AU_MAGIC:
            raise OSError("Not an AU file: magic %r not recognised." % magic)

        if encoding in (_AU_ULAW, _AU_ALAW):
            self._sampwidth = 1
        elif encoding == _AU_PCM24:
            self._sampwidth = 3
        elif encoding in _AU_ENCODINGS:
            self._sampwidth = _AU_ENCODINGS[encoding]
        else:
            raise OSError("AU encoding %d not supported (only 8, 16, 24, 32-bit PCM, u-law and A-law)." % encoding)

        self._encoding = encoding
        self._framerate = framerate
        self._nchannels = nchannels
        self._data_offset = data_offset

        # Skip any annotation / extra header bytes
        if data_offset > 24:
            self._fp.seek(data_offset)

        if data_size == 0xFFFFFFFF:
            # Unknown size: read to EOF to determine nframes
            raw = self._fp.read()
            self._nframes = len(raw) // (self._nchannels * self._sampwidth)
        else:
            self._nframes = data_size // (self._nchannels * self._sampwidth)

    # -----------------------------------------------------------------------
    # wave.Wave_read-compatible interface
    # -----------------------------------------------------------------------

    def readframes(self, nframes: int) -> bytes:
        nframes = min(int(nframes), self._nframes - self._pos)
        if nframes <= 0:
            return b''
        frame_bytes = self._nchannels * self._sampwidth
        self._fp.seek(self._data_offset + self._pos * frame_bytes)
        data = self._fp.read(nframes * frame_bytes)
        # The last sample is ignored if some of its bytes are missing in the file
        data = data[:(len(data) // self._sampwidth) * self._sampwidth]
        self._pos += nframes
        if self._sampwidth > 1:
            data = _byteswap(data, self._sampwidth)
        if self._encoding == _AU_ULAW:
            data = AudioFrames(data, 1).ulaw2lin(2)
        elif self._encoding == _AU_ALAW:
            data = AudioFrames(data, 1).alaw2lin(2)
        elif self._encoding == _AU_PCM24:
            data = AudioConverter.frames24to32(data)
        return data

    def getsampwidth(self) -> int:
        if self._encoding in (_AU_ULAW, _AU_ALAW):
            return 2        # the codes are decoded to int16
        if self._encoding == _AU_PCM24:
            return 4        # 24-bit samples are converted to int32
        return self._sampwidth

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


class AuIO(AudioPCM):
    """Opening and saving AU / SND (Sun Audio) files.

    Pure-Python implementation — no dependency on the removed sunau stdlib module.
    Supports uncompressed AU files with 8-bit, 16-bit, and 32-bit linear PCM.
    The 24-bit, u-law and A-law files can only be read.

    WARNING: THE FORMAT OF THE FOLLOWING FILES IS CHANGED IF THEY ARE SAVED.

    - 24-bit files are converted to 32 bits when they are read. No information
      is lost, BUT THE SAVED FILE IS A 32-BIT ONE.
    - u-law and A-law files are decoded to 16 bits when they are read. No
      information is lost, BUT THE SAVED FILE IS A 16-BIT PCM ONE.

    :example:
    >>> au_io = AuIO()
    >>> au_io.open("input.au")
    >>> au_io.save("output.au")

    """

    def __init__(self):
        """Create an AuIO instance."""
        super(AuIO, self).__init__()

    # -----------------------------------------------------------------------

    def open(self, filename: str) -> None:
        """Open an AU or SND file.

        WARNING: 24-bit files are converted to 32 bits, and u-law and A-law
        files are decoded to 16 bits. They will be SAVED WITH THIS NEW FORMAT.

        :param filename: (str) input file name
        :raises: OSError if the file is not valid uncompressed AU

        """
        self._audio_fp = _AuFile(filename)

    # -----------------------------------------------------------------------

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
            # read returns LE bytes; swap back to BE for AU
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

    # -----------------------------------------------------------------------

    def save_fragment(self, filename: str, frames: bytes) -> None:
        """Write a fragment of frames as an AU file.

        The frames are assumed to be in AudiooPy's internal little-endian format.

        :param filename: (str) output file name
        :param frames: (bytes) PCM frames to write

        """
        sw = self.get_sampwidth()
        be_frames = _byteswap(frames, sw) if sw > 1 else frames
        self._write_au(filename, be_frames)

    # -----------------------------------------------------------------------

    def _write_au(self, filename: str, be_frames: bytes) -> None:
        """Write a complete AU file from big-endian PCM frames.

        :param filename: (str) output file name
        :param be_frames: (bytes) PCM data in big-endian byte order

        """
        nchannels = self.get_nchannels()
        sampwidth = self.get_sampwidth()
        framerate = self.get_framerate()

        if sampwidth not in _SAMPWIDTH_TO_ENCODING:
            raise OSError("AU format does not support %d-byte samples." % sampwidth)

        encoding = _SAMPWIDTH_TO_ENCODING[sampwidth]
        data_offset = 24  # minimal header, no annotation
        data_size = len(be_frames)

        header = struct.pack(
            '>4sIIIII',
            _AU_MAGIC,
            data_offset,
            data_size,
            encoding,
            framerate,
            nchannels,
        )
        with open(filename, 'wb') as f:
            f.write(header)
            f.write(be_frames)
