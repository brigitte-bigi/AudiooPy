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

    # -----------------------------------------------------------------------

    def create_slope_channel(self, begin, end, duration):
        """Return a channel in which the sound rises and falls slowly, in a noise."""
        ramp = int(duration * self.FRAMERATE)
        samples = [20, -20] * 12000
        for i in range(begin, end):
            distance = min(i - begin, end - 1 - i, ramp)
            volume = 20 * math.pow(200, distance / ramp)
            samples[i] = int(volume * math.sin(2 * math.pi * 1000 * i / self.FRAMERATE + 0.4))
        return Channel(self.FRAMERATE, 2, struct.pack("<%dh" % len(samples), *samples))

    # -----------------------------------------------------------------------

    def test_tracks_with_a_slope(self):
        # The maximum duration is long enough: the boundaries are the ones of the signal
        begin, end = 8000, 16000
        for duration, shift in ((0.025, 0.02), (0.025, 0.1), (0.06, 0.06), (0.06, 0.1)):
            for win_len in (0.01, 0.02):
                silences = ChannelSilences(self.create_slope_channel(begin, end, duration), win_len, 0.005)
                silences.search_silences(threshold=1000)
                silences.filter_silences(500, 0.1)
                tracks = silences.extract_tracks(0.1, shift, shift)
                self.assertEqual(1, len(tracks))
                self.assertLessEqual(abs(begin - tracks[0][0]), 0.005 * self.FRAMERATE)
                self.assertLessEqual(abs(end - tracks[0][1]), 0.005 * self.FRAMERATE)

    # -----------------------------------------------------------------------

    def test_refine_maximum_duration(self):
        # The volume of the silence rises, then falls, very slowly
        samples = [10 + i // 4 for i in range(8000)]
        samples = [s if i % 2 == 0 else -s for i, s in enumerate(samples)]
        samples.extend([8000, -8000] * 4000)
        samples.extend(reversed(samples[:8000]))
        channel = Channel(self.FRAMERATE, 2, struct.pack("<%dh" % len(samples), *samples))
        for win_len in (0.01, 0.02):
            silences = ChannelSilences(channel, win_len, 0.005)
            for max_dur in (0., 0.01, 0.02, 0.06):
                shift = round(max_dur * self.FRAMERATE)
                self.assertEqual(8000 - shift, silences.refine(8000, 3000, 0.005, 1, max_dur))
                self.assertEqual(16000 + shift, silences.refine(16000, 3000, 0.005, -1, max_dur))

    # -----------------------------------------------------------------------

    def test_window_without_an_integer_number_of_samples(self):
        # A window of 10 ms is 110.25 samples at 11025 Hz, and 220.5 at 22050 Hz
        for framerate in (11025, 22050):
            samples = list()
            for _ in range(20):
                samples.extend([0] * (framerate // 2))
                samples.extend([8000, -8000] * (framerate // 4))
            begin = len(samples) - 2 * (framerate // 4)
            samples.extend([0] * framerate)
            channel = Channel(framerate, 2, struct.pack("<%dh" % len(samples), *samples))
            silences = ChannelSilences(channel, 0.01, 0.0025)
            silences.search_silences(threshold=1000)
            silences.filter_silences(500, 0.25)
            self.assertEqual(21, len(silences))
            # The boundaries of the last sound are the ones of the signal, with a precision of 5 ms
            self.assertLessEqual(abs(begin - silences[19][1]), 0.005 * framerate)
            self.assertLessEqual(abs(len(samples) - framerate - silences[20][0]), 0.005 * framerate)

    # -----------------------------------------------------------------------

    def test_vagueness_is_lower_than_the_window(self):
        silences = ChannelSilences(self._channel, 0.02, 0.02)
        silences.set_win_length(0.005)
        self.assertLessEqual(silences.get_vagueness(), silences.get_win_length())

    # -----------------------------------------------------------------------

    def test_set_silences_invalid_type(self):
        silences = ChannelSilences(self._channel)
        for invalid in (5, 2.5, None):
            with self.assertRaises(TypeError):
                silences.set_silences([invalid])

# ---------------------------------------------------------------------------


class TestSilencesFromTracks(unittest.TestCase):
    """Compare the silences to the ones expected if the short tracks are silences."""

    NFRAMES = 80000

    def setUp(self):
        self._silences = ChannelSilences(Channel(8000, 2, bytes(2 * self.NFRAMES)))

    # -----------------------------------------------------------------------

    def filter(self, silences):
        """Return the silences without the tracks during less than 0.6 seconds, i.e. 4800 frames."""
        self._silences.set_silences(silences)
        self._silences.filter_silences_from_tracks(0.6)
        return list(self._silences)

    # -----------------------------------------------------------------------

    def test_short_track_between_silences(self):
        result = self.filter([(0, 8000), (24000, 32000), (32800, 40000), (64000, 80000)])
        self.assertEqual([(0, 8000), (24000, 40000), (64000, 80000)], result)

    # -----------------------------------------------------------------------

    def test_short_first_track(self):
        result = self.filter([(0, 8000), (8800, 16000), (32000, 40000), (64000, 80000)])
        self.assertEqual([(0, 16000), (32000, 40000), (64000, 80000)], result)

    # -----------------------------------------------------------------------

    def test_short_last_track(self):
        result = self.filter([(0, 8000), (24000, 32000), (56000, 64000), (64800, 80000)])
        self.assertEqual([(0, 8000), (24000, 32000), (56000, 80000)], result)

    # -----------------------------------------------------------------------

    def test_last_track_with_the_minimum_duration(self):
        # The silence before this track has to be kept, whether the track is kept or not
        result = self.filter([(0, 8000), (24000, 32000), (48000, 56000), (60800, 80000)])
        self.assertIn(result, ([(0, 8000), (24000, 32000), (48000, 56000), (60800, 80000)],
                               [(0, 8000), (24000, 32000), (48000, 80000)]))

    # -----------------------------------------------------------------------

    def test_only_short_tracks(self):
        result = self.filter([(0, 8000), (8800, 16000), (16800, 80000)])
        self.assertEqual([(0, 80000)], result)

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
