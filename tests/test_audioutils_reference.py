# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioutils_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Compare the audio utilities to known results.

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
import tempfile
import unittest
import wave

from audioopy.audioutils import extract_audio_channel
from audioopy.audioutils import extract_channel_fragment
from audioopy.audioutils import format_channel
from audioopy.audioutils import frames2times
from audioopy.audioutils import times2frames
from audioopy.audioutils import write_channel
from audioopy.channel import Channel

SAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")

# ---------------------------------------------------------------------------


class TestAudioUtilsReference(unittest.TestCase):
    """Compare the functions to known samples, durations and positions."""

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()

    # -----------------------------------------------------------------------

    def tearDown(self):
        self._directory.cleanup()

    # -----------------------------------------------------------------------

    @staticmethod
    def create_channel(nb_samples, framerate):
        """Return a channel of 16 bits samples, and its samples."""
        samples = [(i * 7919) % 20001 - 10000 for i in range(nb_samples)]
        return Channel(framerate, 2, struct.pack("<%dh" % nb_samples, *samples)), samples

    # -----------------------------------------------------------------------

    @staticmethod
    def get_samples(frames):
        """Return the samples of 16 bits frames."""
        return list(struct.unpack("<%dh" % (len(frames) // 2), frames))

    # -----------------------------------------------------------------------
    # Positions and times
    # -----------------------------------------------------------------------

    def test_frames2times(self):
        self.assertEqual([(0., 0.5), (1., 1.25)], frames2times([(0, 4000), (8000, 10000)], 8000))

    def test_times2frames(self):
        self.assertEqual([(0, 4000), (8000, 10000)], times2frames([(0., 0.5), (1., 1.25)], 8000))
        # The position is the one of the sample at this time: the previous integer
        self.assertEqual([(0, 1), (2, 3)], times2frames([(0.75, 1.75), (2.5, 3.999)], 1))

    def test_frames_times_round_trip(self):
        # The time of a frame is the one of this frame, not of the previous one
        for framerate in (8000, 16000, 22050, 32000, 44100, 48000):
            frames = [(i, i + 1) for i in range(framerate)]
            result = times2frames(frames2times(frames, framerate), framerate)
            nb_differences = len([i for i in range(framerate) if frames[i] != result[i]])
            self.assertEqual(0, nb_differences, "{} different positions at {} Hz".format(nb_differences, framerate))

    # -----------------------------------------------------------------------
    # Channels
    # -----------------------------------------------------------------------

    def test_extract_audio_channel(self):
        for filename in ("oriana1.wav", "oriana3.wave"):
            path = os.path.join(SAMPLES, filename)
            with wave.open(path, "rb") as fp:
                nb_channels = fp.getnchannels()
                framerate = fp.getframerate()
                samples = self.get_samples(fp.readframes(fp.getnframes()))
            for i in range(nb_channels):
                channel = extract_audio_channel(path, i)
                self.assertEqual(framerate, channel.get_framerate())
                self.assertTrue(samples[i::nb_channels] == self.get_samples(channel.get_frames()))

    # -----------------------------------------------------------------------

    def test_extract_channel_fragment(self):
        channel, samples = self.create_channel(16000, 16000)
        for from_time, to_time, begin, end in ((0., 1., 0, 16000), (0.25, 0.5, 4000, 8000), (0.5, 1., 8000, 16000)):
            fragment = extract_channel_fragment(channel, from_time, to_time)
            self.assertEqual(samples[begin:end], self.get_samples(fragment.get_frames()))

    def test_extract_channel_fragment_silence(self):
        channel, samples = self.create_channel(16000, 16000)
        fragment = extract_channel_fragment(channel, 0.25, 0.5, silence=0.125)
        result = self.get_samples(fragment.get_frames())
        self.assertEqual(8000, len(result))
        self.assertEqual(samples[4000:8000], result[2000:6000])

    def test_extract_channel_fragment_silence_sampwidth(self):
        for sampwidth in (1, 2, 4):
            channel = Channel(8000, sampwidth, b"\x01" * sampwidth * 8000)
            fragment = extract_channel_fragment(channel, 0.25, 0.5, silence=0.125)
            silence = b"\x00" * sampwidth * 1000
            self.assertEqual(silence + b"\x01" * sampwidth * 2000 + silence, fragment.get_frames())

    def test_extract_channel_fragment_duration(self):
        for framerate in (8000, 16000, 32000, 44100, 48000):
            with self.subTest(framerate=framerate):
                channel = self.create_channel(framerate, framerate)[0]
                fragment = extract_channel_fragment(channel, 0.25, 0.75)
                self.assertAlmostEqual(0.5, fragment.get_duration(), places=3)
                fragment = extract_channel_fragment(channel, 0.25, 0.75, silence=0.1)
                self.assertAlmostEqual(0.7, fragment.get_duration(), places=3)

    # -----------------------------------------------------------------------

    def test_format_channel_sampwidth(self):
        # The reference values were estimated with audioop.lin2lin
        with open(os.path.join(SAMPLES, "audioopreference.json"), "r", encoding="utf-8") as fp:
            reference = json.load(fp)
        formats = {1: "b", 2: "h", 4: "i"}
        for name, width, expected in reference["lin2lin"]["2"]:
            samples = reference["signals"]["2"][name]
            channel = Channel(16000, 2, struct.pack("<%dh" % len(samples), *samples))
            result = format_channel(channel, 16000, width)
            self.assertEqual(width, result.get_sampwidth())
            self.assertEqual(struct.pack("<%d%s" % (len(expected), formats[width]), *expected), result.get_frames())

    def test_format_channel_framerate(self):
        for in_rate, out_rate in ((32000, 16000), (48000, 16000), (44100, 16000), (16000, 8000), (16000, 44100)):
            with self.subTest(in_rate=in_rate, out_rate=out_rate):
                channel = self.create_channel(in_rate, in_rate)[0]
                result = format_channel(channel, out_rate, 2)
                self.assertEqual(out_rate, result.get_framerate())
                self.assertAlmostEqual(1., result.get_duration(), places=3)

    # -----------------------------------------------------------------------

    def test_write_channel(self):
        filename = os.path.join(self._directory.name, "channel.wav")
        channel, samples = self.create_channel(500, 22050)
        write_channel(filename, channel)
        with wave.open(filename, "rb") as fp:
            self.assertEqual((1, 2, 22050, 500), fp.getparams()[:4])
            self.assertEqual(samples, self.get_samples(fp.readframes(500)))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
