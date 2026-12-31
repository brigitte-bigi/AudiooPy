# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioconvert_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Compare AudioConverter to independent estimations.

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

import unittest

from audioopy.audioconvert import AudioConverter

# ---------------------------------------------------------------------------


class TestAudioConverterReference(unittest.TestCase):
    """Compare AudioConverter to the Python integers and to the definitions."""

    def test_unpack_data(self):
        frames = bytes([(i * 37) % 256 for i in range(48)])
        for width in (1, 2, 4):
            expected = list()
            for i in range(0, len(frames), width):
                expected.append(int.from_bytes(frames[i:i + width], "little", signed=True))
            for nb_channels in (1, 2, 3):
                samples = AudioConverter.unpack_data(frames, width, nb_channels)
                self.assertEqual([expected[c::nb_channels] for c in range(nb_channels)], samples)

    # -----------------------------------------------------------------------

    def test_samples2frames_default_channel(self):
        self.assertEqual(b"\x01\x00\xfe\xff", AudioConverter.samples2frames([[1, -2]], 2))

    # -----------------------------------------------------------------------

    def test_samples2frames(self):
        samples = [[1, -2, 127], [-128, 5, -6]]
        for width in (1, 2, 4):
            expected = b""
            for value in (1, -128, -2, 5, 127, -6):
                expected += value.to_bytes(width, "little", signed=True)
            self.assertEqual(expected, AudioConverter.samples2frames(samples, width, 2))

    # -----------------------------------------------------------------------

    def compare_round_trip(self, width):
        """The frames are the same after they were turned into samples."""
        frames = bytes(range(256)) * 3
        for nb_channels in (1, 2, 3):
            samples = AudioConverter.unpack_data(frames, width, nb_channels)
            self.assertEqual(frames, AudioConverter.samples2frames(samples, width, nb_channels))

    def test_round_trip_8_bits(self):
        self.compare_round_trip(1)

    def test_round_trip_16_bits(self):
        self.compare_round_trip(2)

    def test_round_trip_32_bits(self):
        self.compare_round_trip(4)

    # -----------------------------------------------------------------------

    def test_hz2mel(self):
        # The scale is 2595 * log10(1 + hertz/700). The logarithms of 1, 10 and 100 are 0, 1 and 2.
        self.assertEqual(0., AudioConverter.hz2mel(0))
        self.assertAlmostEqual(2595., AudioConverter.hz2mel(6300), places=6)
        self.assertAlmostEqual(5190., AudioConverter.hz2mel(69300), places=6)
        # By definition, 1000 mels is the pitch of 1000 Hz
        self.assertAlmostEqual(1000., AudioConverter.hz2mel(1000), delta=0.1)

    def test_mel2hz(self):
        self.assertEqual(0., AudioConverter.mel2hz(0))
        self.assertEqual(6300., AudioConverter.mel2hz(2595))
        self.assertEqual(69300., AudioConverter.mel2hz(5190))
        for hertz in (20, 100, 440, 700, 1000, 4000, 8000, 22050):
            self.assertAlmostEqual(hertz, AudioConverter.mel2hz(AudioConverter.hz2mel(hertz)), places=2)
        # The result has 2 digits
        self.assertAlmostEqual(440.25, AudioConverter.mel2hz(AudioConverter.hz2mel(440.25)), delta=0.02)
        for mel in (100, 500, 1000, 2000):
            self.assertEqual(round(AudioConverter.mel2hz(mel), 2), AudioConverter.mel2hz(mel))

    # -----------------------------------------------------------------------

    def test_amp2db(self):
        self.assertEqual(20., AudioConverter.amp2db(10))
        self.assertEqual(80., AudioConverter.amp2db(10000))
        self.assertEqual(90.31, AudioConverter.amp2db(32767))
        self.assertEqual(0., AudioConverter.amp2db(0))
        # The value is increased by 6.02dB if the amplitude is doubled
        for value in (3, 50, 1234):
            difference = AudioConverter.amp2db(2 * value) - AudioConverter.amp2db(value)
            self.assertAlmostEqual(6.02, difference, delta=0.011)

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
