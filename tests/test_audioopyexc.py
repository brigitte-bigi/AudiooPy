# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioopyexc.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the exceptions of AudiooPy.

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

from audioopy.audioopyexc import AudioDataError
from audioopy.audioopyexc import AudioError
from audioopy.audioopyexc import AudioIOError
from audioopy.audioopyexc import AudioTypeError
from audioopy.audioopyexc import ChannelError
from audioopy.audioopyexc import ChannelIndexError
from audioopy.audioopyexc import FrameRateError
from audioopy.audioopyexc import IntervalError
from audioopy.audioopyexc import MixChannelError
from audioopy.audioopyexc import NumberFramesError
from audioopy.audioopyexc import SampleWidthError

# ---------------------------------------------------------------------------


class TestAudioopyExceptions(unittest.TestCase):
    """Check the type, the number and the values of the messages."""

    def check_error(self, error, base, number, *values):
        """Check an exception. The text is not verified: it is translated."""
        self.assertIsInstance(error, base)
        message = str(error)
        header = ":ERROR {:d}: ".format(number)
        self.assertEqual(1, message.count(header))
        text = message.split(header)[1]
        self.assertGreater(len(text.strip(" '\"")), 0)
        for value in values:
            self.assertIn(str(value), text)

    # -----------------------------------------------------------------------

    def test_audio_errors(self):
        self.check_error(AudioError(), Exception, 2000)
        self.check_error(AudioTypeError("mp3"), TypeError, 2005, "mp3")
        self.check_error(AudioIOError("reason", "file.wav"), IOError, 2010, "reason", "file.wav")
        self.check_error(AudioDataError("file.wav"), Exception, 2015, "file.wav")

    def test_channel_errors(self):
        self.check_error(ChannelIndexError(7), ValueError, 2020, 7)
        self.check_error(IntervalError(12, 5), ValueError, 2025, 12, 5)
        self.check_error(ChannelError(), Exception, 2050)

    def test_mix_channel_errors(self):
        self.check_error(MixChannelError(), ValueError, 2050)
        self.check_error(MixChannelError(1), ValueError, 2060)
        self.check_error(MixChannelError(2), ValueError, 2061)
        self.check_error(MixChannelError(3), ValueError, 2062)

    def test_frames_errors(self):
        self.check_error(SampleWidthError(3), ValueError, 2070, 3)
        self.check_error(FrameRateError(45), ValueError, 2080, 45)

    def test_number_frames_error(self):
        self.check_error(NumberFramesError(7, 2, 3), Exception, 2090, 7, 2, 3)

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
