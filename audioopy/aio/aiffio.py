# -*- coding: UTF-8 -*-
"""
:filename: audioopy.aio.aiffio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Pure-Python AIFF / AIFF-C (uncompressed) support.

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

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _float80_to_int(data: bytes) -> int:
    """Decode a 10-byte big-endian 80-bit IEEE 754 extended float to int.

    Used to read the sample rate field stored in the COMM chunk.

    :param data: (bytes) exactly 10 bytes
    :return: (int) decoded value (truncated)

    """
    exponent = ((data[0] & 0x7F) << 8) | data[1]
    mantissa = int.from_bytes(data[2:10], 'big')
    if exponent == 0 and mantissa == 0:
        return 0
    value = mantissa * (2.0 ** (exponent - 16383 - 63))
    return int(value)


def _int_to_float80(value: int) -> bytes:
    """Encode an integer as a 10-byte big-endian 80-bit IEEE 754 extended float.

    Used to write the sample rate field in the COMM chunk.

    :param value: (int) positive integer
    :return: (bytes) 10 bytes

    """
    if value == 0:
        return b'\x00' * 10
    exponent = 16383 + 63
    mantissa = value
    while mantissa & 0x8000000000000000 == 0:
        mantissa <<= 1
        exponent -= 1
    return struct.pack('>H', exponent) + struct.pack('>Q', mantissa)


def _byteswap(data: bytes, sampwidth: int) -> bytes:
    """Reverse byte order of each sample in-place (BE ↔ LE).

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
    fmt = '>%d%s' % (n, fmt_map[sampwidth])
    values = struct.unpack(fmt, data)
    fmt_le = '<%d%s' % (n, fmt_map[sampwidth])
    return struct.pack(fmt_le, *values)

# ---------------------------------------------------------------------------


class _AiffFile:
    """Pure-Python reader for uncompressed AIFF and AIFF-C files.

    Exposes the same interface as wave.Wave_read so that AudioPCM can use it
    transparently via _audio_fp.

    Supported AIFF-C compression types: NONE (big-endian PCM), sowt (little-
    endian PCM, as written by macOS/iOS tools).

    The 24-bit samples are converted to 32 bits on the fly, without any loss.

    """

    # AIFF-C compression type → little-endian flag
    _AIFC_COMPRESSIONS = {
        b'NONE': False,
        b'sowt': True,
    }

    def __init__(self, filename: str):
        self._fp = open(filename, 'rb')
        self._nchannels = 0
        self._sampwidth = 0         # width in bytes of the samples in the file
        self._framerate = 0
        self._nframes = 0
        self._data_offset = 0
        self._little_endian = False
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
            raise OSError("Not an AIFF file: file too short.")
        form_id, _, aiff_type = struct.unpack('>4sI4s', header)
        if form_id != b'FORM':
            raise OSError("Not an AIFF file: FORM chunk not found.")
        if aiff_type not in (b'AIFF', b'AIFC'):
            raise OSError("Not an AIFF/AIFF-C file: got %r." % aiff_type)
        is_aifc = (aiff_type == b'AIFC')

        comm_found = False
        ssnd_found = False
        while True:
            chunk_header = self._fp.read(8)
            if len(chunk_header) < 8:
                break
            chunk_id, chunk_size = struct.unpack('>4sI', chunk_header)
            chunk_data_start = self._fp.tell()

            if chunk_id == b'COMM':
                self._parse_comm(chunk_size, is_aifc)
                comm_found = True
            elif chunk_id == b'SSND':
                offset, _ = struct.unpack('>II', self._fp.read(8))
                self._data_offset = self._fp.tell() + offset
                ssnd_found = True

            # Chunks are padded to even byte boundaries
            self._fp.seek(chunk_data_start + chunk_size + (chunk_size & 1))

        if not comm_found:
            raise OSError("AIFF file is missing the COMM chunk.")
        if not ssnd_found:
            raise OSError("AIFF file is missing the SSND chunk.")

    def _parse_comm(self, size: int, is_aifc: bool) -> None:
        data = self._fp.read(size)
        self._nchannels = struct.unpack('>h', data[0:2])[0]
        self._nframes = struct.unpack('>I', data[2:6])[0]
        bits = struct.unpack('>H', data[6:8])[0]
        if bits not in (8, 16, 24, 32):
            raise OSError("AIFF sample width %d bits not supported." % bits)
        self._sampwidth = bits // 8
        self._framerate = _float80_to_int(data[8:18])
        if is_aifc:
            compression = data[18:22]
            if compression not in self._AIFC_COMPRESSIONS:
                raise OSError("AIFF-C compression %r not supported." % compression)
            self._little_endian = self._AIFC_COMPRESSIONS[compression]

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
        if self._sampwidth > 1 and not self._little_endian:
            data = _byteswap(data, self._sampwidth)
        if self._sampwidth == 3:
            data = AudioConverter.frames24to32(data)
        return data

    def getsampwidth(self) -> int:
        if self._sampwidth == 3:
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


