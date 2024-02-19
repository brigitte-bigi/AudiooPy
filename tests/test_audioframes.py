# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioframes.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test of the audio frames.

.. _This file is part of SPPAS: https://sppas.org/
..
    ---------------------------------------------------------------------

     ######   ########   ########      ###      ######
    ##    ##  ##     ##  ##     ##    ## ##    ##    ##     the automatic
    ##        ##     ##  ##     ##   ##   ##   ##            annotation
     ######   ########   ########   ##     ##   ######        and
          ##  ##         ##         #########        ##        analysis
    ##    ##  ##         ##         ##     ##  ##    ##         of speech
     ######   ##         ##         ##     ##   ######

    Copyright (C) 2011-2024  Brigitte Bigi
    Laboratoire Parole et Langage, Aix-en-Provence, France

    Use of this software is governed by the GNU Public License, version 3.

    SPPAS is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    SPPAS is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with SPPAS. If not, see <https://www.gnu.org/licenses/>.

    This banner notice must not be removed.

    ---------------------------------------------------------------------

"""

import unittest
import os.path

from audioopy.audioframes import sppasAudioFrames
from audioopy.aio import open as audio_open

sample_1 = os.path.join("samples", "oriana1.wav")      # mono
sample_2 = os.path.join("samples", "oriana3.wave")     # stereo
sample_3 = os.path.join("samples", "F_F_B003_P8.wav")  # mono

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
    # Tests functions that return values
    # -----------------------------------------------------------------------

    def test_getsample(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        # 8bits mono
        audio = sppasAudioFrames(frames, sampwidth=1, nchannels=1)
        for i in range(len(frames)):
            if i % 2 == 0:
                self.assertEqual((i//2) + 1, audio.get_sample(i))
            else:
                self.assertEqual(0, audio.get_sample(i))

        # 16bits mono: the most frequent format in corpus recordings
        audio = sppasAudioFrames(frames, sampwidth=2, nchannels=1)
        for i in range(len(frames) // 2):
            self.assertEqual(i + 1, audio.get_sample(i))

        # 16bits stereo
        audio = sppasAudioFrames(frames, sampwidth=2, nchannels=2)
        for i in range(len(frames) // 2):
            self.assertEqual(i + 1, audio.get_sample(i))

        # empty frames
        audio = sppasAudioFrames(b'', 2, 2)
        with self.assertRaises(Exception):
            self.assertEqual(0., audio.get_sample(2))

    # -----------------------------------------------------------------------

    def test_minmax(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual((1, 5), audio.minmax())

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual((0, 5), audio.minmax())

        audio = sppasAudioFrames(frames, 2, 2)
        self.assertEqual((1, 5), audio.minmax())

        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual((0, 0), audio.minmax())

        # Real audios files
        self.assertEqual((-8613, 9405), sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).minmax())
        self.assertEqual((-9340, 9401), sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).minmax())
        self.assertEqual((-32768, 26789), sppasAudioFrames(self.frames_3, self._sample_3.get_sampwidth()).minmax())

    # -----------------------------------------------------------------------

    def test_avg(self):
        # Real audios files
        self.assertEqual(-0.55, sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).avg())
        self.assertEqual(-0.54, sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).avg())
        self.assertEqual(-0.03, sppasAudioFrames(self.frames_3, self._sample_3.get_sampwidth()).avg())

        # With audioop (a 'long' was returned):
        #self.assertEqual(-1, sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).avg())
        #self.assertEqual(-1, sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).avg())
        #self.assertEqual(-1, sppasAudioFrames(self.frames_3, self._sample_3.get_sampwidth()).avg())

        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(3.0, audio.avg())

        # different_sample_widths
        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(1.5, audio.avg())

        # different_number_of_channels
        audio = sppasAudioFrames(frames, 2, 2)
        self.assertEqual(3., audio.avg())

        # empty frames
        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(0., audio.avg())

    # -----------------------------------------------------------------------

    def test_rms(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(3.32, audio.rms())

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(2.35, audio.rms())

        # Two channels
        audio = sppasAudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 2)
        self.assertEqual(audio.rms(), 2.74)

        # empty frames
        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(0, audio.rms())

        # Real audios files
        self.assertEqual(696.02, sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).rms())
        self.assertEqual(708.98, sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).rms())
        self.assertEqual(2863.16, sppasAudioFrames(self.frames_3, self._sample_3.get_sampwidth()).rms())

    # -----------------------------------------------------------------------

    def test_cross(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(0, audio.cross())

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(0, audio.cross())

        audio = sppasAudioFrames(frames, 2, 2)
        self.assertEqual(0, audio.cross())

        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(-1, audio.cross())

        # Real audios files
        self.assertEqual(49827, sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).cross())
        self.assertEqual(283794, sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).cross())

    # -----------------------------------------------------------------------
    # Tests functions that return frames
    # -----------------------------------------------------------------------

    def test_mul(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(b'\x02\x00\x04\x00\x06\x00\x08\x00\n\x00', audio.mul(2.0))

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(b'\x04\x00\x08\x00\x0c\x00\x10\x00\x14\x00', audio.mul(4.))

        audio = sppasAudioFrames(frames, 2, 2)
        self.assertEqual(b'\x02\x00\x04\x00\x06\x00\x08\x00\n\x00', audio.mul(2.))

        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.mul(2.2))

        # Real audios files
        mul_1 = sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).mul(2.0)
        self.assertTrue(mul_1.startswith(b'\x02\x00\xfe\xff\x02\x00\x02\x00\x00\x00\x00\x00\xfe\xff\x02\x00\xfe\xff\x02\x00'))
        mul_2 = sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).mul(2.0)
        self.assertTrue(mul_2.startswith(b'\x00\x00\x00\x00\x02\x00\x02\x00\x02\x00\xf6\xff\x00\x00\n\x00\x02\x00\xf0\xff'))

    # -----------------------------------------------------------------------

    def test_bias(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(b'\x03\x00\x04\x00\x05\x00\x06\x00\x07\x00', audio.bias(2))

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(b'\x05\x04\x06\x04\x07\x04\x08\x04\t\x04', audio.bias(4))

        audio = sppasAudioFrames(frames, 2, 2)
        self.assertEqual(b'\x03\x00\x04\x00\x05\x00\x06\x00\x07\x00', audio.bias(2))

        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.bias(2))

        # Real audios files
        mul_1 = sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).bias(2)
        self.assertTrue(mul_1.startswith(b'\x03\x00\x01\x00\x03\x00\x03\x00\x02\x00\x02\x00\x01\x00\x03\x00\x01\x00\x03\x00'))
        mul_2 = sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).bias(2)
        self.assertTrue(mul_2.startswith(b'\x02\x00\x02\x00\x03\x00\x03\x00\x03\x00\xfd\xff\x02\x00\x07\x00\x03\x00\xfa\xff'))

    # -----------------------------------------------------------------------

    def test_resample(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(b'\x01\x00\x03\x00', audio.resample(44100, 16000))

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(b'\x01\x00\x02\x03', audio.resample(44100, 16000))

        audio = sppasAudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 2)
        self.assertEqual(b'\x01\x00\x02\x00', audio.resample(44100, 16000))

        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.resample(44100, 16000))

        # Real audios files
        res_1 = sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).resample(self._sample_1.get_framerate(), 44100)
        self.assertTrue(res_1.startswith(b'\x01\x00\x00\x00\xff\xff\xff\xff\xff\xff\x00\x00\x01\x00\x01\x00\x01\x00\x00\x00'))
        res_2 = sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).resample(self._sample_2.get_framerate(), 44100)
        self.assertTrue(res_2.startswith(b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x01\x00\x01\x00\x01\x00'))

    # -----------------------------------------------------------------------

    def test_sampwidth(self):
        frames = b'\x01\x00\x02\x00\x03\x00\x04\x00\x05\x00'

        audio = sppasAudioFrames(frames, 2, 1)
        self.assertEqual(b'\x00\x00\x00\x00\x00', audio.change_sampwidth(1))

        audio = sppasAudioFrames(frames, 1, 1)
        self.assertEqual(b'\x00\x01\x00\x00\x00\x02\x00\x00\x00\x03\x00\x00\x00\x04\x00\x00\x00\x05\x00\x00', audio.change_sampwidth(2))

        audio = sppasAudioFrames(b'\x01\x00\x02\x00\x03\x00\x04\x00', 2, 2)
        self.assertEqual(b'\x00\x00\x00\x00', audio.change_sampwidth(1))

        audio = sppasAudioFrames(b'', 2, 2)
        self.assertEqual(b'', audio.change_sampwidth(1))

        # Real audios files
        res_1 = sppasAudioFrames(self.frames_1, self._sample_1.get_sampwidth()).change_sampwidth(1)
        self.assertTrue(res_1.startswith(b'\x00\xff\x00\x00\x00\x00\xff\x00\xff\x00\xff\x00\x00\x00\xff\x00\xff\xff\x00\xff'))
        res_2 = sppasAudioFrames(self.frames_2, self._sample_2.get_sampwidth()).change_sampwidth(4)
        self.assertTrue(res_2.startswith(b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00'))
