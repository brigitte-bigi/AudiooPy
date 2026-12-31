# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioformat.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the script to reformat an audio file.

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
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

TESTS = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(TESTS), "audioopy", "scripts", "audioformat.py")

# ---------------------------------------------------------------------------


class TestAudioFormat(unittest.TestCase):
    """Run the script with its options and read the created file."""

    SAMPLES = (0, 256, -512, 1024)

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()

    # -----------------------------------------------------------------------

    def tearDown(self):
        self._directory.cleanup()

    # -----------------------------------------------------------------------

    def reformat(self, *options):
        """Return the sample width and the frames of the file created by the script."""
        input_name = os.path.join(self._directory.name, "input.wav")
        output_name = os.path.join(self._directory.name, "output.wav")
        with wave.open(input_name, "wb") as fp:
            fp.setnchannels(1)
            fp.setsampwidth(2)
            fp.setframerate(16000)
            fp.writeframes(struct.pack("<4h", *self.SAMPLES))

        command = [sys.executable, SCRIPT, "-w", input_name, "-o", output_name]
        command.extend(options)
        subprocess.run(command, check=True, capture_output=True)
        with wave.open(output_name, "rb") as fp:
            return fp.getsampwidth(), fp.readframes(fp.getnframes())

    # -----------------------------------------------------------------------

    def test_no_option(self):
        self.assertEqual((2, struct.pack("<4h", *self.SAMPLES)), self.reformat())

    # -----------------------------------------------------------------------

    def test_sample_width(self):
        # The 8-bit samples of a WAV file are unsigned
        self.assertEqual((1, bytes((128, 129, 126, 132))), self.reformat("-s", "1"))
        self.assertEqual((2, struct.pack("<4h", *self.SAMPLES)), self.reformat("-s", "2"))
        self.assertEqual((4, struct.pack("<4i", 0, 1 << 24, -(1 << 25), 1 << 26)), self.reformat("-s", "4"))

    # -----------------------------------------------------------------------

    def test_bias(self):
        # The sample width is not changed by the bias
        for bias in (1, 4, 100):
            expected = struct.pack("<4h", bias, 256 + bias, -512 + bias, 1024 + bias)
            self.assertEqual((2, expected), self.reformat("-b", str(bias)))

    # -----------------------------------------------------------------------

    def test_sample_width_and_bias(self):
        # The bias is added to the converted samples
        self.assertEqual((1, bytes((131, 132, 129, 135))), self.reformat("-s", "1", "-b", "3"))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
