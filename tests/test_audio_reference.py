# -*- coding:utf-8 -*-
"""
:filename: tests.test_audio_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Compare AudioPCM to the wave standard library.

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
from audioopy.audio import AudioPCM
from audioopy.channel import Channel
from audioopy.audioopyexc import AudioDataError
from audioopy.audioopyexc import AudioError
from audioopy.audioopyexc import ChannelIndexError

# ---------------------------------------------------------------------------


class TestAudioPCMReference(unittest.TestCase):
    """Compare AudioPCM to the samples written with the wave standard library."""

    FORMATS = {2: "h", 4: "i"}

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self._audios = list()

    # -----------------------------------------------------------------------

    def tearDown(self):
        for audio in self._audios:
            if audio.get_audiofp() is not None:
                audio.close()
        self._directory.cleanup()

    # -----------------------------------------------------------------------

    @staticmethod
    def create_channels(nb_channels, nb_frames=50):
        """Return different samples for each channel."""
        channels = list()
        for c in range(nb_channels):
            channels.append([((i * 37) % 101 - 50) * (c + 1) + c for i in range(nb_frames)])
        return channels

    # -----------------------------------------------------------------------

    def open_audio(self, channels, width=2, framerate=16000):
        """Write the samples of the channels in a wav file and open it."""
        filename = os.path.join(self._directory.name, "audio{:d}.wav".format(len(self._audios)))
        samples = [sample for frame in zip(*channels) for sample in frame]
        with wave.open(filename, "wb") as fp:
            fp.setnchannels(len(channels))
            fp.setsampwidth(width)
            fp.setframerate(framerate)
            fp.writeframes(struct.pack("<%d%s" % (len(samples), self.FORMATS[width]), *samples))

        audio = audio_open(filename)
        self._audios.append(audio)
        return audio

    # -----------------------------------------------------------------------

    def get_samples(self, channel):
        """Return the samples of a channel."""
        frames = channel.get_frames()
        width = channel.get_sampwidth()
        return list(struct.unpack("<%d%s" % (len(frames) // width, self.FORMATS[width]), frames))

    # -----------------------------------------------------------------------
    # Channels of a file
    # -----------------------------------------------------------------------

    def test_extract_channel(self):
        for width in (2, 4):
            for nb_channels in (1, 2, 3):
                expected = self.create_channels(nb_channels)
                audio = self.open_audio(expected, width, 22050)
                for i in range(nb_channels):
                    self.assertEqual(i, audio.extract_channel(i))
                    channel = audio.get_channel(i)
                    self.assertEqual(expected[i], self.get_samples(channel))
                    self.assertEqual(width, channel.get_sampwidth())
                    self.assertEqual(22050, channel.get_framerate())

    def test_extract_channel_default_index(self):
        # The first channel is extracted
        expected = self.create_channels(2)
        audio = self.open_audio(expected)
        audio.extract_channel()
        self.assertEqual(expected[0], self.get_samples(audio.get_channel(0)))

    def test_extract_channel_any_position(self):
        expected = self.create_channels(2)
        audio = self.open_audio(expected)
        audio.seek(20)
        audio.extract_channel(1)
        self.assertEqual(expected[1], self.get_samples(audio.get_channel(0)))

    def test_extract_channel_invalid(self):
        audio = self.open_audio(self.create_channels(2))
        for index in (-1, 2):
            with self.assertRaises(ChannelIndexError):
                audio.extract_channel(index)
        self.assertEqual(0, len(audio))

    def test_extract_channels(self):
        for width in (2, 4):
            for nb_channels in (1, 2, 3):
                expected = self.create_channels(nb_channels)
                audio = self.open_audio(expected, width)
                audio.seek(10)
                audio.extract_channels()
                self.assertEqual(expected, [self.get_samples(channel) for channel in audio.get_channels()])

    # -----------------------------------------------------------------------
    # Content of a file
    # -----------------------------------------------------------------------

    def test_read_samples(self):
        for width in (2, 4):
            for nb_channels in (1, 2, 3):
                expected = self.create_channels(nb_channels)
                audio = self.open_audio(expected, width)
                self.assertEqual([samples[:20] for samples in expected], audio.read_samples(20))
                self.assertEqual(20, audio.tell())
                self.assertEqual([samples[20:] for samples in expected], audio.read_samples(100))

    def test_properties(self):
        audio = self.open_audio(self.create_channels(3, 100), 4, 8000)
        self.assertEqual(3, audio.get_nchannels())
        self.assertEqual(4, audio.get_sampwidth())
        self.assertEqual(8000, audio.get_framerate())
        self.assertEqual(100, audio.get_nframes())
        self.assertEqual(0.0125, audio.get_duration())

    def test_rms(self):
        # The root-mean-square is the standard deviation around 0
        for nb_channels in (1, 2, 3):
            channels = self.create_channels(nb_channels)
            audio = self.open_audio(channels)
            audio.seek(12)
            samples = [sample for channel in channels for sample in channel]
            self.assertEqual(round(statistics.pstdev(samples, mu=0), 2), audio.rms())
            self.assertEqual(12, audio.tell())

    def test_clipping_rate(self):
        # The threshold is 16383.5
        audio = self.open_audio([[0, 16000, 17000, 20000], [-16000, -17000, 100, 0]])
        audio.seek(3)
        self.assertEqual(3. / 8., audio.clipping_rate(0.5))
        self.assertEqual(3, audio.tell())

    def test_seek_invalid(self):
        audio = self.open_audio(self.create_channels(1))
        for position in (-1, 51):
            with self.assertRaises(Exception):
                audio.seek(position)

    # -----------------------------------------------------------------------
    # No file
    # -----------------------------------------------------------------------

    def test_no_file(self):
        audio = AudioPCM()
        for method in (audio.extract_channel, audio.extract_channels, audio.tell, audio.rewind, audio.rms,
                       audio.close):
            with self.assertRaises(AudioError):
                method()
        for method in (audio.seek, audio.read_frames, audio.read_samples, audio.clipping_rate):
            with self.assertRaises(AudioError):
                method(1)

    def test_no_file_no_channel(self):
        audio = AudioPCM()
        for method in (audio.get_nchannels, audio.get_sampwidth, audio.get_framerate, audio.get_nframes,
                       audio.get_duration, audio.read):
            with self.assertRaises(AudioDataError):
                method()

    def test_no_file_with_channels(self):
        audio = AudioPCM()
        audio.append_channel(Channel(8000, 4, b"\x00" * 400))
        audio.append_channel(Channel(8000, 4, b"\x00" * 400))
        self.assertEqual(2, audio.get_nchannels())
        self.assertEqual(4, audio.get_sampwidth())
        self.assertEqual(8000, audio.get_framerate())
        self.assertEqual(100, audio.get_nframes())
        self.assertEqual(0.0125, audio.get_duration())

    def test_not_implemented(self):
        audio = AudioPCM()
        for method in (audio.open, audio.save, audio.save_fragments):
            with self.assertRaises(NotImplementedError):
                method("audio.wav")

    # -----------------------------------------------------------------------
    # List of channels
    # -----------------------------------------------------------------------

    def test_list_of_channels(self):
        first = Channel(16000, 2, b"\x01\x00")
        second = Channel(16000, 2, b"\x02\x00")
        third = Channel(16000, 2, b"\x03\x00")
        audio = AudioPCM()
        self.assertEqual(0, audio.append_channel(first))
        self.assertEqual(1, audio.append_channel(third))
        audio.insert_channel(1, second)
        self.assertEqual(3, len(audio))
        self.assertEqual([first, second, third], list(audio))
        self.assertIs(second, audio[1])
        self.assertIs(third, audio.get_channel(2))
        audio.pop_channel(0)
        self.assertEqual([second, third], audio.get_channels())
        audio.remove_channel(third)
        self.assertEqual([second], audio.get_channels())

    def test_verify_channels(self):
        for other, expected in ((Channel(16000, 2, b"\x00" * 8), True), (Channel(8000, 2, b"\x00" * 8), False),
                                (Channel(16000, 4, b"\x00" * 16), False), (Channel(16000, 2, b"\x00" * 10), False)):
            audio = AudioPCM()
            audio.append_channel(Channel(16000, 2, b"\x01" * 8))
            audio.append_channel(other)
            self.assertIs(expected, audio.verify_channels())

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