class AiffIO(AudioPCM):
    """Opening and saving Audio Interchange File Format (AIFF / AIFF-C) files.

    Pure-Python implementation — no dependency on the removed aifc stdlib module.
    Supports uncompressed AIFF and AIFF-C (compression types NONE and sowt).
    PCM data is always stored as signed samples (8, 16, or 32 bits).

    WARNING: THE FORMAT OF THE 24-BIT FILES IS CHANGED IF THEY ARE SAVED.
    They are converted to 32 bits when they are read. No information is lost,
    BUT THE SAVED FILE IS A 32-BIT ONE.

    :example:
    >>> aiff_io = AiffIO()
    >>> aiff_io.open("input.aiff")
    >>> aiff_io.save("output.aiff")

    """

    def __init__(self):
        """Create an AiffIO instance."""
        super(AiffIO, self).__init__()

    # -----------------------------------------------------------------------

    def open(self, filename: str) -> None:
        """Open an AIFF or AIFF-C file.

        WARNING: 24-bit files are converted to 32 bits. They will be SAVED
        WITH THIS NEW SAMPLE WIDTH.

        :param filename: (str) input file name
        :raises: OSError if the file is not valid uncompressed AIFF/AIFF-C

        """
        self._audio_fp = _AiffFile(filename)

    # -----------------------------------------------------------------------

    def save(self, filename: str) -> None:
        """Write audio content as an AIFF file.

        WARNING: a 24-bit file is SAVED AS A 32-BIT ONE.

        :param filename: (str) output file name
        :raises: MixChannelError: the channels have not the same parameters

        """
        if self._audio_fp is not None:
            self.rewind()
            frames = self.read()
            # read returns LE bytes; swap back to BE for AIFF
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

    # -----------------------------------------------------------------------

    def save_fragment(self, filename: str, frames: bytes) -> None:
        """Write a fragment of frames as an AIFF file.

        The frames are assumed to be in AudiooPy's internal little-endian format.

        :param filename: (str) output file name
        :param frames: (bytes) PCM frames to write

        """
        sw = self.get_sampwidth()
        be_frames = _byteswap(frames, sw) if sw > 1 else frames
        self._write_aiff(filename, be_frames)

    # -----------------------------------------------------------------------

    def _write_aiff(self, filename: str, be_frames: bytes) -> None:
        """Write a complete AIFF file from big-endian PCM frames.

        :param filename: (str) output file name
        :param be_frames: (bytes) PCM data in big-endian byte order

        """
        nchannels = self.get_nchannels()
        sampwidth = self.get_sampwidth()
        framerate = self.get_framerate()
        nframes = len(be_frames) // (nchannels * sampwidth)

        # COMM chunk: 2 + 4 + 2 + 10 = 18 bytes
        comm_data = (
            struct.pack('>h', nchannels) +
            struct.pack('>I', nframes) +
            struct.pack('>H', sampwidth * 8) +
            _int_to_float80(framerate)
        )
        comm_chunk = b'COMM' + struct.pack('>I', len(comm_data)) + comm_data

        # SSND chunk: 8 bytes header (offset + block) + PCM data
        ssnd_data = struct.pack('>II', 0, 0) + be_frames
        ssnd_size = len(ssnd_data)
        ssnd_chunk = b'SSND' + struct.pack('>I', ssnd_size) + ssnd_data
        if ssnd_size & 1:
            ssnd_chunk += b'\x00'  # pad to even

        form_data = b'AIFF' + comm_chunk + ssnd_chunk
        with open(filename, 'wb') as f:
            f.write(b'FORM')
            f.write(struct.pack('>I', len(form_data)))
            f.write(form_data)
