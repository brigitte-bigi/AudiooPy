# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioframes.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test of the audio frames.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024-2026 Brigitte Bigi, CNRS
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
import struct
import unittest
import os.path
import wave
import math

from audioopy.audioopyexc import NumberFramesError
from audioopy.audioopyexc import SampleWidthError
from audioopy.audioopyexc import ChannelIndexError
from audioopy.audioopyexc import FrameRateError
from audioopy.audioframes import AudioFrames
from audioopy.aio import open as audio_open

PROGRAM = os.path.dirname(os.path.abspath(__file__))
sample_1 = os.path.join(PROGRAM, "samples", "oriana1.wav")
sample_2 = os.path.join(PROGRAM, "samples", "oriana3.wave")
sample_3 = os.path.join(PROGRAM, "samples", "F_F_B003_P8.wav")
sample_4 = os.path.join(PROGRAM, "samples", "ENG_M15_ENG_T02.wav")
SAMPLES = [
    (sample_1, 1, 16000),  # Mono - 16kHz
    (sample_2, 2, 16000),  # Stereo - 16kHz
    (sample_3, 1, 44100),  # Mono - 44.1kHz
    (sample_4, 1, 48000)   # Mono - 48kHz
]

# ---------------------------------------------------------------------------


class TestAudioFrames(unittest.TestCase):

    def setUp(self):
        self._sample_1 = audio_open(sample_1)
        self._sample_2 = audio_open(sample_2)
        self._sample_3 = audio_open(sample_3)
        self.frames_1 = self._sample_1.read_frames(self._sample_1.get_nframes())
        self.frames_2 = self._sample_2.read_frames(self._sample_2.get_nframes())
        self.frames_3 = self._sample_3.read_frames(self._sample_3.get_nframes())
        self._sample_1.rewind()
        self._sample_2.rewind()
        self._sample_3.rewind()

    # -----------------------------------------------------------------------

    def test_init(self):
        a = AudioFrames()
        self.assertEqual(a._frames, b"")
        self.assertEqual(a._sampwidth, 2)
        self.assertEqual(a._nchannels, 1)

        frames = b"\x01\x00"
        a = AudioFrames(frames, sampwidth=2, nchannels=1)
        self.assertEqual(a._frames, frames)
        self.assertEqual(a._sampwidth, 2)
        self.assertEqual(a._nchannels, 1)

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00'
        a = AudioFrames(frames, sampwidth=2, nchannels=2)
        self.assertEqual(a._frames, frames)
        self.assertEqual(a._sampwidth, 2)
        self.assertEqual(a._nchannels, 2)

        # invalid size
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00'
        with self.assertRaises(SampleWidthError):
            AudioFrames(frames, sampwidth=3, nchannels=1)

        # invalid nb of channels
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00'
        with self.assertRaises(ChannelIndexError):
            AudioFrames(frames, sampwidth=2, nchannels=-1)

        # inconsistencies
        frames = b'\x01\x00\x02\x00\x03\x00\x04'
        with self.assertRaises(NumberFramesError):
            AudioFrames(frames, sampwidth=2, nchannels=2)

        frames = b"\x01\x00"
        with self.assertRaises(NumberFramesError):
            AudioFrames(frames, sampwidth=2, nchannels=2)

    # -----------------------------------------------------------------------
    # Tests functions that return values
    # -----------------------------------------------------------------------

    def test_getsample(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        # 8bits mono
        audio = AudioFrames(frames, sampwidth=1, nchannels=1)
        for i in range(len(frames)):
            if i % 2 == 0:
                self.assertEqual((i//2) + 1, audio.get_sample(i))
            else:
                self.assertEqual(0, audio.get_sample(i))

        # 16bits mono: the most frequent format in corpus recordings
        audio = AudioFrames(frames, sampwidth=2, nchannels=1)
        for i in range(len(frames) // 2):
            self.assertEqual(i + 1, audio.get_sample(i))

        # 16bits stereo
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, sampwidth=2, nchannels=2)
        for i in range(len(frames) // 2):
            self.assertEqual(i + 1, audio.get_sample(i))

        # empty frames
        audio = AudioFrames(b'', 2, 2)
        with self.assertRaises(Exception):
            self.assertEqual(0., audio.get_sample(2))

    # -----------------------------------------------------------------------

    def test_minmax(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual((1, 5), audio.minmax())

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual((0, 5), audio.minmax())

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, 2, 2)
        self.assertEqual((1, 6), audio.minmax())

        audio = AudioFrames(b'', 2, 2)
        self.assertEqual((0, 0), audio.minmax())

        # Real audios files
        self.assertEqual((-8613, 9405), AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).minmax())
        self.assertEqual((-9340, 9401), AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).minmax())
        self.assertEqual((-32768, 26789), AudioFrames(self.frames_3, self._sample_3.get_sampwidth()).minmax())

    # -----------------------------------------------------------------------

    def test_avg(self):
        # Real audios files
        self.assertEqual(-0.55, AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).avg())
        self.assertEqual(-0.54, AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).avg())
        self.assertEqual(-0.03, AudioFrames(self.frames_3, self._sample_3.get_sampwidth()).avg())

        # With audioop (Python < 3.13) a 'long' was returned:
        #self.assertEqual(-1, sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).avg())
        #self.assertEqual(-1, sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).avg())
        #self.assertEqual(-1, sppasAudioFrames(self.frames_3, self._sample_3.get_sampwidth()).avg())

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(3.0, audio.avg())

        # different_sample_widths
        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(1.5, audio.avg())

        # different_number_of_channels
        with self.assertRaises(NumberFramesError):
            AudioFrames(frames, 2, 2)

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, 2, 2)
        self.assertEqual(3.5, audio.avg())

        # empty frames
        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(0., audio.avg())

    # -----------------------------------------------------------------------

    def test_rms(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(3.32, audio.rms())

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(2.35, audio.rms())

        # Two channels
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 2)
        self.assertEqual(audio.rms(), 2.74)

        # empty frames
        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(0, audio.rms())

        # Real audios files
        self.assertEqual(696.02, AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).rms())
        self.assertEqual(708.98, AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).rms())
        self.assertEqual(2863.16, AudioFrames(self.frames_3, self._sample_3.get_sampwidth()).rms())

    # -----------------------------------------------------------------------

    def test_cross(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(0, audio.cross())

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(0, audio.cross())

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, 2, 2)
        self.assertEqual(0, audio.cross())

        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(-1, audio.cross())

        # Real audios files
        self.assertEqual(49827, AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).cross())
        self.assertEqual(283794, AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).cross())

    def test_clipping_rate(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(0., audio.clipping_rate(0.1))

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(0., audio.clipping_rate(0.1))

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, 2, 2)
        self.assertEqual(0., audio.clipping_rate(0.1))

        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(0., audio.clipping_rate(0.1))

        # Real audios files
        self.assertEqual(0.008726, round(AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).clipping_rate(0.1), 6))
        self.assertEqual(0.009585, round(AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).clipping_rate(0.1), 6))

    # -----------------------------------------------------------------------
    # Tests functions that return frames
    # -----------------------------------------------------------------------

    def test_mul(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(b'\x02\x00\x04\x00\x06\x00\x08\x00\n\x00', audio.mul(2.0))

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(b'\x04\x00\x08\x00\x0c\x00\x10\x00\x14\x00', audio.mul(4.))

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, 2, 2)
        self.assertEqual(b'\x02\x00\x04\x00\x06\x00\x08\x00\n\x00\x0c\x00', audio.mul(2.))

        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.mul(2.2))

        # Real audios files
        mul_1 = AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).mul(2.0)
        self.assertTrue(mul_1.startswith(b'\x02\x00\xfe\xff\x02\x00\x02\x00\x00\x00\x00\x00\xfe\xff\x02\x00\xfe\xff\x02\x00'))
        mul_2 = AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).mul(2.0)
        self.assertTrue(mul_2.startswith(b'\x00\x00\x00\x00\x02\x00\x02\x00\x02\x00\xf6\xff\x00\x00\n\x00\x02\x00\xf0\xff'))

    # -----------------------------------------------------------------------

    def test_bias(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(b'\x03\x00\x04\x00\x05\x00\x06\x00\x07\x00', audio.bias(2))

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(b'\x05\x04\x06\x04\x07\x04\x08\x04\t\x04', audio.bias(4))

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00'
        audio = AudioFrames(frames, 2, 2)
        self.assertEqual(b'\x03\x00\x04\x00\x05\x00\x06\x00\x07\x00\x08\x00', audio.bias(2))

        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.bias(2))

        # Real audios files
        mul_1 = AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).bias(2)
        self.assertTrue(mul_1.startswith(b'\x03\x00\x01\x00\x03\x00\x03\x00\x02\x00\x02\x00\x01\x00\x03\x00\x01\x00\x03\x00'))
        mul_2 = AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).bias(2)
        self.assertTrue(mul_2.startswith(b'\x02\x00\x02\x00\x03\x00\x03\x00\x03\x00\xfd\xff\x02\x00\x07\x00\x03\x00\xfa\xff'))

    # -----------------------------------------------------------------------

    def test_sampwidth(self):
        # Tested frames:
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'
        # Expected results:
        one_to_two = b'\x00\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00\x05\x00\x00'
        one_to_four = (b'\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x00\x02\x00\x00\x00\x00'
                       b'\x00\x00\x00\x03\x00\x00\x00\x00\x00\x00\x00\x04\x00\x00\x00\x00'
                       b'\x00\x00\x00\x05\x00\x00\x00\x00')
        two_to_one = b'\x00\x00\x00\x00\x00'
        two_to_four = b'\x00\x00\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00\x05\x00'

        # One channel; size 1 -> 2 ; 1 -> 4
        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(frames, audio.change_sampwidth(1))
        #self.assertEqual(one_to_two, audio.change_sampwidth(2))
        #self.assertEqual(one_to_four, audio.change_sampwidth(4))

        # One channel; size 2 -> 1 ; 2 -> 4
        audio = AudioFrames(frames, 2, 1)
        #self.assertEqual(two_to_one, audio.change_sampwidth(1))
        #self.assertEqual(frames, audio.change_sampwidth(2))
        #self.assertEqual(two_to_four, audio.change_sampwidth(4))

        # One channel; size 4 -> 1 ; 4 -> 2
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00'
        audio = AudioFrames(frames, 4, 1)
        #self.assertEqual(b'\x00\x00', audio.change_sampwidth(1))
        #self.assertEqual(b'\x02\x00\x04\x00', audio.change_sampwidth(2))
        #self.assertEqual(frames, audio.change_sampwidth(4))

        # Two channels
        #audio = AudioFrames(frames, 2, 2)
        #self.assertEqual(b'\x00\x00\x00\x00', audio.change_sampwidth(1))

        # No signal.
        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.change_sampwidth(1))

        # Real audios files
        res_1 = AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).change_sampwidth(1)
        self.assertTrue(res_1.startswith(b'\x00\xff\x00\x00\x00\x00\xff\x00\xff\x00\xff\x00\x00\x00\xff\x00\xff\xff\x00\xff'))
        res_2 = AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).change_sampwidth(4)
        self.assertTrue(res_2.startswith(b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00'))

    # -----------------------------------------------------------------------

    def test_resample(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(frames, audio.resample(16000, 16000))
        self.assertEqual(b'\x01\x00\x03\x00\x05\x00', audio.resample(32000, 16000))
        self.assertEqual(b'\x02\x00\x04\x00', audio.resample(48000, 16000))

        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(b'\x01\x00\x03\x00', audio.resample(44100, 16000))

        audio = AudioFrames(frames, 1, 1)
        self.assertEqual(b'\x01\x00\x02\x03', audio.resample(44100, 16000))

        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 2)
        self.assertEqual(b'\x01\x00\x02\x00', audio.resample(44100, 16000))

        audio = AudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.resample(44100, 16000))

        # Real audios files. TODO.
        # res_1 = AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).resample(self._sample_1.get_framerate(), 44100)
        # self.assertTrue(res_1.startswith(b'\x01\x00\x00\x00\xff\xff\xff\xff\xff\xff\x00\x00\x01\x00\x01\x00\x01\x00\x00\x00'))
        # res_2 = AudioFrames(self.frames_2, self._sample_2.get_sampwidth()).resample(self._sample_2.get_framerate(), 44100)
        # self.assertTrue(res_2.startswith(b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x01\x00\x01\x00\x01\x00'))

    # -----------------------------------------------------------------------

    def test_re_sample_valid_rates(self):
        # up-sampling: in-rate can't be greater than out-rate
        self.assertFalse(AudioFrames._re_sample_valid_16kHz_rates(8000, 16000))
        # down-sampling: supported out-rate is only 16kHz
        self.assertFalse(AudioFrames._re_sample_valid_16kHz_rates(48000, 12000))
        # down-sampling: supported in-rate is only a multiple of 16kHz
        self.assertFalse(AudioFrames._re_sample_valid_16kHz_rates(44100, 16000))
        # ok rates
        self.assertTrue(AudioFrames._re_sample_valid_16kHz_rates(32000, 16000))
        self.assertTrue(AudioFrames._re_sample_valid_16kHz_rates(16000, 16000))

    # -----------------------------------------------------------------------

    def test_down_sample(self):
        # Not implemented:
        #   48kHz -> 32kHz => 3 samples are down-sampled into 2
        #   44100Hz -> 16kHz => 441 samples are down-sampled into 160
        with self.assertRaises(NotImplementedError):
            AudioFrames._down_sample([100, 200, -100], 2)

        # 16kHz -> 16kHz => 1 sample is down-sampled into 1, i.e. it's a deep copy!
        self.assertEqual([100], AudioFrames._down_sample([100], 1))
        self.assertEqual([100, 200], AudioFrames._down_sample([100, 200], 2))
        #
        # 32kHz -> 16kHz => 2 samples are down-sampled into 1
        self.assertEqual([150], AudioFrames._down_sample([100, 200], 1))
        self.assertEqual([66, 66], AudioFrames._down_sample([100, 200, -100, -200, 150, 250], 2))
        self.assertEqual([150, -150, 200], AudioFrames._down_sample([100, 200, -100, -200, 150, 250], 3))

        # 48kHz -> 16kHz => 3 samples are down-sampled into 1
        self.assertEqual([300], AudioFrames._down_sample([100, 200, 600], 1))

        # 96kHz -> 16kHz => 6 samples are down-sampled into 1
        self.assertEqual([300], AudioFrames._down_sample([100, 200, 600, 100, 200, 600], 1))

    # -----------------------------------------------------------------------

    def test_re_sample(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'
        audio_frames = AudioFrames(frames, 2, 1)
        frames8 = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00\x07\x00\x08\x00'
        audio_frames8 = AudioFrames(frames8, 2, 1)

        # not enough input frames
        self.assertEqual(b'', AudioFrames(b'', 2, 1)._re_sample(16000, 16000))
        self.assertEqual(b'\x01\x00', AudioFrames(b'\x01\x00', 2, 1)._re_sample(16000, 16000))
        self.assertEqual(b'\x01\x00', AudioFrames(b'\x01\x00', 2, 1)._re_sample(32000, 16000))
        self.assertEqual(b'\x01\x00', AudioFrames(b'\x01\x00', 2, 1)._re_sample(48000, 16000))
        self.assertEqual(b'\x03\x00', AudioFrames(b'\x02\x00\x04\x00', 2, 1)._re_sample(48000, 16000))
        self.assertEqual(b'\x03\x00', AudioFrames(b'\x02\x00\x04\x00', 2, 1)._re_sample(96000, 16000))

        # 16kHz -> 16kHz => 1 sample is down-sampled into 1 = deep copy.
        self.assertEqual(frames, audio_frames._re_sample(16000, 16000))

        # 32kHz -> 16kHz => 2 samples are down-sampled into 1
        self.assertEqual(b'\x01\x00\x03\x00\x05\x00\x07\x00', audio_frames8._re_sample(32000, 16000))
        #  -> the last buffer is not full:
        self.assertEqual(b'\x01\x00\x03\x00\x05\x00', audio_frames._re_sample(32000, 16000))

        # 48kHz -> 16kHz => 3 samples are down-sampled into 1
        #  -> the last buffer is not full:
        self.assertEqual(b'\x02\x00\x05\x00\x07\x00', audio_frames8._re_sample(48000, 16000))
        self.assertEqual(b'\x02\x00\x04\x00', audio_frames._re_sample(48000, 16000))

        # From real frames
        # oriana1.wav = 16kHz
        audio = AudioFrames(self.frames_1, 2, 1)
        self.assertEqual(self.frames_1, audio._re_sample(16000, 16000))

        # 48kHz -> 16kHz
        audio_sample_4 = audio_open(sample_4)
        frames_4 = audio_sample_4.read_frames(audio_sample_4.get_nframes())
        down_frames = AudioFrames(frames_4, 2, 1)._re_sample(48000, 16000)

        # Integration test: a real audio file
        down_frames = AudioFrames(self.frames_3, self._sample_3.get_sampwidth(), 1)._re_sample(44100, 16000)
        # audio_out = AudioPCM()
        # audio_out.append_channel(Channel(framerate=16000, sampwidth=2, frames=down_frames))
        # audio_save("test.wav", audio_out)

    # -----------------------------------------------------------------------

    def test_ratecv(self):
        # No interpolation needed (input and output samples are the same)
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 1)
        self.assertEqual(
            audio._ratecv(48000, 48000, 4, 4),
            [b'\x01\x00', b'\x02\x00', b'\x03\x00', b'\x04\x00']
        )

        # Interpolation with up-sampling (e.g., 2 -> 4 samples): x2
        audio = AudioFrames(b'\x01\x00\x03\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00', b'\x02\x00', b'\x03\x00'],  #[b'\x01\x00', b'\x02\x00', b'\x03\x00', b'\x03\x00'],
            audio._ratecv(16000, 32000, 2, 4)
        )

        # Interpolation with up-sampling (e.g., 3 -> 9 samples): x3
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00', b'\x01\x00', b'\x01\x00', b'\x02\x00', b'\x02\x00', b'\x02\x00', b'\x03\x00'],
            audio._ratecv(32000, 96000, 2, 6)
        )

        # Interpolation with downsampling (e.g., 4 -> 2 samples)
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 1)
        self.assertEqual(
            audio._ratecv(32000, 16000, 4, 2),
            [b'\x01\x00', b'\x03\x00']  # reduced to 2 samples
        )

        # Input has only one sample: there's nothing to interpolate
        audio = AudioFrames(b'\x01\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00'],
            audio._ratecv(8000, 32000, 1, 4)
        )

        # Empty input, any output size should return empty
        audio = AudioFrames(b'', 2, 1)
        with self.assertRaises(ValueError):
            audio._ratecv(0, 0, 0, 4)

        # Edge case, fractional interpolation
        audio = AudioFrames(b'\x01\x00\x03\x00\x05\x00\x07\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00', b'\x02\x00', b'\x03\x00', b'\x05\x00', b'\x06\x00'],
            # fractional interpolation
            audio._ratecv(32000, 48000, 4, 6)
        )

    # -----------------------------------------------------------------------

    def test_ratecv_44100(self):
        """Tests for audio resampling from 44.1 kHz."""

        # No resampling (input and output rates are identical)
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00', b'\x02\x00', b'\x03\x00', b'\x04\x00'],
            audio._ratecv(44100, 44100, 4, 4)
        )

        # Downsampling from 44.1 kHz to 22.05 kHz
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00', b'\x03\x00'],
            audio._ratecv(44100, 22050, 4, 2)
        )

        # Upsampling from 44.1 kHz to 88.2 kHz
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 1)
        self.assertEqual(
            [
                b'\x01\x00', b'\x01\x00', b'\x02\x00', b'\x02\x00',
                b'\x03\x00', b'\x03\x00', b'\x04\x00'
            ],
            audio._ratecv(44100, 88200, 4, 8)
        )

        # Resampling to a non-divisible rate (44.1 kHz to 48 kHz)
        audio = AudioFrames(b'\x01\x00\x03\x00\x05\x00\x07\x00', 2, 1)
        self.assertEqual(
            # [b'\x01\x00', b'\x02\x00', b'\x03\x00', b'\x05\x00', b'\x06\x00'],
            [b'\x01\x00', b'\x02\x00', b'\x04\x00', b'\x06\x00'],
            audio._ratecv(44100, 48000, 4, 5)
        )

        # Downsampling from 44.1 kHz to 16 kHz
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00\x06\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00', b'\x03\x00'],
            audio._ratecv(44100, 16000, 6, 2)
        )

        # Edge case: single sample input
        audio = AudioFrames(b'\x01\x00', 2, 1)
        self.assertEqual(
            [b'\x01\x00'],
            audio._ratecv(44100, 22050, 1, 1)
        )

        # Edge case: empty input
        audio = AudioFrames(b'', 2, 1)
        with self.assertRaises(ValueError):
            audio._ratecv(44100, 22050, 0, 0)

    # -----------------------------------------------------------------------

    def test_ratecv_with_real_audio(self):
        """Integration test: interpolate a real audio file."""
        input_file = sample_1
        output_file = "test_audio_interpolated.wav"

        # Step 1: Load the original file
        with wave.open(input_file, 'rb') as infile:
            params = infile.getparams()  # Metadata (channels, sample width, etc.)
            frames = infile.readframes(params.nframes)  # Original audio data

        # Step 2: Create an AudioFrames instance
        audio = AudioFrames(frames, sampwidth=params.sampwidth, nchannels=params.nchannels)

        # Step 3: Interpolate (e.g., double the length)
        interpolated_frames = audio._ratecv(16000, 32000, params.nframes, params.nframes * 2)

        # Step 4: Save the interpolated audio
        with wave.open(output_file, 'wb') as outfile:
            outfile.setparams(
                (params.nchannels, params.sampwidth, params.framerate, params.nframes * 2, 'NONE', 'not compressed'))
            outfile.writeframes(b"".join(interpolated_frames))

        # Step 5: Reopen and validate
        with wave.open(output_file, 'rb') as outfile:
            output_params = outfile.getparams()
            output_frames = outfile.readframes(output_params.nframes)

        # Assertions
        self.assertEqual(output_params.nchannels, params.nchannels)
        self.assertEqual(output_params.sampwidth, params.sampwidth)
        self.assertEqual(output_params.framerate, params.framerate)
        # There's nothing to interpolate after the last frame
        self.assertEqual(output_params.nframes, params.nframes * 2 - 1)
        # self.assertEqual(len(output_frames), len(interpolated_frames))

        # Cleanup
        os.remove(output_file)

    # -----------------------------------------------------------------------

    def test_interpolate_with_real_audios(self):

        TARGET_RATES = [8000, 16000, 32000, 44100]

        for sample_path, nchannels, framerate in SAMPLES:

            # Read the sample file
            with wave.open(sample_path, "rb") as wf:
                self.assertEqual(wf.getnchannels(), nchannels)
                self.assertEqual(wf.getframerate(), framerate)
                original_frames = wf.readframes(wf.getnframes())

            # Create an AudioFrames instance
            audio = AudioFrames(original_frames, sampwidth=wf.getsampwidth(), nchannels=nchannels)

            for i, target_rate in enumerate(TARGET_RATES):
                with self.subTest(sample=os.path.basename(sample_path), target_rate=target_rate):
                    # Perform resampling
                    in_nsamples = len(audio)
                    out_nsamples = math.ceil(float(len(audio) * float(target_rate) / float(framerate)))

                    interpolated_frames = audio._ratecv(framerate, target_rate, in_nsamples, out_nsamples)

                    # Save to a temporary file
                    output_file = f"test_output_{i}_{target_rate}.wav"
                    audio._frames = b"".join(interpolated_frames)
                    audio.save(output_file, target_rate)

                    # Validate the saved file
                    with wave.open(output_file, "rb") as out_wf:
                        self.assertEqual(out_wf.getnchannels(), nchannels)
                        self.assertEqual(out_wf.getsampwidth(), wf.getsampwidth())
                        self.assertEqual(out_wf.getframerate(), target_rate)
                        # self.assertEqual(out_wf.getnframes(), len(interpolated_frames) // (nchannels * wf.getsampwidth()))

                    # Clean up
                    os.remove(output_file)

    # -----------------------------------------------------------------------

    def test_resample_vs_interpolation(self):
        # Input: 48kHz signal (4 samples), expected 16kHz signal (2 samples)
        audio = AudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 1)

        # Using interpolation
        interpolated_output = audio._ratecv(48000, 16000, 4, 2)

        # Using down-sampling
        downsampled_output = audio._re_sample_for_down16kHz(48000, 16000, 4, 2)

        # Assert the results are the same -- but they are different
        # self.assertEqual(interpolated_output, downsampled_output)

    # -----------------------------------------------------------------------
    # Tests for methods completing the audioop API
    # -----------------------------------------------------------------------

    def _s16(self, *values):
        """Pack signed 16-bit values into bytes (little-endian)."""
        return struct.pack("<%dh" % len(values), *values)

    # -----------------------------------------------------------------------

    def test_byteswap(self):
        # sw=1: a byteswap of 1-byte samples is a no-op
        audio = AudioFrames(b'\x01\x02\x03', 1, 1)
        self.assertEqual(b'\x01\x02\x03', audio.byteswap())

        # sw=2: each 2-byte chunk is reversed
        audio = AudioFrames(b'\x01\x00\x02\x00', 2, 1)
        self.assertEqual(b'\x00\x01\x00\x02', audio.byteswap())

        # sw=4: each 4-byte chunk is reversed
        audio = AudioFrames(b'\x01\x02\x03\x04', 4, 1)
        self.assertEqual(b'\x04\x03\x02\x01', audio.byteswap())

        # Applying twice gives back the original
        orig = b'\x01\x00\x02\x00\x03\x00'
        audio = AudioFrames(orig, 2, 1)
        self.assertEqual(orig, AudioFrames(audio.byteswap(), 2, 1).byteswap())

        # Empty
        self.assertEqual(b'', AudioFrames(b'', 2, 1).byteswap())

    # -----------------------------------------------------------------------

    def test_reverse(self):
        frames = self._s16(1, 2, 3, 4)
        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(self._s16(4, 3, 2, 1), audio.reverse())

        # Single sample: unchanged
        audio = AudioFrames(self._s16(42), 2, 1)
        self.assertEqual(self._s16(42), audio.reverse())

        # Applying twice gives back the original
        audio = AudioFrames(frames, 2, 1)
        self.assertEqual(frames, AudioFrames(audio.reverse(), 2, 1).reverse())

        # Empty
        self.assertEqual(b'', AudioFrames(b'', 2, 1).reverse())

        # Real audio file
        af = AudioFrames(self.frames_1, 2, 1)
        self.assertEqual(self.frames_1, AudioFrames(af.reverse(), 2, 1).reverse())

    # -----------------------------------------------------------------------

    def test_findfactor(self):
        # Identical fragment: factor must be 1.0
        frames = self._s16(1, 2, 3, 4)
        audio = AudioFrames(frames, 2, 1)
        self.assertAlmostEqual(1.0, audio.findfactor(audio), places=6)

        # Reference = 2 × self: factor must be 0.5
        ref = AudioFrames(self._s16(2, 4, 6, 8), 2, 1)
        self.assertAlmostEqual(0.5, audio.findfactor(ref), places=6)

        # Zero reference: must not raise, returns 0.0
        zero = AudioFrames(self._s16(0, 0, 0, 0), 2, 1)
        self.assertEqual(0.0, audio.findfactor(zero))

        # Only valid for sw=2
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x01\x00\x00\x00', 4, 1).findfactor(
                AudioFrames(b'\x01\x00\x00\x00', 4, 1))

    # -----------------------------------------------------------------------

    def test_add(self):
        a = AudioFrames(self._s16(1, 2, 3, 4), 2, 1)
        b = AudioFrames(self._s16(1, 1, 1, 1), 2, 1)
        self.assertEqual(self._s16(2, 3, 4, 5), a.add(b))

        # Clipping on overflow (16-bit max = 32767)
        a = AudioFrames(self._s16(32767), 2, 1)
        b = AudioFrames(self._s16(1), 2, 1)
        self.assertEqual(self._s16(32767), a.add(b))

        # Clipping on underflow (16-bit min = -32768)
        a = AudioFrames(self._s16(-32768), 2, 1)
        b = AudioFrames(self._s16(-1), 2, 1)
        self.assertEqual(self._s16(-32768), a.add(b))

        # Adding zero leaves the signal unchanged
        zero = AudioFrames(self._s16(0, 0, 0, 0), 2, 1)
        a = AudioFrames(self._s16(1, 2, 3, 4), 2, 1)
        self.assertEqual(self._s16(1, 2, 3, 4), a.add(zero))

        # Empty
        self.assertEqual(b'', AudioFrames(b'', 2, 1).add(AudioFrames(b'', 2, 1)))

    # -----------------------------------------------------------------------

    def test_avgpp(self):
        # Flat signal: no extrema → 0
        audio = AudioFrames(self._s16(100, 100, 100, 100), 2, 1)
        self.assertEqual(0, audio.avgpp())

        # Empty / single sample → 0
        self.assertEqual(0, AudioFrames(b'', 2, 1).avgpp())
        self.assertEqual(0, AudioFrames(self._s16(0), 2, 1).avgpp())

        # Signal with regular ±100 oscillations:
        # extrema at +100 and -100 → all peak-to-peak distances = 200 → avg = 200
        vals = [0, 100, 0, -100, 0, 100, 0, -100, 0]
        audio = AudioFrames(self._s16(*vals), 2, 1)
        self.assertEqual(200, audio.avgpp())

        # Real audio file must return a positive value
        self.assertGreater(
            AudioFrames(self.frames_1, self._sample_1.get_sampwidth()).avgpp(), 0)

    # -----------------------------------------------------------------------

    def test_maxpp(self):
        # Flat signal → 0
        audio = AudioFrames(self._s16(100, 100, 100, 100), 2, 1)
        self.assertEqual(0, audio.maxpp())

        # Empty / single sample → 0
        self.assertEqual(0, AudioFrames(b'', 2, 1).maxpp())
        self.assertEqual(0, AudioFrames(self._s16(0), 2, 1).maxpp())

        # Regular ±100 oscillations → max peak-to-peak = 200
        vals = [0, 100, 0, -100, 0, 100, 0, -100, 0]
        audio = AudioFrames(self._s16(*vals), 2, 1)
        self.assertEqual(200, audio.maxpp())

        # Mixed amplitudes: one large excursion should dominate
        vals = [0, 50, 0, -50, 0, 200, 0, -200, 0]
        audio = AudioFrames(self._s16(*vals), 2, 1)
        self.assertEqual(400, audio.maxpp())

        # maxpp is always >= avgpp
        af = AudioFrames(self.frames_1, self._sample_1.get_sampwidth())
        self.assertGreaterEqual(af.maxpp(), af.avgpp())

    # -----------------------------------------------------------------------

    def test_findfit(self):
        # Reference is a sub-slice of the fragment: must find offset=1, factor≈1.0
        frag = AudioFrames(self._s16(1, 2, 3, 4, 5), 2, 1)
        ref = AudioFrames(self._s16(2, 3), 2, 1)
        offset, factor = frag.findfit(ref)
        self.assertEqual(1, offset)
        self.assertAlmostEqual(1.0, factor, places=5)

        # Empty reference: must not raise
        empty_ref = AudioFrames(b'', 2, 1)
        offset, factor = frag.findfit(empty_ref)
        self.assertEqual(0, offset)
        self.assertAlmostEqual(0.0, factor, places=6)

        # Only valid for sw=2
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x01\x00\x00\x00', 4, 1).findfit(
                AudioFrames(b'\x01\x00\x00\x00', 4, 1))

    # -----------------------------------------------------------------------

    def test_findmax(self):
        # Highest energy is in the [4, 5] window (at offset 3)
        # energies: [1²+0²=1, 0²+0²=0, 0²+4²=16, 4²+5²=41, 5²+0²=25, 0²+1²=1]
        audio = AudioFrames(self._s16(1, 0, 0, 4, 5, 0, 1), 2, 1)
        self.assertEqual(3, audio.findmax(2))

        # Window covering the whole fragment
        audio = AudioFrames(self._s16(1, 2, 3, 4), 2, 1)
        self.assertEqual(0, audio.findmax(4))

        # Invalid length raises ValueError
        with self.assertRaises(ValueError):
            audio.findmax(0)
        with self.assertRaises(ValueError):
            audio.findmax(10)

        # Only valid for sw=2
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x01\x00\x00\x00', 4, 1).findmax(1)

    # -----------------------------------------------------------------------

    def test_tomono(self):
        # Stereo [L=100, R=200], equal factors → mono = 150
        stereo = AudioFrames(self._s16(100, 200), 2, 2)
        mono = AudioFrames(stereo.tomono(0.5, 0.5), 2, 1)
        self.assertEqual(150, mono.get_sample(0))

        # Silence: mono stays silent
        stereo = AudioFrames(self._s16(0, 0), 2, 2)
        mono = AudioFrames(stereo.tomono(1.0, 1.0), 2, 1)
        self.assertEqual(0, mono.get_sample(0))

        # Clipping: sum > 32767 must be clamped
        stereo = AudioFrames(self._s16(32000, 32000), 2, 2)
        mono = AudioFrames(stereo.tomono(1.0, 1.0), 2, 1)
        self.assertEqual(32767, mono.get_sample(0))

        # Must raise if not stereo
        with self.assertRaises(ChannelIndexError):
            AudioFrames(self._s16(1, 2), 2, 1).tomono(0.5, 0.5)

    # -----------------------------------------------------------------------

    def test_tostereo(self):
        # Mono 100 → stereo [L=100, R=50]
        mono = AudioFrames(self._s16(100), 2, 1)
        stereo = AudioFrames(mono.tostereo(1.0, 0.5), 2, 2)
        self.assertEqual(100, stereo.get_sample(0))  # left
        self.assertEqual(50, stereo.get_sample(1))   # right

        # Silence stays silent
        mono = AudioFrames(self._s16(0), 2, 1)
        stereo = AudioFrames(mono.tostereo(1.0, 1.0), 2, 2)
        self.assertEqual(0, stereo.get_sample(0))
        self.assertEqual(0, stereo.get_sample(1))

        # tomono(tostereo) round-trip with equal factors
        mono = AudioFrames(self._s16(1000, 2000, 3000), 2, 1)
        stereo = AudioFrames(mono.tostereo(1.0, 1.0), 2, 2)
        back = AudioFrames(stereo.tomono(0.5, 0.5), 2, 1)
        for i in range(3):
            self.assertEqual(mono.get_sample(i), back.get_sample(i))

        # Must raise if not mono
        with self.assertRaises(ChannelIndexError):
            AudioFrames(self._s16(1, 2), 2, 2).tostereo(1.0, 1.0)

    # -----------------------------------------------------------------------

    def test_lin2ulaw_ulaw2lin(self):
        # 0 encodes to 0xFF and decodes back to exactly 0
        audio = AudioFrames(self._s16(0), 2, 1)
        enc = audio.lin2ulaw()
        self.assertEqual(b'\xff', enc)
        self.assertEqual(0, AudioFrames(enc, 1, 1).ulaw2lin(2)[0:2] and
                         struct.unpack('<h', AudioFrames(enc, 1, 1).ulaw2lin(2))[0])

        # Round-trip: decoded value must be close to original (µ-law is lossy)
        for pcm in (0, 256, 1000, 4096, 8192, -1000, -8192):
            orig = AudioFrames(struct.pack('<h', pcm), 2, 1)
            enc = orig.lin2ulaw()
            dec = struct.unpack('<h', AudioFrames(enc, 1, 1).ulaw2lin(2))[0]
            self.assertLess(abs(pcm - dec), 0.05 * max(abs(pcm), 1) + 256,
                            msg="µ-law round-trip error too large for pcm=%d" % pcm)

        # lin2ulaw only valid for sw=2
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x01\x00\x00\x00', 4, 1).lin2ulaw()

        # ulaw2lin invalid out_sampwidth raises
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\xff', 1, 1).ulaw2lin(3)

    # -----------------------------------------------------------------------

    def test_lin2alaw_alaw2lin(self):
        # Round-trip: decoded value must be close to original (a-law is lossy)
        for pcm in (0, 256, 1000, 4096, 8192, -1000, -8192):
            orig = AudioFrames(struct.pack('<h', pcm), 2, 1)
            enc = orig.lin2alaw()
            self.assertEqual(1, len(enc))
            dec = struct.unpack('<h', AudioFrames(enc, 1, 1).alaw2lin(2))[0]
            # a-law has a larger quantisation step in high segments — allow 512 slack
            self.assertLess(abs(pcm - dec), max(512, abs(pcm) * 0.1) + 512,
                            msg="a-law round-trip error too large for pcm=%d" % pcm)

        # lin2alaw only valid for sw=2
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x01\x00\x00\x00', 4, 1).lin2alaw()

        # alaw2lin invalid out_sampwidth raises
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x00', 1, 1).alaw2lin(3)

    # -----------------------------------------------------------------------

    def test_lin2adpcm_adpcm2lin(self):
        # Even number of samples
        pcm_vals = [0, 500, 1000, 1500, 2000, 1500, 1000, 500]
        pcm = AudioFrames(self._s16(*pcm_vals), 2, 1)
        adpcm_bytes, _ = pcm.lin2adpcm()
        # 8 samples → 4 bytes (2 nibbles per byte)
        self.assertEqual(4, len(adpcm_bytes))
        back, _ = AudioFrames(adpcm_bytes, 1, 1).adpcm2lin(2, state=(0, 0))
        # adpcm2lin produces 2 samples per byte → 8 samples = 16 bytes
        self.assertEqual(16, len(back))

        # Odd number of samples: 3 samples → 2 bytes
        pcm3 = AudioFrames(self._s16(100, 200, 300), 2, 1)
        adpcm3, _ = pcm3.lin2adpcm()
        self.assertEqual(2, len(adpcm3))

        # Constant signal converges: after a few samples the error must drop
        pcm_const = AudioFrames(self._s16(*([1000] * 16)), 2, 1)
        adpcm_c, _ = pcm_const.lin2adpcm()
        back_c, _ = AudioFrames(adpcm_c, 1, 1).adpcm2lin(2, state=(0, 0))
        decoded = [struct.unpack('<h', back_c[i*2:i*2+2])[0] for i in range(16)]
        # Last few decoded samples must be very close to 1000
        for val in decoded[-4:]:
            self.assertLess(abs(val - 1000), 200,
                            msg="ADPCM did not converge for constant signal")

        # State chaining: encoding a long signal in two chunks must give the
        # same result as encoding it in one pass
        all_vals = list(range(0, 800, 50))  # 16 samples
        pcm_full = AudioFrames(self._s16(*all_vals), 2, 1)
        enc_full, _ = pcm_full.lin2adpcm()

        half = len(all_vals) // 2
        pcm_a = AudioFrames(self._s16(*all_vals[:half]), 2, 1)
        pcm_b = AudioFrames(self._s16(*all_vals[half:]), 2, 1)
        enc_a, st_a = pcm_a.lin2adpcm()
        enc_b, _ = pcm_b.lin2adpcm(state=st_a)
        self.assertEqual(enc_full, enc_a + enc_b)

        # Only valid for sw=2
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x01\x00\x00\x00', 4, 1).lin2adpcm()
        with self.assertRaises(SampleWidthError):
            AudioFrames(b'\x00', 1, 1).adpcm2lin(out_sampwidth=4)


