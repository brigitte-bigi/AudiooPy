# -*- coding:utf-8 -*-
"""
:filename: tests.test_channelframes_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the frames of a channel with the results of audioop.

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

import json
import os
import struct
import unittest

from audioopy.audioutils import extract_channel_fragment
from audioopy.channel import Channel
from audioopy.channelframes import ChannelFrames

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "audioopreference.json")
FORMATS = {1: "b", 2: "h", 4: "i"}

# ---------------------------------------------------------------------------


def pack(samples, width):
    """Return the frames of the samples."""
    return struct.pack("<%d%s" % (len(samples), FORMATS[width]), *samples)

# ---------------------------------------------------------------------------


class TestChannelFramesSilence(unittest.TestCase):
    """A sample of silence is 0."""

    def test_append_silence(self):
        frames = ChannelFrames(pack([1, 2], 2))
        self.assertTrue(frames.append_silence(3))
        self.assertEqual(pack([1, 2, 0, 0, 0], 2), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_prepend_silence(self):
        frames = ChannelFrames(pack([1, 2], 2))
        self.assertTrue(frames.prepend_silence(3))
        self.assertEqual(pack([0, 0, 0, 1, 2], 2), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_sampwidth(self):
        for width in (1, 2, 4):
            frames = ChannelFrames(pack([1, 2], width))
            frames.append_silence(3, width)
            frames.prepend_silence(1, width)
            self.assertEqual(pack([0, 1, 2, 0, 0, 0], width), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_silence_of_one_sample(self):
        frames = ChannelFrames()
        self.assertEqual(b"", frames.get_frames())
        frames.set_frames(pack([1, 2], 2))
        self.assertTrue(frames.append_silence(1))
        self.assertTrue(frames.prepend_silence(1))
        self.assertEqual(pack([0, 1, 2, 0], 2), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_no_silence(self):
        frames = ChannelFrames(pack([1, 2], 2))
        for nb_frames in (0, -1, 0.9):
            self.assertFalse(frames.append_silence(nb_frames))
            self.assertFalse(frames.prepend_silence(nb_frames))
        self.assertEqual(pack([1, 2], 2), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_silence_around_a_fragment(self):
        # The sample width of the silence is the one of the channel
        for width in (1, 2, 4):
            channel = Channel(16000, width, pack([1] * 16000, width))
            fragment = extract_channel_fragment(channel, 0.25, 0.75, silence=0.1)
            self.assertEqual((1600 + 8000 + 1600) * width, len(fragment.get_frames()))

# ---------------------------------------------------------------------------


class TestChannelFramesReference(unittest.TestCase):
    """Compare the results to the ones of audioop."""

    def setUp(self):
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            self.reference = json.load(fp)

    # -----------------------------------------------------------------------

    def test_change_sampwidth(self):
        for width in (1, 2, 4):
            signals = self.reference["signals"][str(width)]
            for name, new_width, expected in self.reference["lin2lin"][str(width)]:
                frames = ChannelFrames(pack(signals[name], width))
                frames.change_sampwidth(width, new_width)
                self.assertEqual(pack(expected, new_width), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_resample(self):
        # From 48000 to 16000, the result is an average: it's not the one of audioop
        for width in (1, 2, 4):
            signals = self.reference["signals"][str(width)]
            for case in self.reference["ratecv"][str(width)]:
                name, nb_channels, rate, new_rate = case[:4]
                weights, expected = case[4:6], case[6]
                if nb_channels == 1 and rate != 48000 and weights == [1, 0] and len(signals[name]) > 0:
                    frames = ChannelFrames(pack(signals[name], width))
                    frames.resample(width, rate, new_rate)
                    self.assertEqual(pack(expected, width), frames.get_frames())

    # -----------------------------------------------------------------------

    def test_minval_maxval(self):
        for width in (1, 2, 4):
            nb_bits = 8 * width
            self.assertEqual(-2 ** (nb_bits - 1), ChannelFrames.get_minval(width))
            self.assertEqual(2 ** (nb_bits - 1) - 1, ChannelFrames.get_maxval(width))
            self.assertEqual(0, ChannelFrames.get_minval(width, signed=False))
            self.assertEqual(2 ** nb_bits - 1, ChannelFrames.get_maxval(width, signed=False))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
