# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioframes.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test of the audio frames.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024 Brigitte Bigi, CNRS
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

from audioopy.audioutils import times2frames
from audioopy.audioutils import frames2times
from audioopy.audioutils import extract_audio_channel
from audioopy.audioutils import extract_channel_fragment
from audioopy.audioutils import format_channel
from audioopy.audioutils import write_channel
from unittest.mock import MagicMock
from audioopy.channel import Channel

# ---------------------------------------------------------------------------


class TestAudioUtils(unittest.TestCase):
    """Unit tests for audio frame utilities."""

    def setUp(self):
        """Set up any necessary resources before tests."""
        self.framerate = 16000  # Frames per second, typically 16kHz
        self.sampwidth = 2  # Sample width (16-bit)
        self.audio_filename = "test_audio.wav"
        self.channel = MagicMock(spec=Channel)
        self.channel.get_framerate.return_value = self.framerate
        self.channel.get_sampwidth.return_value = self.sampwidth

    def test_frames2times(self):
        """Test the frames2times function."""
        frames = [(0, 160), (160, 320)]  # example frame positions (from_pos, to_pos)
        expected_times = [(0.0, 0.01), (0.01, 0.02)]  # Expected time values for 16kHz framerate

        # Convert frames to times
        times = frames2times(frames, self.framerate)

        # Assert that the result matches the expected times
        self.assertEqual(times, expected_times, "frames2times did not convert frames correctly.")

    def test_times2frames(self):
        """Test the times2frames function."""
        times = [(0.0, 0.01), (0.01, 0.02)]  # example time intervals (from_time, to_time)
        expected_frames = [(0, 160), (160, 320)]  # Expected frame positions for 16kHz framerate

        # Convert times to frames
        frames = times2frames(times, self.framerate)

        # Assert that the result matches the expected frames
        self.assertEqual(frames, expected_frames, "times2frames did not convert times correctly.")

    def test_edge_case_empty_frames(self):
        """Test the case where the frames list is empty."""
        frames = []
        expected_times = []

        # Convert empty frames to times
        times = frames2times(frames, self.framerate)

        # Assert that the result is also an empty list
        self.assertEqual(times, expected_times, "Empty frames should return empty times.")

    def test_edge_case_empty_times(self):
        """Test the case where the times list is empty."""
        times = []
        expected_frames = []

        # Convert empty times to frames
        frames = times2frames(times, self.framerate)

        # Assert that the result is also an empty list
        self.assertEqual(frames, expected_frames, "Empty times should return empty frames.")

    def test_extract_audio_channel(self):
        """Test extracting a specific channel from an audio file."""
        idx = 1
        mock_audio = MagicMock()
        mock_audio.extract_channel.return_value = idx
        mock_audio.get_channel.return_value = self.channel

        with unittest.mock.patch('audioopy.audioutils.audio_open', return_value=mock_audio):
            channel = extract_audio_channel(self.audio_filename, idx)

        # Check that the correct channel is extracted
        mock_audio.extract_channel.assert_called_once_with(idx)
        self.assertEqual(channel, self.channel, "The extracted channel does not match the expected channel.")
