# -*- coding:utf-8 -*-
"""
:filename: tests.test_channelformatter_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the formatter of a channel with the results of audioop.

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
import statistics
import struct
import unittest

from audioopy.channel import Channel
from audioopy.channelformatter import ChannelFormatter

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

# ---------------------------------------------------------------------------


class TestChannelFormatterReference(unittest.TestCase):
    """Compare the results to the ones of audioop."""

    def setUp(self):
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            self.reference = json.load(fp)

    # -----------------------------------------------------------------------

    def create_formatter(self, name, width, framerate=16000):
        """Return a formatter for a signal of the reference."""
        samples = self.reference["signals"][str(width)][name]
        return ChannelFormatter(Channel(framerate, width, pack(samples, width)))

    # -----------------------------------------------------------------------

    def test_convert(self):
        for width in (1, 2, 4):
            for name, new_width, rate, new_rate, expected in self.reference["convert"][str(width)]:
                formatter = self.create_formatter(name, width, rate)
                formatter.set_sampwidth(new_width)
                formatter.set_framerate(new_rate)
                formatter.convert()
                channel = formatter.get_channel()
                self.assertEqual((new_rate, new_width), (channel.get_framerate(), channel.get_sampwidth()))
                self.assertEqual(pack(expected, new_width), channel.get_frames())

    # -----------------------------------------------------------------------

    def test_sync(self):
        for width in (1, 2, 4):
            for name, new_width, rate, new_rate, expected in self.reference["convert"][str(width)]:
                formatter = self.create_formatter(name, width, rate)
                formatter.sync(Channel(new_rate, new_width))
                self.assertEqual(pack(expected, new_width), formatter.get_channel().get_frames())
        with self.assertRaises(TypeError):
            formatter.sync("channel")

    # -----------------------------------------------------------------------

    def test_convert_initial_channel(self):
        # The given channel is not modified
        frames = pack([1, 2, 3, 4], 2)
        channel = Channel(16000, 2, frames)
        formatter = ChannelFormatter(channel)
        formatter.set_sampwidth(4)
        formatter.convert()
        self.assertEqual((2, frames), (channel.get_sampwidth(), channel.get_frames()))

    # -----------------------------------------------------------------------

    def test_bias(self):
        for width in (1, 2, 4):
            for name, value, expected in self.reference["bias"][str(width)]:
                formatter = self.create_formatter(name, width)
                formatter.bias(value)
                self.assertEqual(pack(expected, width), formatter.get_channel().get_frames())

    # -----------------------------------------------------------------------

    def test_mul(self):
        for width in (1, 2, 4):
            for name, factor, expected in self.reference["mul"][str(width)]:
                formatter = self.create_formatter(name, width)
                formatter.mul(factor)
                self.assertEqual(pack(expected, width), formatter.get_channel().get_frames())

    # -----------------------------------------------------------------------

    def test_remove_offset(self):
        for width in (1, 2, 4):
            for samples in ([100, 101, 102, 104], [-3, -4, -4, -4], [1, 2], [-1, -2], [0, 0], [30, -20, 25, 7, -9]):
                formatter = ChannelFormatter(Channel(16000, width, pack(samples, width)))
                formatter.remove_offset()
                result = unpack(formatter.get_channel().get_frames(), width)
                self.assertLessEqual(abs(statistics.fmean(result)), 0.5)
                # The same value is removed from all the samples
                self.assertEqual(1, len(set(old - new for old, new in zip(samples, result))))

# ---------------------------------------------------------------------------


class TestChannelFormatterFrames(unittest.TestCase):
    """Compare the results to the ones of a list of samples."""

    def test_remove_add_append(self):
        for width in (1, 2, 4):
            samples = list(range(1, 21))
            formatter = ChannelFormatter(Channel(16000, width, pack(samples, width)))

            # The last position is included
            formatter.remove_frames(3, 7)
            del samples[3:8]
            self.assertEqual(samples, unpack(formatter.get_channel().get_frames(), width))

            formatter.add_frames(pack([50, 51, 52], width), 4)
            samples[4:4] = [50, 51, 52]
            self.assertEqual(samples, unpack(formatter.get_channel().get_frames(), width))

            formatter.append_frames(pack([60, 61], width))
            samples.extend([60, 61])
            self.assertEqual(samples, unpack(formatter.get_channel().get_frames(), width))

    # -----------------------------------------------------------------------

    def test_remove_add_append_before_convert(self):
        # The positions are the ones of the current samples, not of the converted ones
        for width in (1, 2, 4):
            for new_width in (1, 2, 4):
                samples = list(range(1, 21))
                formatter = ChannelFormatter(Channel(16000, width, pack(samples, width)))
                formatter.set_sampwidth(new_width)

                formatter.remove_frames(3, 7)
                del samples[3:8]
                self.assertEqual(samples, unpack(formatter.get_channel().get_frames(), width))
                with self.assertRaises(ValueError):
                    formatter.remove_frames(0, 15)

                formatter.add_frames(pack([50], width), 15)
                samples.append(50)
                self.assertEqual(samples, unpack(formatter.get_channel().get_frames(), width))
                with self.assertRaises(ValueError):
                    formatter.add_frames(pack([50], width), 17)

                formatter.append_frames(pack([60], width))
                samples.append(60)
                self.assertEqual(samples, unpack(formatter.get_channel().get_frames(), width))
                if width > 1:
                    with self.assertRaises(ValueError):
                        formatter.append_frames(pack([60], width)[1:])

    # -----------------------------------------------------------------------

    def test_out_of_range(self):
        for width in (1, 2, 4):
            frames = pack([1, 2, 3, 4], width)
            formatter = ChannelFormatter(Channel(16000, width, frames))
            with self.assertRaises(ValueError):
                formatter.remove_frames(0, 4)
            with self.assertRaises(ValueError):
                formatter.add_frames(frames, 5)
            self.assertEqual(frames, formatter.get_channel().get_frames())

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
