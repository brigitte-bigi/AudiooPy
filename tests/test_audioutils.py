# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioframes.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test of the audio frames.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024-2025  Brigitte Bigi, CNRS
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
import tempfile
import unittest
import unittest.mock

from audioopy.audioutils import times2frames
from audioopy.audioutils import frames2times
from audioopy.audioutils import extract_audio_channel
from audioopy.audioutils import extract_channel_fragment
from audioopy.audioutils import format_channel
from audioopy.audioutils import write_channel
from unittest.mock import MagicMock
from audioopy.channel import Channel

PROGRAM = os.path.dirname(os.path.abspath(__file__))
SAMPLE_MONO_16K = os.path.join(PROGRAM, "samples", "oriana1.wav")      # mono 16kHz sw=2
SAMPLE_MONO_44K = os.path.join(PROGRAM, "samples", "F_F_B003_P8.wav")  # mono 44.1kHz sw=2
SAMPLE_STEREO   = os.path.join(PROGRAM, "samples", "oriana3.wave")     # stereo 16kHz sw=2


def make_channel(nsamples=320, framerate=16000, sampwidth=2, value=100):
    """Build a synthetic Channel with constant sample value."""
    fmt = {1: 'b', 2: 'h', 4: 'i'}[sampwidth]
    frames = struct.pack('<%d%s' % (nsamples, fmt), *([value] * nsamples))
    return Channel(framerate, sampwidth, frames)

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


# ---------------------------------------------------------------------------


class TestExtractAudioChannel(unittest.TestCase):
    """Integration tests for extract_audio_channel (real file I/O)."""

    def test_mono_channel_zero(self):
        channel = extract_audio_channel(SAMPLE_MONO_16K, 0)
        self.assertIsInstance(channel, Channel)
        self.assertEqual(channel.get_framerate(), 16000)
        self.assertEqual(channel.get_sampwidth(), 2)
        self.assertGreater(channel.get_nframes(), 0)

    def test_stereo_channel_index(self):
        # oriana3.wave is stereo: indices 0 and 1 are both valid
        ch0 = extract_audio_channel(SAMPLE_STEREO, 0)
        ch1 = extract_audio_channel(SAMPLE_STEREO, 1)
        self.assertIsInstance(ch0, Channel)
        self.assertIsInstance(ch1, Channel)
        self.assertEqual(ch0.get_nframes(), ch1.get_nframes())

    def test_string_index_coerced(self):
        # idx is coerced to int inside the function
        channel = extract_audio_channel(SAMPLE_MONO_16K, "0")
        self.assertIsInstance(channel, Channel)


# ---------------------------------------------------------------------------


class TestExtractChannelFragment(unittest.TestCase):
    """Tests for extract_channel_fragment."""

    def setUp(self):
        # 3200 samples = 0.2 s at 16 kHz, sw=2
        self.channel = make_channel(nsamples=3200, framerate=16000, sampwidth=2, value=50)

    def test_basic_extraction(self):
        # Extract [0.05, 0.10] → 800 samples
        result = extract_channel_fragment(self.channel, 0.05, 0.10)
        self.assertIsInstance(result, Channel)
        self.assertEqual(result.get_nframes(), 800)

    def test_full_duration(self):
        result = extract_channel_fragment(self.channel, 0.0, 0.2)
        self.assertEqual(result.get_nframes(), 3200)

    def test_silence_padding(self):
        # 0.01 s silence on each side at 16000 Hz = 160 frames × 2 sides
        result_no_silence = extract_channel_fragment(self.channel, 0.05, 0.10, silence=0.)
        result_silence    = extract_channel_fragment(self.channel, 0.05, 0.10, silence=0.01)
        self.assertEqual(
            result_silence.get_nframes(),
            result_no_silence.get_nframes() + 2 * 160,
        )

    def test_output_is_always_16kHz_sw2(self):
        # extract_channel_fragment always returns Channel(16000, 2, …)
        result = extract_channel_fragment(self.channel, 0.0, 0.1)
        self.assertEqual(result.get_framerate(), 16000)
        self.assertEqual(result.get_sampwidth(), 2)


# ---------------------------------------------------------------------------


class TestFormatChannel(unittest.TestCase):
    """Tests for format_channel."""

    def test_no_conversion_needed(self):
        channel = make_channel(framerate=16000, sampwidth=2)
        result = format_channel(channel, 16000, 2)
        # Same object returned when already in the right format
        self.assertIs(result, channel)

    def test_sampwidth_conversion(self):
        channel = make_channel(framerate=16000, sampwidth=2)
        result = format_channel(channel, 16000, 1)
        self.assertIsInstance(result, Channel)
        self.assertEqual(result.get_sampwidth(), 1)
        self.assertEqual(result.get_framerate(), 16000)

    def test_framerate_conversion(self):
        # Use a real 44.1 kHz file so the converter has valid data
        from audioopy.aio import open as audio_open
        audio = audio_open(SAMPLE_MONO_44K)
        i = audio.extract_channel(0)
        channel_44k = audio.get_channel(i)
        audio.close()

        result = format_channel(channel_44k, 16000, 2)
        self.assertIsInstance(result, Channel)
        self.assertEqual(result.get_framerate(), 16000)
        self.assertEqual(result.get_sampwidth(), 2)

    def test_both_different(self):
        channel = make_channel(framerate=16000, sampwidth=2)
        result = format_channel(channel, 8000, 1)
        self.assertEqual(result.get_sampwidth(), 1)


# ---------------------------------------------------------------------------


class TestWriteChannel(unittest.TestCase):
    """Tests for write_channel."""

    def test_writes_wav_file(self):
        channel = make_channel(nsamples=160, framerate=16000, sampwidth=2)
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            write_channel(path, channel)
            self.assertTrue(os.path.exists(path))
            self.assertGreater(os.path.getsize(path), 0)
        finally:
            os.unlink(path)

    def test_written_file_is_readable(self):
        from audioopy.aio import open as audio_open
        channel = make_channel(nsamples=320, framerate=16000, sampwidth=2, value=100)
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            write_channel(path, channel)
            audio = audio_open(path)
            self.assertEqual(audio.get_nchannels(), 1)
            self.assertEqual(audio.get_framerate(), 16000)
            self.assertEqual(audio.get_sampwidth(), 2)
            self.assertEqual(audio.get_nframes(), 320)
            audio.close()
        finally:
            os.unlink(path)
