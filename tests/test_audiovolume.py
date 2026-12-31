# -*- coding:utf-8 -*-
"""
:filename: tests.test_audiovolume.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Compare AudioVolume to the statistics standard library.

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
import statistics
import struct
import tempfile
import unittest
import wave

from audioopy.aio import open as audio_open
from audioopy.audiovolume import AudioVolume
from audioopy.channelvolume import ChannelVolume

# ---------------------------------------------------------------------------


class TestAudioVolume(unittest.TestCase):
    """Compare the volumes to the ones estimated with the statistics library."""

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self._audio = None

    # -----------------------------------------------------------------------

    def tearDown(self):
        self.close_audio()
        self._directory.cleanup()

    # -----------------------------------------------------------------------

    def close_audio(self):
        """Close the current audio file."""
        if self._audio is not None:
            self._audio.close()
            self._audio = None

    # -----------------------------------------------------------------------

    def open_audio(self, samples, framerate, nb_channels=1):
        """Write 16 bits samples in a wav file and open it."""
        self.close_audio()
        filename = os.path.join(self._directory.name, "audio.wav")
        with wave.open(filename, "wb") as fp:
            fp.setnchannels(nb_channels)
            fp.setsampwidth(2)
            fp.setframerate(framerate)
            fp.writeframes(struct.pack("<%dh" % len(samples), *samples))
        self._audio = audio_open(filename)
        return self._audio

    # -----------------------------------------------------------------------

    @staticmethod
    def create_samples(nb_samples):
        """Return samples with a volume which is changing, but never null."""
        return [((i * 7919) % 201 - 100) * (1 + (i // 500) % 9) + 1 for i in range(nb_samples)]

    # -----------------------------------------------------------------------

    @staticmethod
    def get_expected(samples, nb_values):
        """Return the root-mean-square of each window of nb_values samples."""
        expected = list()
        for i in range(0, len(samples), nb_values):
            expected.append(round(statistics.pstdev(samples[i:i + nb_values], mu=0), 2))
        return expected

    # -----------------------------------------------------------------------

    def test_volumes(self):
        # The last window is not full
        samples = self.create_samples(16100)
        volume = AudioVolume(self.open_audio(samples, 16000))
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    def test_volumes_full_last_window(self):
        samples = self.create_samples(16000)
        volume = AudioVolume(self.open_audio(samples, 16000))
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    def test_volumes_framerate_11025(self):
        samples = self.create_samples(11025 * 6)
        volume = AudioVolume(self.open_audio(samples, 11025))
        self.assertEqual(self.get_expected(samples, 110), volume.volumes())

    def test_volumes_framerate_22050(self):
        samples = self.create_samples(22050 * 6)
        volume = AudioVolume(self.open_audio(samples, 22050))
        self.assertEqual(self.get_expected(samples, 220), volume.volumes())

    def test_volumes_stereo(self):
        samples = self.create_samples(16100 * 2)
        volume = AudioVolume(self.open_audio(samples, 16000, 2))
        self.assertEqual(self.get_expected(samples, 320), volume.volumes())

    # -----------------------------------------------------------------------

    def test_same_volumes_as_the_channel(self):
        # The last window can be a silence, full or not
        for nb_zeros in (0, 80, 160, 240):
            audio = self.open_audio(self.create_samples(320) + [0] * nb_zeros, 16000)
            audio.extract_channel(0)
            self.assertEqual(AudioVolume(audio).volumes(), ChannelVolume(audio[0]).volumes())

    # -----------------------------------------------------------------------

    def test_win_len(self):
        samples = self.create_samples(16100)
        volume = AudioVolume(self.open_audio(samples, 16000), win_len=0.02)
        self.assertEqual(0.02, volume.get_winlen())
        self.assertEqual(self.get_expected(samples, 320), volume.volumes())

    def test_win_len_out_of_range(self):
        # The given length is ignored: the volumes are the ones of the assigned length
        samples = self.create_samples(16100)
        volume = AudioVolume(self.open_audio(samples, 16000), win_len=0.5)
        self.assertEqual(0.01, volume.get_winlen())
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    # -----------------------------------------------------------------------

    def test_statistics(self):
        samples = self.create_samples(16000)
        volume = AudioVolume(self.open_audio(samples, 16000))
        expected = self.get_expected(samples, 160)
        self.assertEqual(min(expected), volume.min())
        self.assertEqual(max(expected), volume.max())
        self.assertAlmostEqual(statistics.fmean(expected), volume.mean(), places=6)
        self.assertAlmostEqual(statistics.median(expected), volume.median(), places=6)
        self.assertAlmostEqual(statistics.pstdev(expected), volume.stdev(), places=6)

    # -----------------------------------------------------------------------

    def test_global_volume_and_position(self):
        samples = self.create_samples(16100)
        audio = self.open_audio(samples, 16000)
        audio.seek(500)
        volume = AudioVolume(audio)
        self.assertEqual(round(statistics.pstdev(samples, mu=0), 2), volume.volume())
        self.assertEqual(500, audio.tell())

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
