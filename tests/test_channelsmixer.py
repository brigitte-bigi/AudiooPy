"""
:filename: tests.test_channelsmixer.py
:author: Brigitte Bigi
:contributor: Nicolas Chazeau
:contact: contact@sppas.org
:summary: Test of the channel mixer.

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

import struct
import unittest
import os.path

from audioopy.aio import open as audio_open
from audioopy.channel import Channel
from audioopy.channelformatter import ChannelFormatter
from audioopy.channelsmixer import ChannelMixer
from audioopy.audioopyexc import MixChannelError


def make_channel(nsamples=4, framerate=16000, sampwidth=2, value=100):
    fmt = {1: 'b', 2: 'h', 4: 'i'}[sampwidth]
    frames = struct.pack('<%d%s' % (nsamples, fmt), *([value] * nsamples))
    return Channel(framerate, sampwidth, frames)

# ---------------------------------------------------------------------------

sample_1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "oriana1.wav")  # mono; 16000Hz; 16bits
sample_2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "F_F_B003_P8.wav")  # mono; 44100Hz; 32bits

# ---------------------------------------------------------------------------


class TestChannelsMixer(unittest.TestCase):

    def setUp(self):
        self._sample_1 = audio_open(sample_1)
        self._sample_2 = audio_open(sample_2)

    def tearDown(self):
        self._sample_1.close()
        self._sample_2.close()

    def test_Mix(self):
        self._sample_1.extract_channel(0)
        self._sample_2.extract_channel(0)

        formatter1 = ChannelFormatter(self._sample_1.get_channel(0))
        formatter1.set_framerate(16000)
        formatter1.set_sampwidth(2)
        formatter1.convert()

        formatter2 = ChannelFormatter(self._sample_2.get_channel(0))
        formatter2.set_framerate(16000)
        formatter2.set_sampwidth(2)
        formatter2.convert()

        mixer = ChannelMixer()
        mixer.append_channel(formatter1.get_channel())
        mixer.append_channel(formatter2.get_channel())
        mixer.norm_length()

        self.assertEqual(mixer.get_channel(0).get_nframes(), mixer.get_channel(1).get_nframes())

        newchannel = mixer.mix()

        self.assertEqual(newchannel.get_nframes(), mixer.get_channel(0).get_nframes())
        self.assertEqual(newchannel.get_nframes(), mixer.get_channel(1).get_nframes())


# ---------------------------------------------------------------------------


class TestCheckChannels(unittest.TestCase):

    def test_empty_raises(self):
        mixer = ChannelMixer()
        with self.assertRaises(MixChannelError):
            mixer.check_channels()

    def test_different_sampwidth_raises(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(sampwidth=2))
        mixer.append_channel(make_channel(sampwidth=1))
        with self.assertRaises(MixChannelError):
            mixer.check_channels()

    def test_different_framerate_raises(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(framerate=16000))
        mixer.append_channel(make_channel(framerate=8000))
        with self.assertRaises(MixChannelError):
            mixer.check_channels()

    def test_different_nframes_raises(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(nsamples=4))
        mixer.append_channel(make_channel(nsamples=8))
        with self.assertRaises(MixChannelError):
            mixer.check_channels()

    def test_conforming_channels_passes(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel())
        mixer.append_channel(make_channel())
        mixer.check_channels()   # must not raise


# ---------------------------------------------------------------------------


class TestMixSampwidths(unittest.TestCase):

    def _make_mixer(self, sampwidth, value_a=100, value_b=200):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(nsamples=4, sampwidth=sampwidth, value=value_a))
        mixer.append_channel(make_channel(nsamples=4, sampwidth=sampwidth, value=value_b))
        return mixer

    def test_mix_sw2_output_type(self):
        result = self._make_mixer(2).mix()
        self.assertIsInstance(result, Channel)
        self.assertEqual(result.get_sampwidth(), 2)
        self.assertEqual(result.get_nframes(), 4)

    def test_mix_sw4(self):
        result = self._make_mixer(4).mix()
        self.assertIsInstance(result, Channel)
        self.assertEqual(result.get_sampwidth(), 4)
        self.assertEqual(result.get_nframes(), 4)

    def test_mix_sw1(self):
        result = self._make_mixer(1, value_a=10, value_b=20).mix()
        self.assertIsInstance(result, Channel)
        self.assertEqual(result.get_sampwidth(), 1)
        self.assertEqual(result.get_nframes(), 4)

    def test_mix_with_attenuator(self):
        mixer = self._make_mixer(2, value_a=1000, value_b=1000)
        result = mixer.mix(attenuator=0.5)
        self.assertIsInstance(result, Channel)
        # 0.5 × (1000 + 1000) = 1000, well within 16-bit range
        from audioopy.audioframes import AudioFrames
        af = AudioFrames(result.get_frames(result.get_nframes()), 2)
        self.assertEqual(af.max(), 1000)

    def test_mix_single_channel(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(nsamples=4, sampwidth=2, value=42))
        result = mixer.mix()
        self.assertEqual(result.get_nframes(), 4)


# ---------------------------------------------------------------------------


class TestGetMinmax(unittest.TestCase):

    def test_positive_values(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(nsamples=4, sampwidth=2, value=500))
        lo, hi = mixer.get_minmax()
        self.assertEqual(lo, 500)
        self.assertEqual(hi, 500)

    def test_negative_values(self):
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(nsamples=4, sampwidth=2, value=-300))
        lo, hi = mixer.get_minmax()
        self.assertEqual(lo, -300)
        self.assertEqual(hi, -300)

    def test_mixed_values(self):
        # channel A positive, channel B negative → mixed result spans both sides
        mixer = ChannelMixer()
        mixer.append_channel(make_channel(nsamples=4, sampwidth=2, value=400), factor=1)
        mixer.append_channel(make_channel(nsamples=4, sampwidth=2, value=-600), factor=1)
        lo, hi = mixer.get_minmax()
        self.assertIsInstance(lo, int)
        self.assertIsInstance(hi, int)

    def test_empty_raises(self):
        with self.assertRaises(MixChannelError):
            ChannelMixer().get_minmax()
