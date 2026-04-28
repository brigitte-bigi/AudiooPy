"""
:filename: tests.test_channelsilence.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test of the channel silence detection.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024-2025  Brigitte Bigi, CNRS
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

import unittest
from unittest.mock import MagicMock
import os
import struct

import audioopy.aio
from audioopy.channel import Channel
from audioopy.channelvolume import ChannelVolume
from audioopy.ipus.channelsilences import ChannelSilences
from audioopy.ipus.searchfor import SearchForIPUs


def make_synthetic_channel():
    """Build the shared synthetic channel used by most tests.

    8000 samples at 8kHz/sw=2:
    - [0..1999]    silence
    - [2000..2999] rising amplitude (speech onset)
    - [3000..4999] loud ±1000 (core speech)
    - [5000..5999] decaying amplitude (speech offset)
    - [6000..7999] silence
    """
    samples = [0] * 8000
    for i in range(2000, 3000):
        samples[i] = (i - 2000) if i % 2 else -(i - 2000)
    for i in range(3000, 5000):
        samples[i] = 1000 if i % 2 else -1000
    for j, i in enumerate(range(5000, 6000)):
        samples[i] = (1000 - j) if i % 2 else -(1000 - j)
    frames = b''.join(struct.pack('<h', s) for s in samples)
    return Channel(framerate=8000, sampwidth=2, frames=frames)


def make_mostly_loud_channel():
    """Channel where most windows are loud and a few are silent.

    Designed so that median(rms) > mean(rms), triggering the
    'unexpected outlier' branch in fix_threshold_vol().

    8000 samples at 8kHz, win_len=0.02 → 50 windows of 160 samples.
    First 5 windows (800 samples) are silent, rest are ±1000.
    mean ≈ 900, median = 1000 → median > mean.
    """
    samples = [0] * 800 + [1000 if i % 2 == 0 else -1000 for i in range(7200)]
    frames = b''.join(struct.pack('<h', s) for s in samples)
    return Channel(framerate=8000, sampwidth=2, frames=frames)

# ---------------------------------------------------------------------------

# English language -- recommended min sil duration = 0.250 seconds
sample_1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "oriana1.wav")
# French language -- recommended min sil duration = 0.200 seconds
sample_2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "F_F_B003_P8.wav")

# ---------------------------------------------------------------------------


class TestSilences(unittest.TestCase):
    """Test the search of silences."""

    def setUp(self):
        # Create the samples.
        # with framerate=8000, our 8000 samples are representing 1 second.
        # 1 sample represents 0.000125 second.
        samples = [0] * 8000

        for i in range(2000, 3000):
            if i % 2:
                samples[i] = i - 2000
            else:
                samples[i] = -i + 2000

        for i in range(3000, 5000):
            if i % 2:
                samples[i] = 1000
            else:
                samples[i] = -1000

        for j, i in enumerate(range(5000, 6000)):
            if i % 2:
                samples[i] = 1000 - j
            else:
                samples[i] = -1000 + j

        # Convert samples into frames: it divides the use of memory by 2 -- only!
        converted = b''.join(struct.pack('<h', elem) for elem in samples)

        self.channel = Channel(framerate=8000, sampwidth=2, frames=converted)

    # -----------------------------------------------------------------------

    def test_set_win_len(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)

        # Valid positive value
        silences.set_win_length(0.03)
        self.assertEqual(silences.get_win_length(), 0.03)

        # Too high pos value
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        silences.set_win_length(0.4)
        self.assertEqual(silences.get_win_length(), ChannelSilences.MAX_WIN_LEN)

        # Negative value
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        silences.set_win_length(-0.4)
        self.assertEqual(silences.get_win_length(), ChannelSilences.MIN_WIN_LEN)

        # Invalid value
        with self.assertRaises(ValueError):
            silences.set_win_length("a")

    # -----------------------------------------------------------------------

    def test_vagueness(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        self.assertEqual(0.005, silences.get_vagueness())

        # Valid value
        silences.set_vagueness(0.01)
        self.assertEqual(0.01, silences.get_vagueness())

        # Too high value
        silences.set_vagueness(0.05)
        self.assertEqual(0.02, silences.get_vagueness())

        # Negative value
        silences.set_vagueness(-0.005)
        self.assertEqual(0., silences.get_vagueness())

        # Invalid value
        with self.assertRaises(ValueError):
            silences.set_vagueness("a")

    # -----------------------------------------------------------------------

    def test_set_channel(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        self.assertEqual(self.channel, silences._channel)

        # Valid instance
        cha = Channel()
        silences.set_channel(cha)
        self.assertEqual(cha, silences._channel)

        # Invalid channel
        with self.assertRaises(TypeError):
            silences.set_channel("invalid")

    # -----------------------------------------------------------------------

    def test_set_silences(self):
        channel_silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)

        # Valid list of tuples
        silences = [(1000, 2000), (3000, 4000), (5000, 6000)]
        channel_silences.set_silences(silences)
        self.assertEqual(channel_silences._ChannelSilences__silences, silences)

        # Invalid type
        with self.assertRaises(TypeError):
            channel_silences.set_silences("not a list")

        # Invalid list with non-tuple elements
        with self.assertRaises(TypeError):
            silences = [(1000, 2000), "not a tuple", (5000, 6000)]
            channel_silences.set_silences(silences)

    # -----------------------------------------------------------------------

    def test_reset_silences(self):
        channel_silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        silences = [(1000, 2000), (3000, 4000), (5000, 6000)]
        channel_silences.set_silences(silences)

        channel_silences.reset_silences()
        self.assertEqual(channel_silences._ChannelSilences__silences, [])

    # -----------------------------------------------------------------------

    def test_get_volstats(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        # there are 160 samples in a window of 20ms.
        # so we'll estimate 8000/160 = 50 rms values
        rms = silences.get_volstats()
        self.assertEqual(50, len(rms))
        # The 2000 first and last samples are 0. so rms is also 0.
        for i in range(12):
            self.assertEqual(0, rms[i])
            self.assertEqual(0, rms[50-i-1])
        # Others are positive values
        for i in range(13, 50-12):
            self.assertGreater(rms[i], 0)

    # -----------------------------------------------------------------------

    def test_fix_threshold_vol(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        threshold = silences.fix_threshold_vol()
        self.assertEqual(376, threshold)

    # -----------------------------------------------------------------------

    def test_search_silences(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        threshold = silences.fix_threshold_vol()
        th = silences.search_silences(threshold)
        self.assertEqual(th, threshold)
        # we have to found 2 silences: at the beginning and at the end
        self.assertEqual(2, len(silences))
        self.assertEqual((0, 2240), silences[0])
        self.assertEqual((5600, 8000), silences[1])

    # -----------------------------------------------------------------------

    def test_extract_tracks(self):
        silences = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        silences.search_silences()
        self.assertEqual(2, len(silences))
        tracks = silences.extract_tracks(min_track_dur=0.2, shift_dur_start=0., shift_dur_end=0.)
        self.assertEqual(1, len(tracks))
        self.assertEqual((2240, 5600), tracks[0])

# ---------------------------------------------------------------------------


class TestIntegrationSilences(unittest.TestCase):
    """Test the search of silences on actual audio files."""

    def setUp(self):
        # Extract the only channel of the English sample
        audio = audioopy.aio.open(sample_1)
        audio.extract_channel(0)
        self.channel_1 = audio[0]
        # Extract the only channel of the French sample
        audio = audioopy.aio.open(sample_2)
        audio.extract_channel(0)
        self.channel_2 = audio[0]

    def test_full_tracks_detection_sample_1(self):
        # Create ChannelSilences() instance: estimate the rms values in windows of 20 ms length
        channel_silences = ChannelSilences(self.channel_1, win_len=0.02, vagueness=0.005)

        # Search for all the silences, comparing each rms to an automatically estimated threshold
        threshold = channel_silences.search_silences()
        expected_silences = [(0, 26880), (27840, 29440), (36480, 37440), (50240, 51200), (52800, 56640), (63680, 65600), (71040, 102080), (111680, 113280), (120640, 121600), (124480, 127040), (128320, 132160), (137280, 138560), (151680, 182720), (193280, 194560), (196480, 197440), (199360, 200320), (204800, 206400), (209280, 214080), (216640, 217600), (218240, 221120), (224640, 225600), (227520, 230080), (231360, 284672.0)]
        self.assertEqual(list(channel_silences), expected_silences)

        # Keep only silences during more than a given duration
        channel_silences.filter_silences(threshold // 2, 0.250)
        expected_silences = [(0, 27040), (72000, 102400), (152000, 183040), (231520, 284672.0)]
        self.assertEqual(list(channel_silences), expected_silences)

        # Get the (from_pos, to_pos) of the tracks during more than a given duration
        tracks = channel_silences.extract_tracks(0.300, 0.02, 0.02)
        expected_tracks = [(26720, 72320), (102080, 152320), (182720, 231840)]
        self.assertEqual(list(tracks), expected_tracks)

    def test_full_tracks_detection_sample_2(self):
        # Create ChannelSilences() instance: estimate the rms values in windows of 20 ms length
        channel_silences = ChannelSilences(self.channel_2, win_len=0.02, vagueness=0.005)

        # Search for all the silences, comparing each rms to an automatically estimated threshold
        threshold = channel_silences.search_silences()
        expected_silences = [
            (0, 64386), (66150, 110250), (150822, 153468), (156996, 161406), (169344, 173754),
            (177282, 180810), (187866, 192276), (195804, 198450), (201978, 214326), (216972, 224028),
            (232848, 239022), (244314, 252252), (267246, 270774), (274302, 280476), (288414, 292824),
            (297234, 303408), (309582, 313110), (340452, 344862), (358092, 365148), (369558, 404838),
            (415422, 418068), (424242, 427770), (431298, 433944), (437472, 441000), (444528, 447174),
            (451584, 454230), (463932, 466578), (478926, 482454), (485982, 491274), (496566, 500094),
            (523908, 553014), (578592, 583002), (591822, 595350), (600642, 613872), (620928, 625338),
            (633276, 635922), (657090, 732060), (735588, 739116), (747936, 754992), (756756, 759402),
            (769986, 779688), (791154, 793800), (807030, 811440), (818496, 823788), (832608, 837018),
            (838782, 844956), (852894, 857304), (859950, 864360), (866124, 870534), (874062, 941408.0)]
        self.assertEqual(list(channel_silences), expected_silences)

        # Keep only silences during more than a given duration
        channel_silences.filter_silences(threshold // 2, 0.200)
        expected_silences = [
            (0, 65263), (69007, 111127), (202855, 213003), (370435, 406155), (525445, 554111),
            (601299, 614529), (658187, 732497), (771083, 780565), (874719, 941408.0)]
        self.assertEqual(list(channel_silences), expected_silences)

        # Get the (from_pos, to_pos) of the tracks during more than a given duration
        tracks = channel_silences.extract_tracks(0.300, 0.02, 0.02)
        expected_tracks = [(110245, 203737), (212121, 371317), (405273, 526327), (553229, 602181),
                           (613647, 659069), (731615, 771965), (779683, 875601)]
        self.assertEqual(list(tracks), expected_tracks)

# ---------------------------------------------------------------------------


class TestSetSilencesEdgeCases(unittest.TestCase):
    """Additional edge cases for set_silences not covered by existing tests."""

    def setUp(self):
        self.cs = ChannelSilences(make_synthetic_channel(), win_len=0.020)

    def test_element_wrong_length_raises(self):
        with self.assertRaises(TypeError):
            self.cs.set_silences([(100, 200, 300)])   # 3 values instead of 2

    def test_element_non_integer_raises(self):
        with self.assertRaises(TypeError):
            self.cs.set_silences([("a", "b")])


# ---------------------------------------------------------------------------


class TestExtractTracksEdgeCases(unittest.TestCase):
    """Edge cases of extract_tracks not exercised by the main test."""

    def test_no_channel_returns_empty(self):
        cs = ChannelSilences(None)
        self.assertEqual(cs.extract_tracks(0.2, 0., 0.), [])

    def test_last_segment_after_silence_becomes_track(self):
        # Last silence ends before end-of-channel → a track must follow it.
        channel = make_synthetic_channel()   # 8000 frames @ 8kHz
        cs = ChannelSilences(channel)
        # Two silences; the second ends at 5000, well before 8000
        cs.set_silences([(0, 800), (2400, 5000)])
        tracks = cs.extract_tracks(min_track_dur=0.1, shift_dur_start=0., shift_dur_end=0.)
        # track from 800→2400 and track from 5000→8000
        last = tracks[-1]
        self.assertEqual(last[0], 5000)
        self.assertEqual(last[1], 8000)

    def test_no_silences_returns_single_full_track(self):
        channel = make_synthetic_channel()
        cs = ChannelSilences(channel)
        cs.set_silences([])
        tracks = cs.extract_tracks(min_track_dur=0.0, shift_dur_start=0., shift_dur_end=0.)
        self.assertEqual(len(tracks), 1)
        self.assertEqual(tracks[0], (0, channel.get_nframes()))


# ---------------------------------------------------------------------------


class TestSearchSilencesEdgeCases(unittest.TestCase):
    """Edge cases for search_silences."""

    def test_no_channel_returns_zero(self):
        cs = ChannelSilences(None)
        self.assertEqual(cs.search_silences(100), 0)

    def test_auto_threshold_used_when_zero(self):
        cs = ChannelSilences(make_synthetic_channel(), win_len=0.020)
        threshold = cs.search_silences(0)   # threshold=0 → auto
        self.assertGreater(threshold, 0)


# ---------------------------------------------------------------------------


class TestFilterSilencesEdgeCases(unittest.TestCase):
    """Branches in filter_silences not yet covered."""

    def test_auto_threshold_when_zero(self):
        cs = ChannelSilences(make_synthetic_channel(), win_len=0.020)
        cs.search_silences()
        n = cs.filter_silences(0, min_sil_dur=0.100)   # threshold=0 → auto
        self.assertIsInstance(n, int)

    def test_empty_silences_returns_zero(self):
        cs = ChannelSilences(make_synthetic_channel(), win_len=0.020)
        # no silences yet → filter returns 0 immediately
        self.assertEqual(cs.filter_silences(100), 0)


# ---------------------------------------------------------------------------


class TestAdjustBoundEarlyReturn(unittest.TestCase):
    """__adjust_bound early return when vagueness == win_len."""

    def test_vagueness_equal_win_len_skips_refinement(self):
        # When vagueness == win_len the private __adjust_bound returns pos
        # immediately. We exercise that path through filter_silences().
        channel = make_synthetic_channel()
        cs = ChannelSilences(channel, win_len=0.020, vagueness=0.020)
        cs.search_silences(200)
        # filter_silences calls __adjust_bound; the early-return path must not crash
        n = cs.filter_silences(200, min_sil_dur=0.050)
        self.assertIsInstance(n, int)


# ---------------------------------------------------------------------------


class TestFixThresholdVolOutliers(unittest.TestCase):
    """fix_threshold_vol path where vmedian > vmean (outlier branch)."""

    def test_outlier_path_returns_positive_int(self):
        # make_mostly_loud_channel() produces rms distribution where
        # median > mean, triggering normalize_volumes() + estimator 1.
        channel = make_mostly_loud_channel()
        cs = ChannelSilences(channel, win_len=0.020)
        threshold = cs.fix_threshold_vol()
        self.assertIsInstance(threshold, int)
        self.assertGreaterEqual(threshold, 0)

    def test_outlier_search_silences_runs(self):
        channel = make_mostly_loud_channel()
        cs = ChannelSilences(channel, win_len=0.020)
        threshold = cs.search_silences()
        self.assertIsInstance(threshold, int)


# ---------------------------------------------------------------------------


class TestRefine(unittest.TestCase):
    """refine() — improve a silence boundary."""

    def setUp(self):
        self.channel = make_synthetic_channel()
        self.cs = ChannelSilences(self.channel, win_len=0.020, vagueness=0.005)
        self.threshold = self.cs.fix_threshold_vol()

    def test_refine_direction_forward(self):
        # pos=2240 is roughly the end of the leading silence
        result = self.cs.refine(2240, self.threshold, win_length=0.005, direction=1)
        self.assertIsInstance(result, int)
        self.assertGreaterEqual(result, 0)

    def test_refine_direction_backward(self):
        result = self.cs.refine(5600, self.threshold, win_length=0.005, direction=-1)
        self.assertIsInstance(result, int)
        self.assertGreaterEqual(result, 0)

    def test_refine_no_match_returns_original_pos(self):
        # threshold higher than any rms → no window exceeds it → pos unchanged
        result = self.cs.refine(2240, threshold=99999, win_length=0.005, direction=1)
        self.assertEqual(result, 2240)


# ---------------------------------------------------------------------------


class TestFilterSilencesFromTracks(unittest.TestCase):
    """filter_silences_from_tracks() — completely uncovered before."""

    def setUp(self):
        self.channel = make_synthetic_channel()

    def test_less_than_3_silences_returns_immediately(self):
        cs = ChannelSilences(self.channel)
        cs.set_silences([(0, 500), (4000, 5000)])
        before = list(cs)
        cs.filter_silences_from_tracks(min_track_dur=0.3)
        self.assertEqual(list(cs), before)   # unchanged

    def test_main_path_filters_short_tracks(self):
        # Use a real audio sample with many silences (>= 3)
        audio = audioopy.aio.open(sample_1)
        audio.extract_channel(0)
        channel = audio[0]
        cs = ChannelSilences(channel, win_len=0.02, vagueness=0.005)
        cs.search_silences()
        n_before = len(cs)
        self.assertGreaterEqual(n_before, 3)
        cs.filter_silences_from_tracks(min_track_dur=0.300)
        # Result is a valid silence list (may be smaller or equal)
        self.assertIsInstance(list(cs), list)
        for sil in cs:
            self.assertEqual(len(sil), 2)


# ---------------------------------------------------------------------------


def make_channel_no_silence(duration=1.0, framerate=8000, sampwidth=2):
    """Channel with constant loud audio — no pauses whatsoever."""
    nsamples = int(duration * framerate)
    samples = [800 if i % 2 == 0 else -800 for i in range(nsamples)]
    frames = struct.pack('<%dh' % nsamples, *samples)
    return Channel(framerate, sampwidth, frames)


def make_channel_one_long_ipu(framerate=8000, sampwidth=2):
    """Channel: silence (0.25 s) | loud ±800 (0.75 s). Total 1.0 s at 8 000 Hz.

    The leading silence calibrates the auto-threshold correctly.
    The 0.75 s loud segment has NO internal pauses, so once max_ipu_dur is set
    below 0.75 s, re-segmentation can never succeed and must log a warning.
    """
    nsamples = 8000
    samples = [0] * nsamples
    for i in range(2000, 8000):        # 6 000 samples = 0.75 s
        samples[i] = 800 if i % 2 == 0 else -800
    frames = struct.pack('<8000h', *samples)
    return Channel(framerate, sampwidth, frames)


def make_channel_with_brief_pause(framerate=8000, sampwidth=2):
    """Channel: silence | loud | brief_quiet | loud | silence.

    Layout at 8 000 Hz:
      [0..799]       silence   (0.10 s)
      [800..3599]    loud ±800 (0.35 s)  — first speech segment
      [3600..5199]   quiet 0   (0.20 s)  — internal pause, shorter than
                                           the default min_sil_dur=0.250 s
      [5200..7999]   loud ±800 (0.35 s)  — second speech segment
    Total: 8 000 samples = 1.0 s

    Without a maximum IPU duration the two speech segments are merged into
    one IPU of ~0.70 s.  With max_ipu_dur set below that, re-segmentation
    must recover the 0.20 s pause and produce two shorter IPUs.
    """
    nsamples = 8000
    samples = [0] * nsamples
    for i in range(800, 3600):
        samples[i] = 800 if i % 2 == 0 else -800
    # [3600..5199] stays 0
    for i in range(5200, 8000):
        samples[i] = 800 if i % 2 == 0 else -800
    frames = struct.pack('<8000h', *samples)
    return Channel(framerate, sampwidth, frames)


# ---------------------------------------------------------------------------


class TestSearchForIPUsMaxIPU(unittest.TestCase):
    """Tests for SearchForIPUs.set_max_ipu / get_max_ipu_dur and the
    re-segmentation loop inside get_tracks()."""

    # --- getter / setter ---

    def test_default_max_ipu_dur_is_zero(self):
        sf = SearchForIPUs(make_channel_no_silence(0.5))
        self.assertEqual(sf.get_max_ipu_dur(), 0.)

    def test_set_max_ipu_valid(self):
        sf = SearchForIPUs(make_channel_no_silence(0.5))
        sf.set_max_ipu(10.0)
        self.assertEqual(sf.get_max_ipu_dur(), 10.0)

    def test_set_max_ipu_negative_gives_zero(self):
        sf = SearchForIPUs(make_channel_no_silence(0.5))
        sf.set_max_ipu(-5.0)
        self.assertEqual(sf.get_max_ipu_dur(), 0.)

    def test_set_max_ipu_below_min_ipu_clamps(self):
        sf = SearchForIPUs(make_channel_no_silence(0.5))
        sf.set_max_ipu(0.001)   # below MIN_IPU_DUR
        self.assertGreaterEqual(sf.get_max_ipu_dur(), sf.get_min_ipu_dur())

    # --- get_tracks() without maximum (should behave as before) ---

    def test_get_tracks_no_max_returns_tracks(self):
        sf = SearchForIPUs(make_channel_with_brief_pause())
        tracks = sf.get_tracks()
        self.assertIsInstance(tracks, list)
        self.assertGreater(len(tracks), 0)

    def test_get_tracks_max_larger_than_any_track(self):
        """max_ipu_dur bigger than everything → identical result to no max."""
        ch1 = make_channel_with_brief_pause()
        ch2 = make_channel_with_brief_pause()
        sf1 = SearchForIPUs(ch1)
        sf2 = SearchForIPUs(ch2)
        sf2.set_max_ipu(999.)
        self.assertEqual(sf1.get_tracks(), sf2.get_tracks())

    # --- re-segmentation triggered ---

    def test_get_tracks_max_splits_long_ipu(self):
        """A max_ipu_dur smaller than the merged IPU forces re-segmentation
        that recovers the internal 0.20 s pause and yields more tracks."""
        # Baseline: no maximum → merged IPU
        ch_base = make_channel_with_brief_pause()
        sf_base = SearchForIPUs(ch_base)
        tracks_no_max = sf_base.get_tracks()
        framerate = ch_base.get_framerate()
        longest_no_max = max((to - fr) / framerate for fr, to in tracks_no_max)

        # With maximum set to 60 % of the longest track
        ch = make_channel_with_brief_pause()
        sf = SearchForIPUs(ch)
        sf.set_max_ipu(longest_no_max * 0.6)
        tracks_with_max = sf.get_tracks()

        # Re-segmentation must produce more (shorter) IPUs
        self.assertGreater(len(tracks_with_max), len(tracks_no_max))
        # Every resulting track must fit within the imposed maximum
        for fr, to in tracks_with_max:
            self.assertLessEqual((to - fr) / framerate, longest_no_max * 0.6 + 0.05)

    def test_get_tracks_floor_reached_logs_warning(self):
        """The 0.75 s IPU has no internal pauses; lowering min_sil_dur never
        splits it and the loop must log a warning and stop cleanly."""
        ch = make_channel_one_long_ipu()
        sf = SearchForIPUs(ch)
        sf.set_min_ipu(0.1)
        sf.set_max_ipu(0.4)      # 0.75 s IPU can never be split

        with self.assertLogs(level='WARNING') as cm:
            tracks = sf.get_tracks()

        self.assertIsInstance(tracks, list)
        self.assertTrue(
            any('Cannot split' in msg or 'exceed' in msg for msg in cm.output)
        )

    def test_get_tracks_time_domain_with_max(self):
        """time_domain=True works correctly when max_ipu_dur is set."""
        ch = make_channel_with_brief_pause()
        sf = SearchForIPUs(ch)
        sf.set_max_ipu(0.5)
        tracks = sf.get_tracks(time_domain=True)
        self.assertIsInstance(tracks, list)
        for fr, to in tracks:
            self.assertIsInstance(fr, float)
            self.assertIsInstance(to, float)
            self.assertLessEqual(fr, to)