# ---------------------------------------------------------------------------


class TestAudioFramesMissingCoverage(unittest.TestCase):
    """Tests targeting lines not yet covered in audioframes.py."""

    # --- helpers ---

    @staticmethod
    def _s16(*values):
        return struct.pack('<%dh' % len(values), *values)

    @staticmethod
    def _s32(*values):
        return struct.pack('<%di' % len(values), *values)

    @staticmethod
    def _s8(*values):
        return struct.pack('<%db' % len(values), *values)

    # -----------------------------------------------------------------------
    # get_minval / get_maxval — unsigned and 32-bit paths
    # -----------------------------------------------------------------------

    def test_get_minval_unsigned_returns_zero(self):
        self.assertEqual(0, AudioFrames.get_minval(1, signed=False))
        self.assertEqual(0, AudioFrames.get_minval(2, signed=False))
        self.assertEqual(0, AudioFrames.get_minval(4, signed=False))

    def test_get_minval_signed_32bit(self):
        self.assertEqual(-0x80000000, AudioFrames.get_minval(4, signed=True))

    def test_get_minval_invalid_size_raises(self):
        from audioopy.audioopyexc import SampleWidthError
        with self.assertRaises(SampleWidthError):
            AudioFrames.get_minval(3)

    def test_get_maxval_unsigned_paths(self):
        self.assertEqual(0xff,       AudioFrames.get_maxval(1, signed=False))
        self.assertEqual(0xffff,     AudioFrames.get_maxval(2, signed=False))
        self.assertEqual(0x7fffffff, AudioFrames.get_maxval(4, signed=True))
        self.assertEqual(0xffffffff, AudioFrames.get_maxval(4, signed=False))

    def test_get_maxval_invalid_size_raises(self):
        from audioopy.audioopyexc import SampleWidthError
        with self.assertRaises(SampleWidthError):
            AudioFrames.get_maxval(3)

    # -----------------------------------------------------------------------
    # Getters: get_nchannels, get_sampwidth, get_frames
    # -----------------------------------------------------------------------

    def test_get_nchannels(self):
        self.assertEqual(1, AudioFrames(self._s16(1, 2), 2, 1).get_nchannels())
        self.assertEqual(2, AudioFrames(self._s16(1, 2), 2, 2).get_nchannels())

    def test_get_sampwidth(self):
        self.assertEqual(1, AudioFrames(self._s8(1, 2), 1).get_sampwidth())
        self.assertEqual(2, AudioFrames(self._s16(1, 2), 2).get_sampwidth())
        self.assertEqual(4, AudioFrames(self._s32(1, 2), 4).get_sampwidth())

    def test_get_frames(self):
        raw = self._s16(10, 20, 30)
        self.assertEqual(raw, AudioFrames(raw, 2).get_frames())

    # -----------------------------------------------------------------------
    # save()
    # -----------------------------------------------------------------------

    def test_save(self):
        import tempfile
        raw = self._s16(0, 100, 200, 100, 0)
        af = AudioFrames(raw, 2, 1)
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            af.save(path, framerate=16000)
            self.assertTrue(os.path.getsize(path) > 0)
            with wave.open(path) as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getframerate(), 16000)
                self.assertEqual(wf.getnframes(), 5)
        finally:
            os.unlink(path)

    # -----------------------------------------------------------------------
    # min() / max() / absmax()
    # -----------------------------------------------------------------------

    def test_min_method(self):
        af = AudioFrames(self._s16(-5, 3, -10, 7), 2)
        self.assertEqual(-10, af.min())

    def test_max_method(self):
        af = AudioFrames(self._s16(-5, 3, -10, 7), 2)
        self.assertEqual(7, af.max())

    def test_absmax_with_negative_dominant(self):
        # |−100| > |50| → absmax should return 100
        af = AudioFrames(self._s16(50, -100, 30), 2)
        self.assertEqual(100, af.absmax())

    # -----------------------------------------------------------------------
    # change_sampwidth — invalid size
    # -----------------------------------------------------------------------

    def test_change_sampwidth_invalid_raises(self):
        from audioopy.audioopyexc import SampleWidthError
        af = AudioFrames(self._s16(1, 2, 3), 2)
        with self.assertRaises(SampleWidthError):
            af.change_sampwidth(3)

    # -----------------------------------------------------------------------
    # resample — FrameRateError paths
    # -----------------------------------------------------------------------

    def test_resample_low_inrate_raises(self):
        from audioopy.audioopyexc import FrameRateError
        af = AudioFrames(self._s16(1, 2, 3, 4), 2)
        with self.assertRaises(FrameRateError):
            af.resample(7000, 16000)

    def test_resample_low_outrate_raises(self):
        from audioopy.audioopyexc import FrameRateError
        af = AudioFrames(self._s16(1, 2, 3, 4), 2)
        with self.assertRaises(FrameRateError):
            af.resample(16000, 7000)

    # -----------------------------------------------------------------------
    # resample on 32-bit frames (exercises __sample_to_frame sw=4)
    # -----------------------------------------------------------------------

    def test_resample_32bit(self):
        af = AudioFrames(self._s32(100, 200, 300, 400, 500, 600), 4)
        result = af.resample(32000, 16000)
        self.assertIsInstance(result, bytes)
        self.assertEqual(len(result), 3 * 4)  # 6 → 3 samples, 4 bytes each

    # -----------------------------------------------------------------------
    # _ratecv — error paths and non-None state
    # -----------------------------------------------------------------------

    def test_ratecv_invalid_weightA_raises(self):
        af = AudioFrames(self._s16(1, 2, 3, 4), 2)
        with self.assertRaises(ValueError):
            af._ratecv(16000, 8000, 4, 2, None, weightA=0)

    def test_ratecv_misaligned_fragment_raises(self):
        # 3 bytes is not a whole number of 2-byte samples
        af = AudioFrames.__new__(AudioFrames)
        af._frames = b'\x01\x02\x03'
        af._sampwidth = 2
        af._nchannels = 1
        with self.assertRaises(ValueError):
            af._ratecv(16000, 8000, 1, 1)

    def test_ratecv_with_state(self):
        af = AudioFrames(self._s16(100, 200, 300, 400), 2, 1)
        # State for 1 channel: tuple of ((prev, cur),)
        state = ((0, 50),)
        result = af._ratecv(16000, 8000, 4, 2, state=state)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 2)

    def test_ratecv_state_wrong_type_raises(self):
        af = AudioFrames(self._s16(1, 2, 3, 4), 2)
        with self.assertRaises(TypeError):
            af._ratecv(16000, 8000, 4, 2, state="bad")

    def test_ratecv_state_wrong_length_raises(self):
        af = AudioFrames(self._s16(1, 2, 3, 4), 2, 1)
        # state has 2 entries but nchannels=1
        with self.assertRaises(ValueError):
            af._ratecv(16000, 8000, 4, 2, state=((0, 0), (0, 0)))

    # -----------------------------------------------------------------------
    # findfit — empty reference early return
    # -----------------------------------------------------------------------

    def test_findfit_empty_reference_returns_zero(self):
        af = AudioFrames(self._s16(1, 2, 3, 4, 5), 2)
        offset, factor = af.findfit(AudioFrames(b'', 2))
        self.assertEqual(offset, 0)
        self.assertAlmostEqual(factor, 0.0)

    # -----------------------------------------------------------------------
    # __frame_to_sample sw=4 path (exercised via get_sample on 32-bit)
    # -----------------------------------------------------------------------

    def test_get_sample_32bit(self):
        af = AudioFrames(self._s32(10, 20, 30), 4)
        self.assertEqual(10, af.get_sample(0))
        self.assertEqual(20, af.get_sample(1))
        self.assertEqual(30, af.get_sample(2))

    # -----------------------------------------------------------------------
    # Codec edge cases
    # -----------------------------------------------------------------------

    def test_lin2ulaw_clipping(self):
        # Sample at max 16-bit value triggers the _ULAW_CLIP branch
        af = AudioFrames(self._s16(32767), 2)
        result = af.lin2ulaw()
        self.assertEqual(len(result), 1)

    def test_ulaw2lin_sw1(self):
        # lin → ulaw → lin with 8-bit output
        af = AudioFrames(self._s16(1000, -1000, 500), 2)
        encoded = af.lin2ulaw()
        decoded = AudioFrames(encoded, 1).ulaw2lin(out_sampwidth=1)
        self.assertEqual(len(decoded), len(encoded) * 1)

    def test_ulaw2lin_sw4(self):
        af = AudioFrames(self._s16(1000, -1000, 500), 2)
        encoded = af.lin2ulaw()
        decoded = AudioFrames(encoded, 1).ulaw2lin(out_sampwidth=4)
        self.assertEqual(len(decoded), len(encoded) * 4)

    def test_lin2alaw_small_negative_pcm_clipped_to_zero(self):
        # pcm values in range [-1, -7]: -pcm - 8 < 0 → pcm set to 0
        af = AudioFrames(self._s16(-1, -3, -7), 2)
        result = af.lin2alaw()
        self.assertEqual(len(result), 3)

    def test_alaw2lin_sw1(self):
        af = AudioFrames(self._s16(2000, -2000, 1000), 2)
        encoded = af.lin2alaw()
        decoded = AudioFrames(encoded, 1).alaw2lin(out_sampwidth=1)
        self.assertEqual(len(decoded), len(encoded) * 1)

    def test_alaw2lin_sw4(self):
        af = AudioFrames(self._s16(2000, -2000, 1000), 2)
        encoded = af.lin2alaw()
        decoded = AudioFrames(encoded, 1).alaw2lin(out_sampwidth=4)
        self.assertEqual(len(decoded), len(encoded) * 4)

    def test_resample_falls_back_to_ratecv_on_not_implemented(self):
        from unittest.mock import patch
        af = AudioFrames(self._s16(1, 2, 3, 4, 5, 6), 2)
        with patch.object(AudioFrames, '_re_sample_for_down16kHz', side_effect=NotImplementedError):
            result = af.resample(32000, 16000)
        self.assertIsInstance(result, bytes)
        self.assertGreater(len(result), 0)


