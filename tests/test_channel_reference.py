# -*- coding:utf-8 -*-
"""
:filename: tests.test_channel_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the channel with the results of wave and audioop.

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

import io
import json
import os
import struct
import unittest
import wave

from audioopy.audioopyexc import IntervalError
from audioopy.channel import Channel

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "audioopreference.json")
FORMATS = {1: "b", 2: "h", 4: "i"}

# ---------------------------------------------------------------------------


def pack(samples, width):
    """Return the frames of the samples."""
    return struct.pack("<%d%s" % (len(samples), FORMATS[width]), *samples)

# ---------------------------------------------------------------------------


class TestChannelReading(unittest.TestCase):
    """Compare the position and the frames to the ones of the wave library."""

    def setUp(self):
        self._samples = [((i * 7919) % 2001) - 1000 for i in range(1000)]
        frames = pack(self._samples, 2)
        content = io.BytesIO()
        with wave.open(content, "wb") as fp:
            fp.setnchannels(1)
            fp.setsampwidth(2)
            fp.setframerate(16000)
            fp.writeframes(frames)
        content.seek(0)
        self._wave = wave.open(content, "rb")
        self._channel = Channel(16000, 2, frames)

    # -----------------------------------------------------------------------

    def tearDown(self):
        self._wave.close()

    # -----------------------------------------------------------------------

    def test_nframes(self):
        self.assertEqual(self._wave.getnframes(), self._channel.get_nframes())
        self.assertIsInstance(self._channel.get_nframes(), int)
        self.assertEqual(1000 / 16000, self._channel.get_duration())

    # -----------------------------------------------------------------------

    def test_read(self):
        for nb_frames in (0, 1, 299, 600):
            self.assertEqual(self._wave.readframes(nb_frames), self._channel.get_frames(nb_frames))
            self.assertEqual(self._wave.tell(), self._channel.tell())

    # -----------------------------------------------------------------------

    def test_read_after_the_end(self):
        self._wave.setpos(900)
        self._channel.seek(900)
        for nb_frames in (300, 300):
            self.assertEqual(self._wave.readframes(nb_frames), self._channel.get_frames(nb_frames))
        self.assertEqual(self._wave.tell(), self._channel.tell())

    # -----------------------------------------------------------------------

    def test_read_all(self):
        # The position is ignored, and it is not changed
        self._channel.seek(500)
        self.assertEqual(self._wave.readframes(1000), self._channel.get_frames())
        self.assertEqual(500, self._channel.tell())

    # -----------------------------------------------------------------------

    def test_seek(self):
        for position in (0, 10, 999, 1000):
            self._wave.setpos(position)
            self._channel.seek(position)
            self.assertEqual(self._wave.tell(), self._channel.tell())
            self.assertEqual(self._wave.readframes(5), self._channel.get_frames(5))
        self._channel.seek(-1)
        self.assertEqual(0, self._channel.tell())
        self._channel.seek(1001)
        self.assertEqual(1000, self._channel.tell())
        self._channel.rewind()
        self.assertEqual(0, self._channel.tell())

    # -----------------------------------------------------------------------

    def test_str(self):
        self._channel.seek(10)
        self.assertEqual("Channel: framerate 16000, sampleswidth 2, position 10, nframes 1000", str(self._channel))

# ---------------------------------------------------------------------------


class TestChannelFragment(unittest.TestCase):
    """Compare the fragments to the slices of the list of samples."""

    def test_extract_fragment(self):
        for width in (1, 2, 4):
            samples = [i % 100 - 50 for i in range(1000)]
            channel = Channel(22050, width, pack(samples, width))
            for begin, end in ((0, 0), (0, 1), (1, 1000), (1, 3), (5, 5), (10, 20),
                               (999, 1000), (1000, 1000), (0, 1000), (10, 5000)):
                fragment = channel.extract_fragment(begin, end)
                self.assertEqual(pack(samples[begin:end], width), fragment.get_frames())
                self.assertEqual((22050, width), (fragment.get_framerate(), fragment.get_sampwidth()))
            self.assertEqual(pack(samples[10:], width), channel.extract_fragment(begin=10).get_frames())
            self.assertEqual(pack(samples[:10], width), channel.extract_fragment(end=10).get_frames())
            self.assertEqual(pack(samples, width), channel.extract_fragment().get_frames())
            self.assertEqual(b"", channel.extract_fragment(1001, 1002).get_frames())
            # The positions which are out of range are the ones of the channel
            self.assertEqual(pack(samples[:10], width), channel.extract_fragment(-1, 10).get_frames())
            self.assertEqual(pack(samples[10:], width), channel.extract_fragment(10, -1).get_frames())

    # -----------------------------------------------------------------------

    def test_error_interval(self):
        channel = Channel(16000, 2, pack([1, 2, 3, 4, 5], 2))
        with self.assertRaises(IntervalError) as context:
            channel.extract_fragment(3, 2)
        self.assertEqual(str(IntervalError(3, 2)), str(context.exception))

# ---------------------------------------------------------------------------


class TestChannelMeasures(unittest.TestCase):
    """Compare the measures to the ones of audioop."""

    def test_measures(self):
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            reference = json.load(fp)
        for width in (1, 2, 4):
            signals = reference["signals"][str(width)]
            for name, expected in reference["rms"][str(width)]:
                self.assertEqual(expected, int(Channel(16000, width, pack(signals[name], width)).rms()))
            for name, expected in reference["cross"][str(width)]:
                if len(signals[name]) > 0:
                    self.assertEqual(expected, Channel(16000, width, pack(signals[name], width)).get_cross())

    # -----------------------------------------------------------------------

    def test_clipping_rate(self):
        # The highest values are 127, 32767 and 2147483647
        for width in (1, 2, 4):
            highest = 2 ** (8 * width - 1) - 1
            channel = Channel(16000, width, pack([0, highest // 4, highest, -highest - 1], width))
            self.assertEqual(0.5, channel.clipping_rate(0.5))
            self.assertEqual(0.75, channel.clipping_rate(0.2))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
