# -*- coding:utf-8 -*-
"""
:filename: tests.test_aiffio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the AiffIO class and _AiffFile parser.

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

import os
import struct
import tempfile
import unittest

from audioopy.aio.aiffio import AiffIO, _AiffFile, _int_to_float80
from audioopy.channel import Channel

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_aiff_bytes(samples, nchannels=1, sampwidth=2, framerate=16000):
    """Return bytes of a minimal AIFF file with big-endian PCM samples."""
    nframes = len(samples) // nchannels
    if sampwidth == 1:
        raw = struct.pack('%db' % len(samples), *samples)
    elif sampwidth == 2:
        raw = struct.pack('>%dh' % len(samples), *samples)
    else:
        raw = struct.pack('>%di' % len(samples), *samples)

    comm_data = (struct.pack('>h', nchannels) +
                 struct.pack('>I', nframes) +
                 struct.pack('>H', sampwidth * 8) +
                 _int_to_float80(framerate))
    comm_chunk = b'COMM' + struct.pack('>I', len(comm_data)) + comm_data

    ssnd_data = struct.pack('>II', 0, 0) + raw
    ssnd_chunk = b'SSND' + struct.pack('>I', len(ssnd_data)) + ssnd_data

    form_body = b'AIFF' + comm_chunk + ssnd_chunk
    return b'FORM' + struct.pack('>I', len(form_body)) + form_body


def _write_aiff(samples, nchannels=1, sampwidth=2, framerate=16000):
    """Write a temp AIFF file and return its path."""
    data = _make_aiff_bytes(samples, nchannels, sampwidth, framerate)
    with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
        f.write(data)
        return f.name


def _make_channel(samples, sampwidth=2, framerate=16000):
    if sampwidth == 1:
        frames = struct.pack('%db' % len(samples), *samples)
    else:
        frames = struct.pack('<%dh' % len(samples), *samples)
    c = Channel()
    c.set_frames(frames)
    c.set_sampwidth(sampwidth)
    c.set_framerate(framerate)
    return c

# ---------------------------------------------------------------------------


class TestAiffFile(unittest.TestCase):

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            _AiffFile("no_such_file.aiff")

    def test_invalid_magic(self):
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            f.write(b'\x00' * 20)
            path = f.name
        try:
            with self.assertRaises(OSError):
                _AiffFile(path)
        finally:
            os.unlink(path)

    def test_unsupported_bit_depth(self):
        # Build an AIFF with 24-bit (unsupported)
        comm_data = (struct.pack('>h', 1) + struct.pack('>I', 0) +
                     struct.pack('>H', 24) + _int_to_float80(16000))
        comm_chunk = b'COMM' + struct.pack('>I', len(comm_data)) + comm_data
        ssnd_data = struct.pack('>II', 0, 0)
        ssnd_chunk = b'SSND' + struct.pack('>I', len(ssnd_data)) + ssnd_data
        form_body = b'AIFF' + comm_chunk + ssnd_chunk
        data = b'FORM' + struct.pack('>I', len(form_body)) + form_body
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            f.write(data)
            path = f.name
        try:
            with self.assertRaises(OSError):
                _AiffFile(path)
        finally:
            os.unlink(path)

    def test_properties_mono_16bit(self):
        path = _write_aiff([0, 1000, -1000, 500], nchannels=1, sampwidth=2, framerate=16000)
        try:
            f = _AiffFile(path)
            self.assertEqual(f.getnchannels(), 1)
            self.assertEqual(f.getsampwidth(), 2)
            self.assertEqual(f.getframerate(), 16000)
            self.assertEqual(f.getnframes(), 4)
            f.close()
        finally:
            os.unlink(path)

    def test_readframes_mono_16bit(self):
        samples = [0, 1000, -1000, 32767, -32768]
        path = _write_aiff(samples, sampwidth=2, framerate=16000)
        try:
            f = _AiffFile(path)
            data = f.readframes(len(samples))
            f.close()
            self.assertEqual(list(struct.unpack('<%dh' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_readframes_8bit(self):
        samples = [0, 10, 100, -1, -100, 127, -128]
        path = _write_aiff(samples, sampwidth=1, framerate=8000)
        try:
            f = _AiffFile(path)
            data = f.readframes(len(samples))
            f.close()
            self.assertEqual(list(struct.unpack('%db' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_readframes_partial(self):
        samples = [100, 200, 300, 400, 500]
        path = _write_aiff(samples, sampwidth=2)
        try:
            f = _AiffFile(path)
            data = f.readframes(3)
            self.assertEqual(len(data), 6)
            self.assertEqual(list(struct.unpack('<3h', data)), [100, 200, 300])
            f.close()
        finally:
            os.unlink(path)

    def test_readframes_past_end_returns_empty(self):
        path = _write_aiff([0, 1], sampwidth=2)
        try:
            f = _AiffFile(path)
            f.readframes(2)
            self.assertEqual(f.readframes(10), b'')
            f.close()
        finally:
            os.unlink(path)

    def test_tell_setpos_rewind(self):
        path = _write_aiff([0, 1, 2, 3, 4], sampwidth=2)
        try:
            f = _AiffFile(path)
            self.assertEqual(f.tell(), 0)
            f.readframes(2)
            self.assertEqual(f.tell(), 2)
            f.setpos(4)
            self.assertEqual(f.tell(), 4)
            f.rewind()
            self.assertEqual(f.tell(), 0)
            f.close()
        finally:
            os.unlink(path)

    def test_setpos_out_of_range(self):
        path = _write_aiff([0, 1, 2], sampwidth=2)
        try:
            f = _AiffFile(path)
            with self.assertRaises(OSError):
                f.setpos(-1)
            with self.assertRaises(OSError):
                f.setpos(100)
            f.close()
        finally:
            os.unlink(path)

    def test_stereo_properties(self):
        # 2 channels, 4 frames per channel → 8 interleaved samples
        samples = [0, 0, 1000, -500, -1000, 500, 32000, -32000]
        path = _write_aiff(samples, nchannels=2, sampwidth=2, framerate=44100)
        try:
            f = _AiffFile(path)
            self.assertEqual(f.getnchannels(), 2)
            self.assertEqual(f.getnframes(), 4)
            self.assertEqual(f.getframerate(), 44100)
            f.close()
        finally:
            os.unlink(path)

# ---------------------------------------------------------------------------


class TestAiffIO(unittest.TestCase):

    def test_open_missing(self):
        a = AiffIO()
        with self.assertRaises(FileNotFoundError):
            a.open("no_such_file.aiff")

    def test_open_properties(self):
        path = _write_aiff([0, 1000, -1000], sampwidth=2, framerate=22050)
        try:
            a = AiffIO()
            a.open(path)
            self.assertEqual(a.get_nchannels(), 1)
            self.assertEqual(a.get_sampwidth(), 2)
            self.assertEqual(a.get_framerate(), 22050)
            self.assertEqual(a.get_nframes(), 3)
            a.close()
        finally:
            os.unlink(path)

    def test_round_trip_mono_16bit(self):
        samples = [0, 1000, -1000, 32767, -32768, 500]
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            path = f.name
        try:
            a = AiffIO()
            a.append_channel(_make_channel(samples, sampwidth=2, framerate=16000))
            a.save(path)

            b = AiffIO()
            b.open(path)
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            self.assertEqual(list(struct.unpack('<%dh' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_round_trip_stereo_16bit(self):
        L = [0, 1000, -1000, 32000]
        R = [0, -500, 500, -32000]
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            path = f.name
        try:
            a = AiffIO()
            a.append_channel(_make_channel(L, sampwidth=2))
            a.append_channel(_make_channel(R, sampwidth=2))
            a.save(path)

            b = AiffIO()
            b.open(path)
            self.assertEqual(b.get_nchannels(), 2)
            self.assertEqual(b.get_nframes(), len(L))
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            interleaved = struct.unpack('<%dh' % (len(L) * 2), data)
            self.assertEqual(list(interleaved[0::2]), L)
            self.assertEqual(list(interleaved[1::2]), R)
        finally:
            os.unlink(path)

    def test_round_trip_8bit(self):
        samples = [0, 10, 100, -1, -100, 127, -128]
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            path = f.name
        try:
            a = AiffIO()
            a.append_channel(_make_channel(samples, sampwidth=1, framerate=8000))
            a.save(path)

            b = AiffIO()
            b.open(path)
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            self.assertEqual(list(struct.unpack('%db' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_save_from_fp(self):
        samples = [100, 200, -100, -200]
        src = _write_aiff(samples, sampwidth=2, framerate=16000)
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            dst = f.name
        try:
            a = AiffIO()
            a.open(src)
            a.save(dst)

            b = AiffIO()
            b.open(dst)
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            self.assertEqual(list(struct.unpack('<4h', data)), samples)
        finally:
            os.unlink(src)
            os.unlink(dst)

    def test_save_fragment(self):
        samples = [100, 200, -100, -200]
        frames_le = struct.pack('<4h', *samples)
        with tempfile.NamedTemporaryFile(suffix='.aiff', delete=False) as f:
            path = f.name
        try:
            a = AiffIO()
            a.append_channel(_make_channel(samples, sampwidth=2, framerate=16000))
            a.save_fragment(path, frames_le)

            b = AiffIO()
            b.open(path)
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            self.assertEqual(list(struct.unpack('<4h', data)), samples)
        finally:
            os.unlink(path)