# ---------------------------------------------------------------------------


class TestAudioFramesSpectral(unittest.TestCase):
    """Test the methods which are required by a spectral analysis.

    The reference values were estimated with numpy 2.3.5 and scipy 1.17.0:
    scipy.signal.resample_poly, scipy.signal.windows.hamming, numpy.correlate.

    """

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(PROGRAM, "samples", "signalreference.json"), "r", encoding="utf-8") as fp:
            cls.reference = json.load(fp)

    # -----------------------------------------------------------------------

    @staticmethod
    def create_samples(nb_samples=150):
        """Return the samples the reference values were estimated with."""
        return [int(8000. * math.sin(0.3 * i) + 3000. * math.cos(0.02 * i * i)) for i in range(nb_samples)]

    # -----------------------------------------------------------------------

    @staticmethod
    def create_frames(samples, sampwidth=2):
        """Return the frames of the given 16 bits samples."""
        frames = struct.pack("<%dh" % len(samples), *samples)

        return AudioFrames(AudioFrames(frames, 2).change_sampwidth(sampwidth), sampwidth)

    # -----------------------------------------------------------------------

    @staticmethod
    def get_samples(frames, sampwidth=2):
        """Return the 16 bits samples of the given frames, with their decimals."""
        if sampwidth == 2:
            return struct.unpack("<%dh" % (len(frames) // 2), frames)

        return [sample / 65536. for sample in struct.unpack("<%di" % (len(frames) // 4), frames)]

    # -----------------------------------------------------------------------

    @staticmethod
    def get_amplitude(frames, frequency, rate):
        """Return the amplitude of the given frequency in 16 bits frames."""
        samples = TestAudioFramesSpectral.get_samples(frames)
        cosine = 0.
        sine = 0.
        for i, sample in enumerate(samples):
            cosine += sample * math.cos(2. * math.pi * frequency * i / rate)
            sine += sample * math.sin(2. * math.pi * frequency * i / rate)

        return 2. * math.sqrt((cosine * cosine) + (sine * sine)) / len(samples)

    # -----------------------------------------------------------------------

    def assert_values(self, expected, frames, sampwidth):
        """Compare the samples to the expected values.

        The decimals of the values are removed in the frames: the samples can
        differ from 1 in 16 bits, but there's no visible difference in 32 bits.

        """
        self.assertIsInstance(frames, bytes)
        samples = self.get_samples(frames, sampwidth)
        self.assertEqual(len(expected), len(samples))
        delta = {2: 1., 4: 0.0001}[sampwidth]
        for expected_value, sample in zip(expected, samples):
            self.assertAlmostEqual(expected_value, sample, delta=delta)

    # -----------------------------------------------------------------------
    # resample_poly
    # -----------------------------------------------------------------------

    def test_resample_poly_reference(self):
        self.assertGreater(len(self.reference["resample"]), 0)
        for sampwidth in (2, 4):
            audio = self.create_frames(self.create_samples(), sampwidth)
            for rates in self.reference["resample"]:
                with self.subTest(rates=rates, sampwidth=sampwidth):
                    in_rate, out_rate = rates.split()
                    frames = audio.resample_poly(int(in_rate), int(out_rate))
                    self.assert_values(self.reference["resample"][rates], frames, sampwidth)

    # -----------------------------------------------------------------------

    def test_resample_poly_short_frames(self):
        # There are less samples than coefficients of the filter
        for rates in self.reference["resample_short"]:
            with self.subTest(rates=rates):
                in_rate, out_rate, nb_samples = rates.split()
                audio = self.create_frames(self.create_samples(int(nb_samples)), 4)
                frames = audio.resample_poly(int(in_rate), int(out_rate))
                self.assert_values(self.reference["resample_short"][rates], frames, 4)

    # -----------------------------------------------------------------------

    def test_resample_poly_same_rate(self):
        audio = self.create_frames([1, 2, 3])
        self.assertEqual(audio.get_frames(), audio.resample_poly(16000))
        self.assertEqual(b"", AudioFrames(b"").resample_poly(16000, 8000))

    # -----------------------------------------------------------------------

    def test_resample_poly_is_filtering(self):
        # A frequency under the half of the new rate is not changed. A higher
        # one is removed, and it's not added at another frequency.
        for in_rate, out_rate, frequency, new_frequency, expected in (
                (16000, 8000, 3000, 3000, 10000), (44100, 16000, 3000, 3000, 10000), (8000, 16000, 3000, 3000, 10000),
                (16000, 8000, 6000, 2000, 0), (16000, 12000, 7000, 5000, 0), (44100, 16000, 10000, 6000, 0)):
            samples = [int(10000. * math.sin(2. * math.pi * frequency * i / in_rate)) for i in range(in_rate // 5)]
            frames = self.create_frames(samples).resample_poly(in_rate, out_rate)
            self.assertAlmostEqual(expected, self.get_amplitude(frames, new_frequency, out_rate), delta=100)

    # -----------------------------------------------------------------------

    def test_resample_poly_overflow(self):
        # The filtered values are higher than the ones of a full-scale signal
        samples = [32767 if (i // 10) % 2 == 0 else -32768 for i in range(200)]
        frames = self.create_frames(samples).resample_poly(16000, 12000)
        self.assertEqual((-32768, 32767), AudioFrames(frames).minmax())

    # -----------------------------------------------------------------------

    def test_resample_poly_invalid(self):
        audio = self.create_frames([1, 2, 3])
        with self.assertRaises(FrameRateError):
            audio.resample_poly(0, 8000)
        with self.assertRaises(FrameRateError):
            audio.resample_poly(16000, 4000)
        with self.assertRaises(ChannelIndexError):
            AudioFrames(b"\x01\x00\x02\x00", 2, 2).resample_poly(16000, 8000)

    # -----------------------------------------------------------------------
    # pre_emphasis
    # -----------------------------------------------------------------------

    def test_pre_emphasis(self):
        self.assertEqual((4, 6, -1), self.get_samples(self.create_frames([4, 8, 3]).pre_emphasis(0.5)))
        self.assertEqual((4, 8, 3), self.get_samples(self.create_frames([4, 8, 3]).pre_emphasis(0)))
        self.assertEqual((4, 4, -5), self.get_samples(self.create_frames([4, 8, 3]).pre_emphasis(1)))
        self.assertEqual((4,), self.get_samples(self.create_frames([4]).pre_emphasis()))
        self.assertEqual(b"", AudioFrames(b"").pre_emphasis())
        for sampwidth in (2, 4):
            frames = self.create_frames(self.create_samples(), sampwidth).pre_emphasis(0.97)
            self.assert_values(self.reference["pre_emphasis"], frames, sampwidth)

    # -----------------------------------------------------------------------

    def test_pre_emphasis_overflow(self):
        frames = self.create_frames([-32768, 32767, -32768]).pre_emphasis(0.97)
        self.assertEqual((-32768, 32767, -32768), self.get_samples(frames))

    # -----------------------------------------------------------------------

    def test_pre_emphasis_invalid(self):
        audio = self.create_frames([1, 2, 3])
        with self.assertRaises(TypeError):
            audio.pre_emphasis("0.97")
        for coefficient in (-0.1, 1.1):
            with self.assertRaises(ValueError):
                audio.pre_emphasis(coefficient)
        with self.assertRaises(ChannelIndexError):
            AudioFrames(b"\x01\x00\x02\x00", 2, 2).pre_emphasis()

    # -----------------------------------------------------------------------
    # hamming
    # -----------------------------------------------------------------------

    def test_hamming(self):
        for sampwidth in (2, 4):
            frames = self.create_frames(self.create_samples(), sampwidth).hamming()
            self.assert_values(self.reference["hamming"], frames, sampwidth)

        # The window is symmetric, and its center is 1
        frames = self.create_frames([100] * 5, 4).hamming()
        self.assert_values([8., 54., 100., 54., 8.], frames, 4)
        self.assertEqual((100,), self.get_samples(self.create_frames([100]).hamming()))
        self.assertEqual((8, 8), self.get_samples(self.create_frames([100, 100]).hamming()))
        self.assertEqual(b"", AudioFrames(b"").hamming())
        with self.assertRaises(ChannelIndexError):
            AudioFrames(b"\x01\x00\x02\x00", 2, 2).hamming()

    # -----------------------------------------------------------------------
    # autocorrelation
    # -----------------------------------------------------------------------

    def test_autocorrelation(self):
        audio = self.create_frames([1, 2, 3])
        self.assertEqual([14], audio.autocorrelation(0))
        self.assertEqual([14, 8, 3], audio.autocorrelation(2))
        self.assertEqual([0, 0], self.create_frames([0, 0]).autocorrelation(1))
        self.assertEqual(
            self.reference["autocorrelation"], self.create_frames(self.create_samples()).autocorrelation(14))

    # -----------------------------------------------------------------------

    def test_autocorrelation_invalid(self):
        audio = self.create_frames([1, 2, 3])
        with self.assertRaises(TypeError):
            audio.autocorrelation(1.)
        for order in (-1, 3):
            with self.assertRaises(ValueError):
                audio.autocorrelation(order)
        with self.assertRaises(ValueError):
            AudioFrames(b"").autocorrelation(0)
        with self.assertRaises(ChannelIndexError):
            AudioFrames(b"\x01\x00\x02\x00", 2, 2).autocorrelation(0)

# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main()
