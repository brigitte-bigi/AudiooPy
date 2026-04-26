"""
:filename: tests.test_channelformatter.py
:author: Brigitte Bigi
:contributor: Nicolas Chazeau
:contact: contact@sppas.org
:summary: Test of the channel formatter.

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
import os.path

from audioopy.aio import open as audio_open
from audioopy.channelformatter import ChannelFormatter

# ---------------------------------------------------------------------------

sample_1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "oriana1.wav")  # mono; 16000Hz; 16bits
sample_2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "F_F_B003_P8.wav")  # mono; 44100Hz; 32bits

# ---------------------------------------------------------------------------


class TestChannelFormatter(unittest.TestCase):

    def setUp(self):
        self._sample_1 = audio_open(sample_1)
        self._sample_2 = audio_open(sample_2)
        self._sample_1.extract_channel(0)
        self._sample_2.extract_channel(0)

    def tearDown(self):
        self._sample_1.close()
        self._sample_2.close()

    # -----------------------------------------------------------------------

    def test_Sync(self):
        channel = self._sample_1.get_channel(0)

        formatter = ChannelFormatter(self._sample_2.get_channel(0))
        formatter.sync(channel)

        self.assertEqual(channel.get_framerate(), formatter.get_channel().get_framerate())
        self.assertEqual(channel.get_sampwidth(), formatter.get_channel().get_sampwidth())

    # -----------------------------------------------------------------------

    def test_getters_and_setters(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))

        # Test default values
        self.assertEqual(formatter.get_framerate(), self._sample_1.get_channel(0).get_framerate())
        self.assertEqual(formatter.get_sampwidth(), self._sample_1.get_channel(0).get_sampwidth())

        # Test setters
        formatter.set_framerate(44100)
        formatter.set_sampwidth(4)
        self.assertEqual(formatter.get_framerate(), 44100)
        self.assertEqual(formatter.get_sampwidth(), 4)

    # -----------------------------------------------------------------------

    def test_convert(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        formatter.set_framerate(48000)
        formatter.set_sampwidth(2)
        formatter.convert()

        self.assertEqual(formatter.get_channel().get_framerate(), 48000)
        self.assertEqual(formatter.get_channel().get_sampwidth(), 2)

    # -----------------------------------------------------------------------

    def test_bias(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        original_frames = formatter.get_channel().get_frames()
        formatter.bias(100)
        modified_frames = formatter.get_channel().get_frames()
        self.assertNotEqual(original_frames, modified_frames)

        # Step 1: Simulate frames
        initial_frames = b"\x01\x02\x03\x04"   # Representing simple byte values
        expected_frames = b"\x02\x02\x04\x04"  # Result of bias
        # Step 2: Create formatter with simulated frames
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        formatter.get_channel().set_frames(initial_frames)
        # Step 3: Apply bias
        formatter.bias(1)
        # Step 4: Verify the result
        self.assertEqual(expected_frames, formatter.get_channel().get_frames())

    # -----------------------------------------------------------------------

    def test_mul(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        original_frames = formatter.get_channel().get_frames()
        formatter.mul(1.5)
        modified_frames = formatter.get_channel().get_frames()
        self.assertNotEqual(original_frames, modified_frames)

        # Step 1: Simulate frames
        initial_frames = b"\x01\x02\x03\x04"   # Representing simple byte values
        expected_frames = b"\x02\x04\x06\x08"  # Result of multiplying each value by 2
        # Step 2: Create formatter with simulated frames
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        formatter.get_channel().set_frames(initial_frames)
        # Step 3: Apply multiplication
        formatter.mul(2)
        # Step 4: Verify the result
        self.assertEqual(expected_frames, formatter.get_channel().get_frames())

    # -----------------------------------------------------------------------

    def test_remove_offset(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        original_frames = formatter.get_channel().get_frames()
        formatter.remove_offset()
        modified_frames = formatter.get_channel().get_frames()

        self.assertNotEqual(original_frames, modified_frames)

        # Simulate frames with offset
        initial_frames = b"\x03\x03\x03\x03"  # Frames with an average offset
        formatter.get_channel().set_frames(initial_frames)

        formatter.remove_offset()
        modified_frames = formatter.get_channel().get_frames()

        # Verify that the offset is removed
        self.assertNotEqual(original_frames, modified_frames)
        self.assertEqual(modified_frames, b"\x00\x00\x00\x00")  # Offset removed

    # -----------------------------------------------------------------------

    def test_remove_frames(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        original_frames = formatter.get_channel().get_frames()
        formatter.remove_frames(10, 20)
        modified_frames = formatter.get_channel().get_frames()
        self.assertNotEqual(original_frames, modified_frames)

        initial_frames = b"\x01\x02\x03\x04\x05\x06"
        formatter.get_channel().set_frames(initial_frames)

        with self.assertRaises(ValueError):
            formatter.remove_frames(3, 1)  # begin > end

        with self.assertRaises(ValueError):
            formatter.remove_frames(12, 12)  # > length

        with self.assertRaises(ValueError):
            formatter.remove_frames(-1, 2)  # begin negative
        with self.assertRaises(ValueError):
            formatter.remove_frames(0, -1)  # end negative

        # Simulate frames and test frame removal
        formatter.set_sampwidth(1)

        formatter.get_channel().set_frames(initial_frames)
        formatter.remove_frames(1, 3)  # Remove frames 1 and 2
        modified_frames = formatter.get_channel().get_frames()
        self.assertEqual(b"\x01\x05\x06", modified_frames)

        initial_frames = b"\x01\x02\x03\x04\x05\x06"
        formatter.get_channel().set_frames(initial_frames)
        formatter.remove_frames(0, 0)  # Remove the first frame
        modified_frames = formatter.get_channel().get_frames()
        self.assertEqual(b"\x02\x03\x04\x05\x06", modified_frames)

        initial_frames = b"\x01\x02\x03\x04\x05\x06"
        formatter.get_channel().set_frames(initial_frames)
        formatter.remove_frames(5, 5)  # Remove the last frame
        modified_frames = formatter.get_channel().get_frames()
        self.assertEqual(b"\x01\x02\x03\x04\x05", modified_frames)

        initial_frames = b"\x01\x02\x03\x04\x05\x06"
        formatter.get_channel().set_frames(initial_frames)
        formatter.remove_frames(3, 3)  # Remove the last frame
        modified_frames = formatter.get_channel().get_frames()
        self.assertEqual(b"\x01\x02\x03\x05\x06", modified_frames)

    # -----------------------------------------------------------------------

    def test_add_frames(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        original_frames = formatter.get_channel().get_frames()

        initial_frames = b"\x01\x02\x03\x04"

        # Test invalid position (negative)
        with self.assertRaises(ValueError):
            formatter.add_frames(b"\x01\x02", -1)  # Invalid negative position

        # Test invalid type for frames
        with self.assertRaises(TypeError):
            formatter.add_frames("invalid", 2)  # Frames should be of type bytes

        # Test invalid frame length (not a multiple of sampwidth)
        with self.assertRaises(ValueError):
            formatter.add_frames(b"\x01\x02\x03", 2)  # Length is not a multiple of sampwidth

        #
        formatter.set_sampwidth(1)

        # Test adding frames at a valid position
        formatter.add_frames(b"\x00\x01\x02\x03", 10)
        modified_frames = formatter.get_channel().get_frames()
        self.assertNotEqual(original_frames, modified_frames)

        # Test adding frames at a specific position
        formatter.get_channel().set_frames(initial_frames)
        new_frames = b"\x05\x06"
        formatter.add_frames(new_frames, 2)
        modified_frames = formatter.get_channel().get_frames()
        expected_frames = b"\x01\x02\x05\x06\x03\x04"
        self.assertEqual(expected_frames, modified_frames)

        # Test adding frames at the end
        formatter.get_channel().set_frames(initial_frames)
        new_frames = b"\x05\x06\x07\x08"
        formatter.add_frames(new_frames, 4)  # Adding at the end
        modified_frames = formatter.get_channel().get_frames()
        expected_frames = b"\x01\x02\x03\x04\x05\x06\x07\x08"
        self.assertEqual(expected_frames, modified_frames)

        # Test edge case: adding frames at position 0
        formatter.get_channel().set_frames(initial_frames)
        new_frames = b"\x00\x00"
        formatter.add_frames(new_frames, 0)  # Add at the start
        modified_frames = formatter.get_channel().get_frames()
        expected_frames = b"\x00\x00\x01\x02\x03\x04"
        self.assertEqual(expected_frames, modified_frames)

        # Test adding frames to an empty channel
        formatter.set_sampwidth(1)
        initial_frames = b""
        formatter.get_channel().set_frames(initial_frames)
        new_frames = b"\x05\x06\x07\x08"
        formatter.add_frames(new_frames, 0)  # Adding frames at the beginning
        modified_frames = formatter.get_channel().get_frames()
        self.assertEqual(new_frames, modified_frames)

    # -----------------------------------------------------------------------

    def test_append_frames(self):
        # Initialize the ChannelFormatter with the first channel of _sample_1
        formatter = ChannelFormatter(self._sample_1.get_channel(0))

        # Set sampwidth to 1 to ensure frame appending works with 1-byte samples
        formatter.set_sampwidth(1)

        # Test basic appending of frames
        original_frames = formatter.get_channel().get_frames()
        formatter.append_frames(b"\x00\x01\x02\x03")
        modified_frames = formatter.get_channel().get_frames()

        # Assert that the frames have been modified (not the same)
        self.assertNotEqual(original_frames, modified_frames)

        # Simulate appending frames to existing frames
        initial_frames = b"\x01\x02\x03\x04"
        new_frames = b"\x05\x06"
        formatter.get_channel().set_frames(initial_frames)

        # Append new frames and verify if the modification is correct
        formatter.append_frames(new_frames)
        modified_frames = formatter.get_channel().get_frames()
        expected_frames = b"\x01\x02\x03\x04\x05\x06"

        # Assert that the frames have been appended correctly
        self.assertEqual(expected_frames, modified_frames)

        # Test appending frames to an empty frame list
        initial_frames = b""
        formatter.get_channel().set_frames(initial_frames)
        new_frames = b"\x01\x02\x03\x04"
        formatter.append_frames(new_frames)
        modified_frames = formatter.get_channel().get_frames()
        expected_frames = b"\x01\x02\x03\x04"

        # Assert that frames are correctly appended to an empty list
        self.assertEqual(expected_frames, modified_frames)

        # Test appending an empty frame list (nothing should change)
        initial_frames = b"\x01\x02\x03\x04"
        formatter.get_channel().set_frames(initial_frames)
        formatter.append_frames(b"")
        modified_frames = formatter.get_channel().get_frames()

        # Assert that no changes occurred to the frames (remained the same)
        self.assertEqual(initial_frames, modified_frames)

        # Test appending frames that are not a multiple of sampwidth
        formatter.set_sampwidth(2)
        with self.assertRaises(ValueError):
            formatter.append_frames(b"\x01\x02\x03")  # Length 3 is not a multiple of sampwidth

    # -----------------------------------------------------------------------

    def test_invalid_channel(self):
        with self.assertRaises(TypeError):
            ChannelFormatter(None)

    # -----------------------------------------------------------------------

    def test_invalid_sync(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        with self.assertRaises(TypeError):
            formatter.sync(None)

    # -----------------------------------------------------------------------

    def test_invalid_remove_frames(self):
        formatter = ChannelFormatter(self._sample_1.get_channel(0))
        with self.assertRaises(ValueError):
            formatter.remove_frames(20, 10)


