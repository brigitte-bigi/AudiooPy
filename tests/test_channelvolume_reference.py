# -*- coding:utf-8 -*-
"""
:filename: tests.test_channelvolume_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the volume of a channel with the results of statistics.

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

import statistics
import struct
import unittest

from audioopy.channel import Channel
from audioopy.channelvolume import ChannelVolume

# ---------------------------------------------------------------------------


class TestChannelVolumeReference(unittest.TestCase):
    """Compare the volumes to the ones estimated with the statistics library."""

    @staticmethod
    def create_samples(nb_samples):
        """Return samples with a volume which is changing, but never null."""
        return [((i * 7919) % 201 - 100) * (1 + (i // 500) % 9) + 1 for i in range(nb_samples)]

    # -----------------------------------------------------------------------

    @staticmethod
    def create_channel(samples, framerate=16000):
        """Return a channel with 16 bits samples."""
        return Channel(framerate, 2, struct.pack("<%dh" % len(samples), *samples))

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
        # The last window is full, or not
        for nb_samples in (0, 1, 160, 161, 16000, 16100):
            samples = self.create_samples(nb_samples)
            volume = ChannelVolume(self.create_channel(samples))
            self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    def test_low_volumes(self):
        # The volumes are 1, lower than 1, and a little higher than 0
        for samples in ([1, -1] * 160, [1, 0, 0, -1] * 80, [1] + [0] * 159):
            volume = ChannelVolume(self.create_channel(samples))
            self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    def test_volumes_framerate_11025(self):
        samples = self.create_samples(11025 * 6)
        volume = ChannelVolume(self.create_channel(samples, 11025))
        self.assertEqual(self.get_expected(samples, 110), volume.volumes())

    def test_volumes_framerate_22050(self):
        samples = self.create_samples(22050 * 6)
        volume = ChannelVolume(self.create_channel(samples, 22050))
        self.assertEqual(self.get_expected(samples, 220), volume.volumes())

    def test_volumes_silence(self):
        # The volume of a silence is 0
        samples = self.create_samples(320) + [0] * 320 + self.create_samples(320)
        volume = ChannelVolume(self.create_channel(samples))
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())
        self.assertEqual(0., volume.volume_at(2))

    # -----------------------------------------------------------------------

    def test_volumes_silence_at_the_end(self):
        # The volume of the last window is estimated, even if it is a silence and if it is not full
        samples = self.create_samples(320)
        expected = self.get_expected(samples, 160)
        for nb_zeros, silence in ((80, [0.]), (160, [0.]), (240, [0., 0.])):
            volume = ChannelVolume(self.create_channel(samples + [0] * nb_zeros))
            self.assertEqual(expected + silence, volume.volumes())

    # -----------------------------------------------------------------------

    def test_win_len(self):
        samples = self.create_samples(16100)
        volume = ChannelVolume(self.create_channel(samples), win_len=0.02)
        self.assertEqual(0.02, volume.get_winlen())
        self.assertEqual(self.get_expected(samples, 320), volume.volumes())

    def test_win_len_range(self):
        samples = self.create_samples(16100)
        for win_len, nb_values in ((0.001, 16), (0.2, 3200)):
            volume = ChannelVolume(self.create_channel(samples), win_len)
            self.assertEqual(win_len, volume.get_winlen())
            self.assertEqual(self.get_expected(samples, nb_values), volume.volumes())

    def test_win_len_out_of_range(self):
        # The given length is ignored: the volumes are the ones of the assigned length
        samples = self.create_samples(16100)
        volume = ChannelVolume(self.create_channel(samples), win_len=0.5)
        self.assertEqual(0.01, volume.get_winlen())
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    # -----------------------------------------------------------------------

    def test_evaluate(self):
        # The modified values are estimated again
        samples = self.create_samples(16100)
        volume = ChannelVolume(self.create_channel(samples))
        volume.set_volume_value(3, 12345.)
        self.assertEqual(12345., volume.volume_at(3))
        volume.evaluate()
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())

    def test_evaluate_win_len(self):
        samples = self.create_samples(16100)
        volume = ChannelVolume(self.create_channel(samples))
        volume.evaluate(win_len=0.02)
        self.assertEqual(self.get_expected(samples, 320), volume.volumes())
        self.assertEqual(0.02, volume.get_winlen())

    def test_evaluate_new_frames(self):
        channel = self.create_channel(self.create_samples(16100))
        volume = ChannelVolume(channel)
        samples = self.create_samples(3200)
        channel.set_frames(struct.pack("<%dh" % len(samples), *samples))
        volume.evaluate()
        self.assertEqual(self.get_expected(samples, 160), volume.volumes())
        self.assertEqual(round(statistics.pstdev(samples, mu=0), 2), volume.volume())

    def test_calculate_volumes(self):
        # The default length of a window is 10 ms
        samples = self.create_samples(16100)
        volumes = ChannelVolume.calculate_volumes(self.create_channel(samples))
        self.assertEqual(self.get_expected(samples, 160), volumes)

    def test_repr(self):
        volume = ChannelVolume(self.create_channel([3, -3] * 160))
        self.assertEqual("[3.0, 3.0]", repr(volume))

    # -----------------------------------------------------------------------

    def test_global_volume_and_position(self):
        samples = self.create_samples(16100)
        channel = self.create_channel(samples)
        channel.seek(500)
        volume = ChannelVolume(channel)
        self.assertEqual(round(statistics.pstdev(samples, mu=0), 2), volume.volume())
        self.assertEqual(500, channel.tell())
        volume.evaluate()
        self.assertEqual(500, channel.tell())

    # -----------------------------------------------------------------------

    def test_normalize_volumes(self):
        # 15% of the values are higher than the 85th percentile
        samples = self.create_samples(16000)
        volume = ChannelVolume(self.create_channel(samples))
        for i in range(100):
            volume.set_volume_value(i, float((i * 37) % 100))
        initial = list(volume.volumes())
        nb_modified = volume.normalize_volumes()
        highest = max(volume.volumes())
        self.assertIn(nb_modified, (14, 15))
        self.assertEqual(nb_modified, sum(value > highest for value in initial))
        self.assertEqual([min(value, highest) for value in initial], volume.volumes())

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
