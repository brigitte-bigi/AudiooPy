# -*- coding:utf-8 -*-
"""
:filename: tests.test_ipus_searchfor_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the search for IPUs with the boundaries of created signals.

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
import random
import struct
import unittest

import audioopy.aio
from audioopy.channel import Channel
from audioopy.ipus import SearchForIPUs

# ---------------------------------------------------------------------------


class TestSearchForIPUsReference(unittest.TestCase):
    """Compare the tracks to the ones of created signals.

    The boundaries of the sounds are known. The expected tracks are deduced
    from them with the method described in the README of the package: remove
    the short silences, then remove the short sounds.

    """

    FORMATS = {1: "b", 2: "h", 4: "i"}
    MIN_SIL = 0.25
    MIN_IPU = 0.3

    # -----------------------------------------------------------------------

    def create_channel(self, durations, framerate=16000, sampwidth=2):
        """Create a channel with alternately a silence and a sound.

        :return: (Channel, list) The channel and the boundaries of the sounds

        """
        amplitude = int(0.3 * 2 ** (8 * sampwidth - 1))
        samples = list()
        sounds = list()
        for i, duration in enumerate(durations):
            nb_samples = 2 * int(duration * framerate / 2)
            if i % 2 == 0:
                samples.extend([0] * nb_samples)
            else:
                sounds.append((len(samples), len(samples) + nb_samples))
                samples.extend([amplitude, -amplitude] * (nb_samples // 2))
        frames = struct.pack("<%d%s" % (len(samples), self.FORMATS[sampwidth]), *samples)
        return Channel(framerate, sampwidth, frames), sounds

    # -----------------------------------------------------------------------

    def expected_tracks(self, sounds, framerate):
        """Return the tracks of the sounds, if the first and last silences are long ones."""
        merged = [sounds[0]]
        for begin, end in sounds[1:]:
            if begin - merged[-1][1] > self.MIN_SIL * framerate:
                merged.append((begin, end))
            else:
                merged[-1] = (merged[-1][0], end)
        return [track for track in merged if track[1] - track[0] >= self.MIN_IPU * framerate]

    # -----------------------------------------------------------------------

    @staticmethod
    def create_searcher(channel, win_len=0.02):
        """Return a searcher which does not move the boundaries."""
        searcher = SearchForIPUs(channel, win_len)
        searcher.set_shift_start(0.)
        searcher.set_shift_end(0.)
        return searcher

    # -----------------------------------------------------------------------

    def check_tracks(self, expected, tracks, delta):
        """Compare the boundaries of the tracks."""
        self.assertEqual(len(expected), len(tracks))
        for expected_track, track in zip(expected, tracks):
            self.assertLessEqual(abs(expected_track[0] - track[0]), delta)
            self.assertLessEqual(abs(expected_track[1] - track[1]), delta)

    # -----------------------------------------------------------------------

    def test_random_signals(self):
        rnd = random.Random(20)
        for win_len in (0.01, 0.02, 0.04):
            for _ in range(10):
                # The durations are not close to the minimum ones
                durations = list()
                for _ in range(rnd.randint(2, 6)):
                    durations.append(rnd.choice((rnd.uniform(0.08, 0.15), rnd.uniform(0.4, 0.8))))
                    durations.append(rnd.choice((rnd.uniform(0.06, 0.08), rnd.uniform(0.45, 1.))))
                durations[0] = 0.5
                durations.append(0.5)
                channel, sounds = self.create_channel(durations)
                expected = self.expected_tracks(sounds, 16000)
                if min([abs(end - begin - 4800) for begin, end in expected] + [4800]) > 2000:
                    # The precision is the vagueness, i.e. a quarter of the window
                    tracks = self.create_searcher(channel, win_len).get_tracks()
                    self.check_tracks(expected, tracks, win_len * 16000 / 4)

    # -----------------------------------------------------------------------

    def test_all_sample_widths(self):
        for sampwidth in (1, 2, 4):
            channel, sounds = self.create_channel((0.5, 1., 0.5, 1., 0.5), sampwidth=sampwidth)
            self.assertEqual(sounds, self.create_searcher(channel).get_tracks())

    # -----------------------------------------------------------------------

    def test_all_framerates(self):
        # A window of 20 ms is 220.5 samples at 11025 Hz
        durations = [0.5] + [1., 0.5] * 15
        for framerate in (8000, 11025, 16000, 22050, 44100, 48000):
            channel, sounds = self.create_channel(durations, framerate)
            tracks = self.create_searcher(channel).get_tracks()
            self.check_tracks(sounds, tracks, 0.005 * framerate)

    # -----------------------------------------------------------------------

    def test_shift_of_all_tracks(self):
        # The last sound ends with the channel
        channel, sounds = self.create_channel((0.5, 1., 0.5, 1.))
        searcher = SearchForIPUs(channel)
        searcher.set_shift_start(0.1)
        searcher.set_shift_end(0.05)
        # The sounds start and stop suddenly: there is no slope to be followed
        self.assertEqual(sounds, searcher.get_tracks())
        # The tracks are systematically reduced with negative values
        searcher.set_shift_start(-0.1)
        searcher.set_shift_end(-0.05)
        self.assertEqual([(sounds[0][0] + 1600, sounds[0][1] - 800), (sounds[1][0] + 1600, sounds[1][1])],
                         searcher.get_tracks())

    # -----------------------------------------------------------------------

    def test_maximum_duration(self):
        channel, sounds = self.create_channel((0.5, 1., 0.2, 1., 0.12, 1., 0.5))
        for maximum, expected in (
                (0., [(sounds[0][0], sounds[2][1])]),
                (2.5, [sounds[0], (sounds[1][0], sounds[2][1])]),
                (1.5, sounds)):
            searcher = self.create_searcher(channel)
            searcher.set_max_ipu(maximum)
            self.check_tracks(expected, searcher.get_tracks(), 80)

    # -----------------------------------------------------------------------

    def test_silence_with_the_shifts(self):
        # The minimum duration is the one of the silence between the shifted boundaries.
        # The maximum shifts are not reducing a silence between two sounds without slope.
        channel, sounds = self.create_channel((0.5, 1., 0.3, 1., 0.5))
        for shift_start, shift_end in ((0.02, 0.02), (0.1, 0.), (0., 0.1), (0.1, 0.1)):
            searcher = SearchForIPUs(channel)
            searcher.set_shift_start(shift_start)
            searcher.set_shift_end(shift_end)
            self.check_tracks(sounds, searcher.get_tracks(), 80)
        # A silence of 200 ms is too short, except if the tracks are systematically reduced
        channel, sounds = self.create_channel((0.5, 1., 0.2, 1., 0.5))
        merged = [(sounds[0][0], sounds[1][1])]
        searcher = SearchForIPUs(channel)
        self.check_tracks(merged, searcher.get_tracks(), 80)
        searcher.set_shift_start(-0.05)
        searcher.set_shift_end(-0.05)
        reduced = [(start + 800, end - 800) for start, end in sounds]
        self.check_tracks(reduced, searcher.get_tracks(), 80)

    # -----------------------------------------------------------------------

    def test_silence_reduced_by_the_shifts(self):
        # In this recording, a silence of 300 ms is reduced to 275 ms with shifts of 20 ms, and to 245 ms
        # with shifts of 50 ms. It is removed only if the remaining duration is lower than the minimum.
        filename = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "F_F_B003_P8.wav")
        audio = audioopy.aio.open(filename)
        audio.extract_channel(0)
        audio.close()
        for min_sil, shift, expected in ((0.2, 0.02, 1), (0.2, 0.05, 1), (0.25, 0.02, 1), (0.25, 0.05, 0)):
            searcher = SearchForIPUs(audio[0])
            searcher.set_min_sil(min_sil)
            searcher.set_shift_start(shift)
            searcher.set_shift_end(shift)
            tracks = searcher.get_tracks(time_domain=True)
            silences = [(tracks[i - 1][1], tracks[i][0]) for i in range(1, len(tracks))]
            self.assertEqual(expected, len([1 for start, end in silences if start < 13.8 < end]))
            for start, end in silences:
                self.assertGreaterEqual(end - start, min_sil)

    # -----------------------------------------------------------------------

    def test_shift_out_of_range(self):
        # The limits are the minimum durations of an IPU and of a silence, and they are excluded
        searcher = SearchForIPUs(self.create_channel((0.5, 1., 0.5))[0])
        for shift in (-0.3, 0.25):
            searcher.set_shift_start(shift)
            searcher.set_shift_end(shift)
            self.assertEqual((0.02, 0.02), (searcher.get_shift_start(), searcher.get_shift_end()))

    # -----------------------------------------------------------------------

    def test_track_with_the_maximum_duration(self):
        # The duration of the track is exactly the maximum one: it is not segmented
        channel, sounds = self.create_channel((0.5, 1., 0.2, 1., 0.5))
        searcher = self.create_searcher(channel)
        searcher.set_max_ipu(2.2)
        self.assertEqual([(sounds[0][0], sounds[1][1])], searcher.get_tracks())

    # -----------------------------------------------------------------------

    def test_maximum_number_of_iterations(self):
        # The minimum duration is 250 ms, then it is reduced 19 times by 5 ms: the last one is 155 ms
        for duration, is_segmented in ((0.1575, True), (0.1525, False)):
            channel, sounds = self.create_channel((0.5, 1., duration, 1., 0.5))
            searcher = self.create_searcher(channel, 0.005)
            searcher.set_max_ipu(1.5)
            expected = sounds if is_segmented is True else [(sounds[0][0], sounds[1][1])]
            self.check_tracks(expected, searcher.get_tracks(), 80)

    # -----------------------------------------------------------------------

    def test_track_data_out_of_range(self):
        # The channel has 8000 frames. A position is accepted if it is 10 frames after the end, at most.
        searcher = SearchForIPUs(Channel(16000, 2, bytes(16000)))
        for position in (8000, 8001, 8010):
            self.assertEqual([b""], list(searcher.get_track_data([(position, 8020)])))
        with self.assertRaises(ValueError):
            list(searcher.get_track_data([(8011, 8020)]))
        for track in (("a", 1), (1, "a"), (1, 2, 3)):
            with self.assertRaises(TypeError):
                list(searcher.get_track_data([track]))

    # -----------------------------------------------------------------------

    def test_time_domain_and_data(self):
        channel, sounds = self.create_channel((0.5, 1., 0.5, 1.2, 0.5))
        searcher = self.create_searcher(channel)
        self.assertEqual([(0.5, 1.5), (2., 3.2)], searcher.get_tracks(time_domain=True))
        channel.rewind()
        frames = channel.get_frames(channel.get_nframes())
        expected = [frames[2 * begin:2 * end] for begin, end in sounds]
        self.assertEqual(expected, list(searcher.get_track_data(searcher.get_tracks())))

    # -----------------------------------------------------------------------

    def test_boundaries_of_a_recording(self):
        # The boundaries were fixed manually with Praat. The speech must not be reduced: it is
        # better if a track starts too early, or stops too late. The intensity of the last IPU
        # is very low from this end until 15.159.
        ipus = ((1.687, 4.550), (6.696, 9.511), (11.437, 14.708))
        filename = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "oriana1.wav")
        audio = audioopy.aio.open(filename)
        audio.extract_channel(0)
        audio.close()
        tracks = SearchForIPUs(audio[0]).get_tracks(time_domain=True)
        self.assertEqual(len(ipus), len(tracks))
        for (ipu_start, ipu_end), (start, end) in zip(ipus, tracks):
            self.assertLessEqual(start, ipu_start)
            self.assertGreaterEqual(end, ipu_end)

    # -----------------------------------------------------------------------

    def test_no_sound(self):
        # There is no sounding segment in a channel with only silence, or without frames
        for nframes in (32000, 1600, 100, 0):
            self.assertEqual([], SearchForIPUs(Channel(16000, 2, bytes(2 * nframes))).get_tracks())

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
