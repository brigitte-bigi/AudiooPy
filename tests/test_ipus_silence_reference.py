# -*- coding:utf-8 -*-
"""
:filename: tests.test_ipus_silence_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the silences with the ones of a created signal.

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

import math
import struct
import unittest

from audioopy.channel import Channel
from audioopy.ipus.channelsilences import ChannelSilences

# ---------------------------------------------------------------------------


class TestSilencesBoundaries(unittest.TestCase):
    """Compare the silences to the ones of a created signal."""

    FRAMERATE = 16000
    # The sound is between these positions, in a signal of 1.5 seconds
    SOUND_BEGIN = 8059
    SOUND_END = 16059

    def setUp(self):
        samples = [0] * 24000
        for i in range(self.SOUND_BEGIN, self.SOUND_END):
            samples[i] = int(8000 * math.sin(2 * math.pi * 1000 * i / self.FRAMERATE + 0.4))
        self._channel = Channel(self.FRAMERATE, 2, struct.pack("<%dh" % len(samples), *samples))

    # -----------------------------------------------------------------------

    def test_boundaries(self):
        # The highest difference is 2 windows of 1 ms
        for win_len, vagueness in ((0.01, 0.001), (0.01, 0.0005), (0.01, 0.), (0.002, 0.0005), (0.001, 0.001)):
            silences = ChannelSilences(self._channel, win_len, vagueness)
            silences.search_silences(threshold=200)
            silences.filter_silences(200, 0.1)
            self.assertEqual(2, len(silences))
            self.assertEqual(0, silences[0][0])
            self.assertLessEqual(abs(self.SOUND_BEGIN - silences[0][1]), 32)
            self.assertLessEqual(abs(self.SOUND_END - silences[1][0]), 32)
            self.assertEqual(24000, silences[1][1])

    # -----------------------------------------------------------------------

    def test_refine(self):
        silences = ChannelSilences(self._channel, 0.01, 0.005)
        for win_length in (0.001, 0.0005):
            begin = silences.refine(self.SOUND_BEGIN, 200, win_length, direction=1)
            self.assertLessEqual(abs(self.SOUND_BEGIN - begin), 16)
            end = silences.refine(self.SOUND_END, 200, win_length, direction=-1)
            self.assertLessEqual(abs(self.SOUND_END - end), 16)

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
