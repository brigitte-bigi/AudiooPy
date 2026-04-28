# -*- coding:utf-8 -*-
"""
:filename: tests.test_auio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the AuIO class and _AuFile parser.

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

from audioopy.aio.auio import AuIO, _AuFile
from audioopy.channel import Channel

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_AU_MAGIC = b'.snd'

# encoding: 2=8-bit, 3=16-bit, 5=32-bit
_ENCODING = {1: 2, 2: 3, 4: 5}


def _make_au_bytes(samples, nchannels=1, sampwidth=2, framerate=16000):
    """Return bytes of a minimal AU file with big-endian PCM samples."""
    if sampwidth == 1:
        raw = struct.pack('%db' % len(samples), *samples)
        encoding = 2
    elif sampwidth == 2:
        raw = struct.pack('>%dh' % len(samples), *samples)
        encoding = 3
    else:
        raw = struct.pack('>%di' % len(samples), *samples)
        encoding = 5

    data_offset = 24
    data_size = len(raw)
    header = struct.pack('>4sIIIII', _AU_MAGIC, data_offset, data_size,
                         encoding, framerate, nchannels)
    return header + raw


def _write_au(samples, nchannels=1, sampwidth=2, framerate=16000):
    """Write a temp AU file and return its path."""
    data = _make_au_bytes(samples, nchannels, sampwidth, framerate)
    with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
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


class TestAuFile(unittest.TestCase):

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            _AuFile("no_such_file.au")

    def test_invalid_magic(self):
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            f.write(b'\x00' * 30)
            path = f.name
        try:
            with self.assertRaises(OSError):
                _AuFile(path)
        finally:
            os.unlink(path)

    def test_unsupported_encoding(self):
        # encoding 1 = µ-law, not supported as raw PCM
        header = struct.pack('>4sIIIII', _AU_MAGIC, 24, 0, 1, 16000, 1)
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            f.write(header)
            path = f.name
        try:
            with self.assertRaises(OSError):
                _AuFile(path)
        finally:
            os.unlink(path)

    def test_properties_mono_16bit(self):
        path = _write_au([0, 1000, -1000, 500], nchannels=1, sampwidth=2, framerate=16000)
        try:
            f = _AuFile(path)
            self.assertEqual(f.getnchannels(), 1)
            self.assertEqual(f.getsampwidth(), 2)
            self.assertEqual(f.getframerate(), 16000)
            self.assertEqual(f.getnframes(), 4)
            f.close()
        finally:
            os.unlink(path)

    def test_readframes_mono_16bit(self):
        samples = [0, 1000, -1000, 32767, -32768]
        path = _write_au(samples, sampwidth=2, framerate=16000)
        try:
            f = _AuFile(path)
            data = f.readframes(len(samples))
            f.close()
            self.assertEqual(list(struct.unpack('<%dh' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_readframes_8bit(self):
        samples = [0, 10, 100, -1, -100, 127, -128]
        path = _write_au(samples, sampwidth=1, framerate=8000)
        try:
            f = _AuFile(path)
            data = f.readframes(len(samples))
            f.close()
            self.assertEqual(list(struct.unpack('%db' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_readframes_partial(self):
        samples = [100, 200, 300, 400, 500]
        path = _write_au(samples, sampwidth=2)
        try:
            f = _AuFile(path)
            data = f.readframes(3)
            self.assertEqual(len(data), 6)
            self.assertEqual(list(struct.unpack('<3h', data)), [100, 200, 300])
            f.close()
        finally:
            os.unlink(path)

    def test_readframes_past_end_returns_empty(self):
        path = _write_au([0, 1], sampwidth=2)
        try:
            f = _AuFile(path)
            f.readframes(2)
            self.assertEqual(f.readframes(10), b'')
            f.close()
        finally:
            os.unlink(path)

    def test_tell_setpos_rewind(self):
        path = _write_au([0, 1, 2, 3, 4], sampwidth=2)
        try:
            f = _AuFile(path)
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
        path = _write_au([0, 1, 2], sampwidth=2)
        try:
            f = _AuFile(path)
            with self.assertRaises(OSError):
                f.setpos(-1)
            with self.assertRaises(OSError):
                f.setpos(100)
            f.close()
        finally:
            os.unlink(path)

    def test_unknown_data_size(self):
        """data_size=0xFFFFFFFF (unknown) must still read frames correctly."""
        samples = [100, 200, -100]
        raw = struct.pack('>3h', *samples)
        header = struct.pack('>4sIIIII', _AU_MAGIC, 24, 0xFFFFFFFF, 3, 16000, 1)
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            f.write(header + raw)
            path = f.name
        try:
            f = _AuFile(path)
            self.assertEqual(f.getnframes(), 3)
            data = f.readframes(3)
            f.close()
            self.assertEqual(list(struct.unpack('<3h', data)), samples)
        finally:
            os.unlink(path)

    def test_stereo_properties(self):
        samples = [0, 0, 1000, -500, -1000, 500, 32000, -32000]
        path = _write_au(samples, nchannels=2, sampwidth=2, framerate=44100)
        try:
            f = _AuFile(path)
            self.assertEqual(f.getnchannels(), 2)
            self.assertEqual(f.getnframes(), 4)
            self.assertEqual(f.getframerate(), 44100)
            f.close()
        finally:
            os.unlink(path)

# ---------------------------------------------------------------------------


class TestAuIO(unittest.TestCase):

    def test_open_missing(self):
        a = AuIO()
        with self.assertRaises(FileNotFoundError):
            a.open("no_such_file.au")

    def test_open_properties(self):
        path = _write_au([0, 1000, -1000], sampwidth=2, framerate=22050)
        try:
            a = AuIO()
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
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            path = f.name
        try:
            a = AuIO()
            a.append_channel(_make_channel(samples, sampwidth=2, framerate=16000))
            a.save(path)

            b = AuIO()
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
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            path = f.name
        try:
            a = AuIO()
            a.append_channel(_make_channel(L, sampwidth=2))
            a.append_channel(_make_channel(R, sampwidth=2))
            a.save(path)

            b = AuIO()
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
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            path = f.name
        try:
            a = AuIO()
            a.append_channel(_make_channel(samples, sampwidth=1, framerate=8000))
            a.save(path)

            b = AuIO()
            b.open(path)
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            self.assertEqual(list(struct.unpack('%db' % len(samples), data)), samples)
        finally:
            os.unlink(path)

    def test_save_from_fp(self):
        samples = [100, 200, -100, -200]
        src = _write_au(samples, sampwidth=2, framerate=16000)
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            dst = f.name
        try:
            a = AuIO()
            a.open(src)
            a.save(dst)

            b = AuIO()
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
        with tempfile.NamedTemporaryFile(suffix='.au', delete=False) as f:
            path = f.name
        try:
            a = AuIO()
            a.append_channel(_make_channel(samples, sampwidth=2, framerate=16000))
            a.save_fragment(path, frames_le)

            b = AuIO()
            b.open(path)
            b.rewind()
            data = b.read_frames(b.get_nframes())
            b.close()
            self.assertEqual(list(struct.unpack('<4h', data)), samples)
        finally:
            os.unlink(path)

