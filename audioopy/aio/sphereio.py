# -*- coding: UTF-8 -*-
"""
:filename: audioopy.aio.sphereio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Pure-Python reader of the NIST SPHERE files.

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

from ..audio import AudioPCM
from ..audioconvert import AudioConverter
from ..audioframes import AudioFrames

# ---------------------------------------------------------------------------
# SPHERE constants
# ---------------------------------------------------------------------------

_SPHERE_MAGIC = b'NIST_1A\n'

# The magic number and the size of the header are 2 lines of 8 bytes
_SPHERE_PREFIX_SIZE = 16

# Supported values of the field "sample_coding"
_SPHERE_PCM = ("pcm",)
_SPHERE_ULAW = ("ulaw", "mu-law")
_SPHERE_ALAW = ("alaw",)

# Supported values of the field "sample_byte_format"
_SPHERE_LITTLE_ENDIAN = ("01", "012", "0123")
_SPHERE_BIG_ENDIAN = ("10", "210", "3210")

# ---------------------------------------------------------------------------
# Byte-swap helper (duplicated to keep modules independent)
# ---------------------------------------------------------------------------


def _byteswap(data: bytes, sampwidth: int) -> bytes:
    """Reverse byte order of each sample.

    :param data: (bytes) raw PCM bytes
    :param sampwidth: (int) bytes per sample
    :return: (bytes) byte-swapped PCM, without the incomplete sample at the end

    """
    end = (len(data) // sampwidth) * sampwidth
    swapped = bytearray(end)
    for i in range(sampwidth):
        swapped[i::sampwidth] = data[sampwidth - 1 - i:end:sampwidth]
    return bytes(swapped)

# ---------------------------------------------------------------------------


class _SphereFile:
    """Pure-Python reader for uncompressed NIST SPHERE files.

    Exposes the same interface as wave.Wave_read so that AudioPCM can use it
    transparently via _audio_fp.

    Supported codings: pcm (8, 16, 24 and 32 bits), u-law and A-law.
    The frames are converted to little-endian on read. The 24-bit samples are
    converted to 32 bits, and the u-law and A-law codes to 16-bit samples.

    """

    def __init__(self, filename: str):
        self._fp = open(filename, 'rb')
        self._nchannels = 0
        self._coding = ""
        self._sampwidth = 0         # width in bytes of the samples in the file
        self._big_endian = False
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

    @staticmethod
    def is_sphere(filename: str) -> bool:
        """Return True if the file starts like a SPHERE one.

        :param filename: (str) input file name

        """
        with open(filename, 'rb') as fp:
            return fp.read(len(_SPHERE_MAGIC)) == _SPHERE_MAGIC

    # -----------------------------------------------------------------------

    def _parse_header(self) -> None:
        """Assign the parameters of the audio from the header.

        :raises: OSError: if the file is not a supported SPHERE one

        """
        fields = self._read_fields()
        try:
            self._nchannels = int(fields["channel_count"])
            self._sampwidth = int(fields["sample_n_bytes"])
            self._framerate = int(float(fields["sample_rate"]))
            if "sample_count" in fields:
                self._nframes = int(fields["sample_count"])
        except KeyError as e:
            raise OSError("SPHERE header without the field %s." % e)
        except ValueError as e:
            raise OSError("Invalid value in the SPHERE header: %s." % e)
        if self._nchannels < 1:
            raise OSError("SPHERE file with %d channels." % self._nchannels)

        self._coding = fields.get("sample_coding", "pcm")
        self._check_coding()
        if self._sampwidth > 1:
            self._big_endian = self._is_big_endian(fields.get("sample_byte_format", ""))

        if "sample_count" not in fields:
            # Unknown size: the number of frames is the one of the file
            data_size = self._fp.seek(0, 2) - self._data_offset
            self._nframes = max(0, data_size) // (self._nchannels * self._sampwidth)

    # -----------------------------------------------------------------------

    def _read_fields(self) -> dict:
        """Read the header, and assign the position of the samples.

        Each line of the header is made of a name, a type and a value. The
        lines starting with a semicolon are comments.

        :return: (dict) name of a field: value of the field
        :raises: OSError: if the header is not valid

        """
        prefix = self._fp.read(_SPHERE_PREFIX_SIZE)
        if prefix.startswith(_SPHERE_MAGIC) is False:
            raise OSError("Not a SPHERE file: magic %r not recognised." % prefix[:8])
        try:
            self._data_offset = int(prefix[8:])
        except ValueError:
            raise OSError("Invalid size of the SPHERE header: %r." % prefix[8:])

        header = self._fp.read(max(0, self._data_offset - _SPHERE_PREFIX_SIZE))
        fields = dict()
        for line in header.decode("latin-1").split("\n"):
            if line.strip() == "end_head":
                return fields
            content = line.split(None, 2)
            if len(content) == 3 and line.startswith(";") is False:
                fields[content[0]] = content[2].strip()

        raise OSError("SPHERE header without end.")

    # -----------------------------------------------------------------------

    def _check_coding(self) -> None:
        """Check if the samples can be read.

        :raises: OSError: if the coding or the sample width is not supported

        """
        if self._coding in _SPHERE_PCM:
            widths = (1, 2, 3, 4)
        elif self._coding in _SPHERE_ULAW or self._coding in _SPHERE_ALAW:
            widths = (1,)
        else:
            raise OSError("SPHERE coding '%s' not supported (only uncompressed PCM, u-law and A-law)." % self._coding)
        if self._sampwidth not in widths:
            raise OSError("SPHERE coding '%s' with %d-byte samples not supported." % (self._coding, self._sampwidth))

    # -----------------------------------------------------------------------

    @staticmethod
    def _is_big_endian(byte_format: str) -> bool:
        """Return True if the first byte of the samples is the highest one.

        :param byte_format: (str) value of the field "sample_byte_format"
        :raises: OSError: if the order of the bytes is unknown

        """
        if byte_format in _SPHERE_BIG_ENDIAN:
            return True
        if byte_format in _SPHERE_LITTLE_ENDIAN:
            return False
        raise OSError("SPHERE byte format '%s' not supported." % byte_format)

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
        self._pos += nframes
        if self._big_endian is True:
            data = _byteswap(data, self._sampwidth)
        if self._coding in _SPHERE_ULAW:
            return AudioFrames(data, 1).ulaw2lin(2)
        if self._coding in _SPHERE_ALAW:
            return AudioFrames(data, 1).alaw2lin(2)
        if self._sampwidth == 3:
            return AudioConverter.frames24to32(data)
        return data

    def getsampwidth(self) -> int:
        if self._coding not in _SPHERE_PCM:
            return 2
        if self._sampwidth == 3:
            return 4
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


class SphereIO(AudioPCM):
    """Opening NIST SPHERE files.

    Supports uncompressed files with 8-bit, 16-bit, 24-bit and 32-bit linear
    PCM, u-law and A-law. The compressed files (shorten) are not supported.

    WARNING: THE SPHERE FILES CAN ONLY BE READ. THEY CAN'T BE SAVED AS SPHERE.
    The audio can be saved in another format, like WAV.

    WARNING: THE SAMPLES OF THE FOLLOWING FILES ARE CONVERTED.

    - 24-bit samples are converted to 32 bits, without any loss.
    - u-law and A-law codes are decoded to 16 bits, without any loss.

    :example:
    >>> sphere_io = SphereIO()
    >>> sphere_io.open("input.sph")
    >>> audioopy.aio.save("output.wav", sphere_io)

    """

    def __init__(self):
        """Create a SphereIO instance."""
        super(SphereIO, self).__init__()

    # -----------------------------------------------------------------------

    def open(self, filename: str) -> None:
        """Open a NIST SPHERE file.

        WARNING: 24-bit samples are converted to 32 bits; u-law and A-law
        codes are decoded to 16 bits.

        :param filename: (str) input file name
        :raises: OSError: if the file is not a valid uncompressed SPHERE one

        """
        self._audio_fp = _SphereFile(filename)

    # -----------------------------------------------------------------------

    def save(self, filename: str) -> None:
        """Raise an error: the SPHERE files can only be read.

        :param filename: (str) output file name
        :raises: NotImplementedError

        """
        raise NotImplementedError("SphereIO does not support save(). Use another format, like WAV.")

    # -----------------------------------------------------------------------

    def save_fragment(self, filename: str, frames: bytes) -> None:
        """Raise an error: the SPHERE files can only be read.

        :param filename: (str) output file name
        :param frames: (bytes) PCM frames to write
        :raises: NotImplementedError

        """
        raise NotImplementedError("SphereIO does not support save_fragment(). Use another format, like WAV.")
