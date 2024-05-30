# -*- coding:utf-8 -*-
"""
:filename: tests.test_ipus_searchfor.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the full search for IPUs.

.. _This file is part of AudiooPy:
..

    Copyright (C) 2024 Brigitte Bigi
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

"""

import unittest
import os.path

from audioopy.channel import Channel
from audioopy.aio import open as audio_open
from audioopy.ipus import SearchForIPUs

sample_1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "oriana1.wav")
sample_3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "oriana3.wave")

# ---------------------------------------------------------------------------


class TestSearchForIPUs(unittest.TestCase):

    def test_init(self):
        channel = Channel(framerate=16000, sampwidth=2, frames=b"")
        searcher = SearchForIPUs(channel)
        self.assertEqual(searcher.get_win_length(), 0.02)
        self.assertEqual(searcher.get_vol_threshold(), 0)
        self.assertEqual(searcher.get_min_sil_dur(), 0.25)
        self.assertEqual(searcher.get_min_ipu_dur(), 0.3)
        self.assertEqual(searcher.get_shift_start(), 0.02)
        self.assertEqual(searcher.get_shift_end(), 0.02)

        # various valid win_len
        searcher = SearchForIPUs(channel, win_len=0.002)
        self.assertEqual(searcher.get_win_length(), 0.002)

        searcher = SearchForIPUs(channel, win_len=0.2)
        self.assertEqual(searcher.get_win_length(), 0.2)

        # invalid win_len
        searcher = SearchForIPUs(channel, win_len=0.5)
        self.assertEqual(searcher.get_win_length(), 0.2)

    def test_get_channel(self):
        channel = Channel(framerate=16000, sampwidth=2, frames=b"\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00")
        searcher = SearchForIPUs(channel)
        self.assertEqual(searcher.get_channel().get_frames(), b"\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00")

    def test_get_volumes(self):
        channel = Channel(framerate=16000, sampwidth=2, frames=b"")
        searcher = SearchForIPUs(channel)
        searcher._ChannelSilences__volume_stats._volumes = [0.1, 0.2, 0.3, 0.4, 0.5]
        stats = searcher.get_rms_stats()
        self.assertEqual(stats[0], 0.1)  # min
        self.assertEqual(stats[1], 0.5)  # max
        self.assertAlmostEqual(stats[2], 0.3)  # mean
        self.assertAlmostEqual(stats[3], 0.3)  # median
        self.assertAlmostEqual(stats[4],  0.00471, places=5)  # coefvariation

    def test_ipus_searchfor(self):
        channel = Channel(framerate=16000, sampwidth=2, frames=b"\x01\x02" * 100)
        searcher = SearchForIPUs(channel)
        # Set a high threshold to ensure no silences are detected
        searcher.set_vol_threshold(10000)
        tracks = searcher.get_tracks()
        # so the whole channel is a track
        self.assertEqual(tracks, [(0, 100.0)])

        a1 = audio_open(sample_1)
        # Extract channel
        a1.extract_channel(0)
        # Search for IPUs with default values
        searcher = SearchForIPUs(a1[0], win_len=0.2)

        tracks = searcher.get_tracks(time_domain=True)
        self.assertEqual(tracks, [(1.63, 4.52), (6.38, 9.52), (11.38, 14.67)])


