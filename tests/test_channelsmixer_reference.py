# -*- coding:utf-8 -*-
"""
:filename: tests.test_channelsmixer_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the mixer of channels with the results of audioop.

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

from audioopy.audioopyexc import MixChannelError
from audioopy.channel import Channel
from audioopy.channelsmixer import ChannelMixer

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "audioopreference.json")
FORMATS = {1: "b", 2: "h", 4: "i"}

# ---------------------------------------------------------------------------


def pack(samples, width):
    """Return the frames of the samples."""
    return struct.pack("<%d%s" % (len(samples), FORMATS[width]), *samples)


def unpack(frames, width):
    """Return the samples of the frames."""
    return list(struct.unpack("<%d%s" % (len(frames) // width, FORMATS[width]), frames))


def create_mixer(width, *channels):
    """Return a mixer of channels, each one is a list of samples and a factor."""
    mixer = ChannelMixer()
    for samples, factor in channels:
        mixer.append_channel(Channel(16000, width, pack(samples, width)), factor)
    return mixer

# ---------------------------------------------------------------------------


class TestChannelMixerReference(unittest.TestCase):
    """Compare the results to the ones of audioop."""

    def setUp(self):
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            self.reference = json.load(fp)

    # -----------------------------------------------------------------------

    def test_mix(self):
        for width in (1, 2, 4):
            signals = self.reference["signals"][str(width)]
            for name, other, expected in self.reference["add"][str(width)]:
                mixer = create_mixer(width, (signals[name], 1), (other, 1))
                self.assertEqual(expected, unpack(mixer.mix().get_frames(), width))

    # -----------------------------------------------------------------------

    def test_mix_one_channel(self):
        # The mix of only one channel is the channel
        for width in (1, 2, 4):
            for samples in self.reference["signals"][str(width)].values():
                self.assertEqual(samples, unpack(create_mixer(width, (samples, 1)).mix().get_frames(), width))

    # -----------------------------------------------------------------------

    def test_minmax(self):
        for width in (1, 2, 4):
            signals = self.reference["signals"][str(width)]
            for name, expected in self.reference["minmax"][str(width)]:
                if len(signals[name]) > 0:
                    self.assertEqual(tuple(expected), create_mixer(width, (signals[name], 1)).get_minmax())
            # Only positive samples, or only negative ones
            self.assertEqual((3, 9), create_mixer(width, ([5, 3, 9], 1)).get_minmax())
            self.assertEqual((-9, -3), create_mixer(width, ([-5, -3, -9], 1)).get_minmax())
            # There are no samples: same result as AudioFrames
            self.assertEqual((0, 0), create_mixer(width, ([], 1)).get_minmax())

    # -----------------------------------------------------------------------

    def test_mix_factor(self):
        # The mix of only one channel with a factor is rounded like mul()
        for width in (1, 2, 4):
            signals = self.reference["signals"][str(width)]
            for name, factor, expected in self.reference["mul"][str(width)]:
                mixer = create_mixer(width, (signals[name], factor))
                self.assertEqual(expected, unpack(mixer.mix().get_frames(), width))
                if len(expected) > 0:
                    self.assertEqual((min(expected), max(expected)), mixer.get_minmax())

# ---------------------------------------------------------------------------


class TestChannelMixerCalculated(unittest.TestCase):
    """The expected values are calculated by hand."""

    def test_factors(self):
        for width in (2, 4):
            mixer = create_mixer(width, ([100, -100, 0, 40], 0.5), ([8, 8, -8, 0], -0.25), ([1, 2, 3, 4], 2))
            self.assertEqual([50, -48, 8, 28], unpack(mixer.mix().get_frames(), width))

    # -----------------------------------------------------------------------

    def test_attenuator(self):
        for width in (2, 4):
            mixer = create_mixer(width, ([100, -100, 0, 40], 1), ([20, 20, -20, 4], 2))
            self.assertEqual([70, -30, -20, 24], unpack(mixer.mix(attenuator=0.5).get_frames(), width))

    # -----------------------------------------------------------------------

    def test_overflow(self):
        # Only the final sum is limited, not the intermediate ones
        for width in (2, 4):
            highest = 2 ** (8 * width - 1) - 1
            lowest = -highest - 1
            mixer = create_mixer(width, ([highest, lowest, highest], 1), ([highest, lowest, 1], 1),
                                 ([lowest, highest, 0], 1))
            self.assertEqual([highest - 1, lowest, highest], unpack(mixer.mix().get_frames(), width))

    # -----------------------------------------------------------------------

    def test_norm_length(self):
        for width in (1, 2, 4):
            mixer = create_mixer(width, ([1, 2, 3, 4, 5], 1), ([6, 7], 1), ([], 1))
            mixer.norm_length()
            result = [unpack(mixer.get_channel(i).get_frames(), width) for i in range(3)]
            self.assertEqual([[1, 2, 3, 4, 5], [6, 7, 0, 0, 0], [0, 0, 0, 0, 0]], result)

    # -----------------------------------------------------------------------

    def test_norm_length_empty_channels(self):
        mixer = create_mixer(2, ([], 1), ([], 1))
        mixer.norm_length()
        self.assertEqual([0, 0], [mixer.get_channel(i).get_nframes() for i in range(2)])

    # -----------------------------------------------------------------------

    def test_error_channels(self):
        # The sample width, the frame rate, or the number of frames is different
        frames = pack([1, 2, 3, 4], 2)
        for channel, value in ((Channel(16000, 1, frames), 1), (Channel(8000, 2, frames), 2),
                               (Channel(16000, 2, frames[2:]), 3)):
            mixer = create_mixer(2, ([1, 2, 3, 4], 1))
            mixer.append_channel(channel)
            with self.assertRaises(MixChannelError) as context:
                mixer.check_channels()
            self.assertEqual(str(MixChannelError(value)), str(context.exception))

    # -----------------------------------------------------------------------

    def test_norm_length_then_mix(self):
        for width in (1, 2, 4):
            mixer = create_mixer(width, ([1, 2, 3, 4, 5], 1), ([6, 7], 1))
            mixer.norm_length()
            self.assertEqual([7, 9, 3, 4, 5], unpack(mixer.mix().get_frames(), width))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
