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

# ---------------------------------------------------------------------------
# Fallback reader for IEEE 754 float WAV files (format tag 3)
# ---------------------------------------------------------------------------

_WAVE_FORMAT_PCM = 0x0001
_WAVE_FORMAT_IEEE_FLOAT = 0x0003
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

    def _parse_fmt(self, size: int) -> None:
        data = self._fp.read(size)
        fmt_tag = struct.unpack('<H', data[0:2])[0]
        self._nchannels = struct.unpack('<H', data[2:4])[0]
        self._framerate = struct.unpack('<I', data[4:8])[0]
        bits = struct.unpack('<H', data[14:16])[0]

        # Extensible format: actual sub-format starts at byte 24
        if fmt_tag == _WAVE_FORMAT_EXTENSIBLE and size >= 40:
            fmt_tag = struct.unpack('<H', data[24:26])[0]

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
        n_samples = nframes * self._nchannels
        byte_count = n_samples * self._sampwidth_in
        self._fp.seek(self._data_offset + self._pos * self._nchannels * self._sampwidth_in)
        raw = self._fp.read(byte_count)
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


class WaveIO(AudioPCM):
    """Opening and saving Waveform Audio File Format (WAV) files.

    It extends the AudioPCM class to provide functionality for opening and
    saving audio files in the Waveform Audio File Format (WAV).
    Waveform Audio File Format is a Microsoft and IBM audio file format
    standard for storing an audio bitstream on PCs. It is an application of
    the Resource Interchange File Format (RIFF) bitstream format method for
    storing data in "chunks".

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

        :param filename (str) input file name.
        :raises: wave.Error: if the file cannot be opened.

        """
        try:
            self._audio_fp = wave.open(filename, "r")
        except wave.Error:
            self._audio_fp = _FloatWavFile(filename)

    # -----------------------------------------------------------------------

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
            frames = b""
            for _ in range(0, self._channels[0].get_nframes()*sw, sw):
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

    # -----------------------------------------------------------------------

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
