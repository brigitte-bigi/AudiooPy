# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioresample.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the script to resample an audio file.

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
import subprocess
import sys
import tempfile
import unittest
import wave

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "audioopreference.json")
SCRIPT = os.path.join(os.path.dirname(TESTS), "audioopy", "scripts", "audioresample.py")

# ---------------------------------------------------------------------------


class TestAudioResample(unittest.TestCase):
    """Run the script and compare its result to audioop.ratecv."""

    FORMATS = {2: "h", 4: "i"}

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()

    # -----------------------------------------------------------------------

    def tearDown(self):
        self._directory.cleanup()

    # -----------------------------------------------------------------------

    @staticmethod
    def pack_wav(samples, width):
        """Return the frames of a wav file: the 8 bits samples are unsigned."""
        if width == 1:
            return bytes(sample + 128 for sample in samples)
        return struct.pack("<%d%s" % (len(samples), TestAudioResample.FORMATS[width]), *samples)

    # -----------------------------------------------------------------------

    def resample(self, frames, width, nb_channels, in_rate, out_rate):
        """Return the parameters and the frames of the file created by the script."""
        input_name = os.path.join(self._directory.name, "input.wav")
        output_name = os.path.join(self._directory.name, "output.wav")
        with wave.open(input_name, "wb") as fp:
            fp.setnchannels(nb_channels)
            fp.setsampwidth(width)
            fp.setframerate(in_rate)
            fp.writeframes(frames)

        command = [sys.executable, SCRIPT, "-w", input_name, "-o", output_name, "-r", str(out_rate)]
        subprocess.run(command, check=True, capture_output=True)
        with wave.open(output_name, "rb") as fp:
            return fp.getparams()[:3], fp.readframes(fp.getnframes())

    # -----------------------------------------------------------------------

    def test_resample(self):
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            reference = json.load(fp)
        for width in (1, 2, 4):
            nb_files = 0
            for case in reference["ratecv"][str(width)]:
                if case[0] in ("sine", "random") and case[2:6] == [44100, 16000, 1, 0]:
                    nb_channels, expected = case[1], case[6]
                    frames = self.pack_wav(reference["signals"][str(width)][case[0]], width)
                    params, result = self.resample(frames, width, nb_channels, 44100, 16000)
                    self.assertEqual((nb_channels, width, 16000), params)
                    self.assertEqual(self.pack_wav(expected, width), result)
                    nb_files += 1
            self.assertEqual(4, nb_files)

    # -----------------------------------------------------------------------

    def test_duration(self):
        for width in (1, 2, 4):
            for nb_channels in (1, 2):
                frames = b"\x01" * (8000 * width * nb_channels)
                params, result = self.resample(frames, width, nb_channels, 32000, 16000)
                self.assertEqual((nb_channels, width, 16000), params)
                self.assertEqual(4000 * width * nb_channels, len(result))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
