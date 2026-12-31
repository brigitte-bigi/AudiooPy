# -*- coding:utf-8 -*-
"""
:filename: tests.test_aio_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the audio files with the ones of wave, aifc and sunau.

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

import io
import json
import os
import statistics
import struct
import tempfile
import unittest
import wave

import audioopy.aio
from audioopy.aio.waveio import _IntWavFile
from audioopy.audio import AudioPCM
from audioopy.audioframes import AudioFrames
from audioopy.audioopyexc import AudioDataError
from audioopy.audioopyexc import AudioIOError
from audioopy.audioopyexc import MixChannelError
from audioopy.channel import Channel

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "aioreference.json")
FORMATS = {1: "b", 2: "h", 4: "i"}

# ---------------------------------------------------------------------------


def pack(samples, width):
    """Return the frames of the samples: little-endian and signed."""
    return struct.pack("<%d%s" % (len(samples), FORMATS[width]), *samples)


def unpack(frames, width):
    """Return the samples of the frames."""
    return list(struct.unpack("<%d%s" % (len(frames) // width, FORMATS[width]), frames))

# ---------------------------------------------------------------------------


class AioTestCase(unittest.TestCase):
    """Base class: the files of the reference were created with wave, aifc and sunau."""

    # The files AIFF-C can be read, but they are written like AIFF ones
    WRITTEN_FORMATS = ("wav", "aiff", "au")

    def setUp(self):
        self._directory = tempfile.TemporaryDirectory()
        self._audios = list()
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            self.reference = json.load(fp)

    # -----------------------------------------------------------------------

    def tearDown(self):
        for audio in self._audios:
            audio.close()
        self._directory.cleanup()

    # -----------------------------------------------------------------------

    def get_filename(self, name):
        """Return the name of a file in the temporary directory."""
        return os.path.join(self._directory.name, name)

    # -----------------------------------------------------------------------

    def open_content(self, extension, content):
        """Write the content in a file and open it."""
        filename = self.get_filename("input{:d}.{:s}".format(len(self._audios), extension))
        with open(filename, "wb") as fp:
            fp.write(content)
        audio = audioopy.aio.open(filename)
        self._audios.append(audio)
        return audio

    # -----------------------------------------------------------------------

    def open_case(self, case):
        """Open a file of the reference."""
        return self.open_content(case["format"], bytes.fromhex(case["content"]))

    # -----------------------------------------------------------------------

    @staticmethod
    def get_parameters_and_data(extension, content):
        """Return the parameters and the bytes of the samples of a file."""
        if extension == "wav":
            with wave.open(io.BytesIO(content), "rb") as fp:
                return fp.getparams()[:4], fp.readframes(fp.getnframes())
        if extension == "aiff":
            # The chunk COMM, then the data after the chunk header and the offset
            return content[12:38], content[54:]
        # All the fields of the header, except the offset of the data
        data_offset = struct.unpack(">I", content[4:8])[0]
        return content[8:24], content[data_offset:]

    # -----------------------------------------------------------------------

    def compare_file(self, extension, filename, expected):
        """Compare a file to the expected content."""
        with open(filename, "rb") as fp:
            content = fp.read()
        self.assertEqual(self.get_parameters_and_data(extension, expected),
                         self.get_parameters_and_data(extension, content))

# ---------------------------------------------------------------------------


class TestAioReading(AioTestCase):
    """The frames are always little-endian and signed."""

    def test_parameters(self):
        for case in self.reference:
            audio = self.open_case(case)
            self.assertEqual(case["nchannels"], audio.get_nchannels())
            self.assertEqual(case["width"], audio.get_sampwidth())
            self.assertEqual(case["framerate"], audio.get_framerate())
            self.assertEqual(7, audio.get_nframes())
            self.assertEqual(7 / case["framerate"], audio.get_duration())

    # -----------------------------------------------------------------------

    def test_read_frames(self):
        for case in self.reference:
            audio = self.open_case(case)
            expected = pack(case["samples"], case["width"])
            position = 3 * case["nchannels"] * case["width"]
            self.assertEqual(expected[:position], audio.read_frames(3))
            self.assertEqual(3, audio.tell())
            self.assertEqual(expected[position:], audio.read_frames(100))
            self.assertEqual(7, audio.tell())
            self.assertEqual(b"", audio.read_frames(1))
            audio.seek(3)
            self.assertEqual(expected[position:], audio.read_frames(4))
            audio.rewind()
            self.assertEqual(expected, audio.read())

    # -----------------------------------------------------------------------

    def test_read_one_by_one(self):
        for case in self.reference:
            audio = self.open_case(case)
            frames = [audio.read_frames(1) for i in range(7)]
            self.assertEqual(pack(case["samples"], case["width"]), b"".join(frames))
            self.assertEqual(b"", audio.read_frames(1))

    # -----------------------------------------------------------------------

    def test_seek_out_of_range(self):
        # The last valid position is the end of the file
        for case in self.reference:
            audio = self.open_case(case)
            audio.seek(7)
            self.assertEqual(b"", audio.read_frames(1))
            audio.seek(2)
            for position in (-1, 8):
                with self.assertRaises(Exception) as context:
                    audio.seek(position)
                self.assertIn("not in range", str(context.exception))
                self.assertEqual(2, audio.tell())

    # -----------------------------------------------------------------------

    def test_read_samples(self):
        for case in self.reference:
            nb_channels = case["nchannels"]
            expected = [case["samples"][i::nb_channels] for i in range(nb_channels)]
            self.assertEqual(expected, self.open_case(case).read_samples(7))

    # -----------------------------------------------------------------------

    def test_extract_channels(self):
        for case in self.reference:
            nb_channels = case["nchannels"]
            audio = self.open_case(case)
            audio.extract_channels()
            for i in range(nb_channels):
                self.assertEqual(case["samples"][i::nb_channels], unpack(audio[i].get_frames(), case["width"]))

    # -----------------------------------------------------------------------

    def test_rms(self):
        for case in self.reference:
            expected = statistics.pstdev(case["samples"], mu=0)
            self.assertAlmostEqual(expected, self.open_case(case).rms(), delta=0.01)

    # -----------------------------------------------------------------------

    def test_aifc_little_endian(self):
        for case in self.reference:
            if case["format"] == "aifc" and case["width"] == 2:
                frames = pack(case["samples"], 2)
                content = bytes.fromhex(case["content"])
                content = content[:-len(frames)].replace(b"NONE", b"sowt") + frames
                self.assertEqual(frames, self.open_content("aifc", content).read())

    # -----------------------------------------------------------------------

    def test_wav_extensible(self):
        # Before Python 3.12, the wave module can't open these files
        nb_files = 0
        for case in self.reference:
            if case["format"] == "wav" and case["width"] in (1, 2, 4):
                content = bytes.fromhex(case["content"])
                fmt = struct.pack("<H", 0xFFFE) + content[22:36] + struct.pack("<HHIH", 22, 8 * case["width"], 0, 1)
                fmt += b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"
                body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt + content[36:]
                audio = self.open_content("wav", b"RIFF" + struct.pack("<I", len(body)) + body)
                expected = pack(case["samples"], case["width"])
                self.assertEqual(case["width"], audio.get_sampwidth())
                self.assertEqual(case["nchannels"], audio.get_nchannels())
                self.assertEqual(case["framerate"], audio.get_framerate())
                self.assertEqual(expected, audio.read())
                # The reader used by the old versions, whatever the current one
                reader = _IntWavFile(self.get_filename("input{:d}.wav".format(len(self._audios) - 1)))
                self.assertEqual(case["width"], reader.getsampwidth())
                self.assertEqual(expected, reader.readframes(reader.getnframes()))
                reader.close()
                nb_files += 1
        self.assertGreater(nb_files, 0)

    # -----------------------------------------------------------------------

    def test_wav_float(self):
        # The highest value is 32767. With the extensible format, the format is in an extension.
        values = [0., 1., -1., 0.5, -0.25, 2.]
        expected = pack([0, 32767, -32767, 16384, -8192, 32767], 2)
        for width, code in ((4, "f"), (8, "d")):
            data = struct.pack("<6" + code, *values)
            parameters = struct.pack("<HIIHH", 2, 16000, 16000 * 2 * width, 2 * width, 8 * width)
            simple = struct.pack("<H", 3) + parameters
            extension = struct.pack("<HHIH", 22, 8 * width, 3, 3)
            extension += b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"
            extensible = struct.pack("<H", 0xFFFE) + parameters + extension
            for fmt in (simple, extensible):
                body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", len(data)) + data
                audio = self.open_content("wav", b"RIFF" + struct.pack("<I", len(body)) + body)
                self.assertEqual((2, 3, 2), (audio.get_nchannels(), audio.get_nframes(), audio.get_sampwidth()))
                self.assertEqual(expected, audio.read())

# ---------------------------------------------------------------------------


class TestAioHeaders(AioTestCase):
    """The headers of the files of the reference are changed."""

    # A chunk to ignore: its size is odd, so that a byte is added after it
    WAV_CHUNK = b"LIST\x03\x00\x00\x00abc\x00"
    AIFF_CHUNK = b"ANNO\x00\x00\x00\x03abc\x00"

    @staticmethod
    def create_float_chunks(values):
        """Return the chunks fmt and data of a mono WAV file with 32-bit float samples."""
        data = struct.pack("<%df" % len(values), *values)
        fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 3, 1, 16000, 64000, 4, 32)
        return fmt, b"data" + struct.pack("<I", len(data)) + data

    # -----------------------------------------------------------------------

    @staticmethod
    def create_wav(chunks, riff=b"RIFF", wave_id=b"WAVE"):
        """Return the content of a WAV file."""
        return riff + struct.pack("<I", 4 + len(chunks)) + wave_id + chunks

    # -----------------------------------------------------------------------

    def get_cases(self, extension):
        """Return the files of the reference with the given format."""
        cases = [(case, bytes.fromhex(case["content"])) for case in self.reference if case["format"] == extension]
        self.assertGreater(len(cases), 0)
        return cases

    # -----------------------------------------------------------------------

    def check_errors(self, extension, contents):
        """Check that the files can't be opened."""
        for content in contents:
            with self.assertRaises(AudioIOError):
                self.open_content(extension, content)

    # -----------------------------------------------------------------------

    def test_wav_float(self):
        fmt, data = self.create_float_chunks([0.5, -0.25, 1.5, -1.5, float("nan")])
        expected = pack([16384, -8192, 32767, -32767, 0], 2)
        for chunks in (fmt + data, self.WAV_CHUNK + fmt + self.WAV_CHUNK + data + self.WAV_CHUNK):
            audio = self.open_content("wav", self.create_wav(chunks))
            self.assertEqual(expected[:4], audio.read_frames(2))
            self.assertEqual(2, audio.tell())
            self.assertEqual(expected[4:6], audio.read_frames(1))
            self.assertEqual(3, audio.tell())
            audio.seek(1)
            self.assertEqual(expected[2:], audio.read_frames(4))
            audio.seek(5)
            self.assertEqual(b"", audio.read_frames(1))

    # -----------------------------------------------------------------------

    def test_wav_not_supported(self):
        fmt, data = self.create_float_chunks([0.5, -0.25])
        self.check_errors("wav", (
            self.create_wav(fmt + data, riff=b"RIFX"),
            self.create_wav(fmt + data, wave_id=b"AVI "),
            self.create_wav(fmt),
            self.create_wav(data),
            self.create_wav(fmt[:-2] + b"\x10\x00" + data),
            b"RIFF"))

    # -----------------------------------------------------------------------

    def test_aiff_chunks(self):
        # The chunk COMM is before the byte 38, and the chunk SSND is after it
        for case, content in self.get_cases("aiff"):
            comm = content[12:38]
            ssnd = content[38:]
            size = struct.unpack(">I", ssnd[4:8])[0]
            # The samples are after 4 other bytes
            offset = b"SSND" + struct.pack(">III", size + 4, 4, 0) + b"abcd" + ssnd[16:]
            for chunks in (self.AIFF_CHUNK + comm + self.AIFF_CHUNK + ssnd, ssnd + comm, comm + offset):
                audio = self.open_content("aiff", content[:12] + chunks)
                self.assertEqual(case["framerate"], audio.get_framerate())
                self.assertEqual(pack(case["samples"], case["width"]), audio.read())

    # -----------------------------------------------------------------------

    def test_aiff_not_supported(self):
        for case, content in self.get_cases("aiff"):
            self.check_errors("aiff", (
                b"",
                b"RIFF" + content[4:],
                content[:8] + b"8SVX" + content[12:],
                content[:38],
                content[:12] + content[38:],
                content[:26] + b"\x00\x0c" + content[28:]))

    # -----------------------------------------------------------------------

    def test_aifc_not_supported(self):
        for case, content in self.get_cases("aifc"):
            self.assertEqual(1, content.count(b"NONE"))
            self.check_errors("aifc", (content.replace(b"NONE", b"ima4"), ))

    # -----------------------------------------------------------------------

    def test_aiff_framerate(self):
        # The frame rate is a 80-bit extended precision number
        for framerate, expected in ((8000, "400bfa00000000000000"), (11025, "400cac44000000000000"),
                                    (44100, "400eac44000000000000"), (48000, "400ebb80000000000000")):
            audio = AudioPCM()
            audio.append_channel(Channel(framerate, 2, pack([1, 2, 3], 2)))
            filename = self.get_filename("framerate.aiff")
            audioopy.aio.save(filename, audio)
            with open(filename, "rb") as fp:
                content = fp.read()
            self.assertEqual(expected, content[28:38].hex())
            # The offset and the size of a block are 0
            self.assertEqual(b"SSND" + struct.pack(">III", 8 + 6, 0, 0), content[38:54])
            self.assertEqual(framerate, self.open_content("aiff", content).get_framerate())
        # The number zero has not the same representation as the other ones
        case, content = self.get_cases("aiff")[0]
        audio = self.open_content("aiff", content[:28] + b"\x00" * 10 + content[38:])
        self.assertEqual(0, audio.get_framerate())
        audioopy.aio.save(filename, audio)
        with open(filename, "rb") as fp:
            self.assertEqual(b"\x00" * 10 + b"SSND", fp.read()[28:42])

    # -----------------------------------------------------------------------

    def check_incomplete(self, extension, content, samples, nb_channels, data_width, width):
        """Check the reading of a file from which the last bytes are missing.

        :param data_width: (int) the sample width in the file
        :param width: (int) the sample width of the frames

        """
        filename = self.get_filename("incomplete." + extension)
        data_size = len(samples) * data_width
        for nb_bytes in range(1, data_size + 1):
            with open(filename, "wb") as fp:
                fp.write(content[:-nb_bytes])
            nb_frames = (data_size - nb_bytes) // (nb_channels * data_width)
            expected = samples[:nb_frames * nb_channels]
            channels = [expected[i::nb_channels] for i in range(nb_channels)]
            audio = audioopy.aio.open(filename)
            self.assertEqual(pack(expected, width), audio.read())
            # The end of the file is in the second part
            audio.rewind()
            frames = audio.read_frames(2)
            self.assertEqual(pack(expected, width), frames + audio.read_frames(100))
            # The channels have the same number of samples
            audio.rewind()
            self.assertEqual(channels, audio.read_samples(100))
            audio.extract_channels()
            self.assertEqual([pack(channel, width) for channel in channels],
                             [channel.get_frames() for channel in audio.get_channels()])
            audio.close()

    # -----------------------------------------------------------------------

    def get_content_without_padding(self, case):
        """Return the content of a file, without the byte added if the size of the samples is odd."""
        content = bytes.fromhex(case["content"])
        if case["format"] in ("aiff", "aifc") and len(case["samples"]) * case["width"] % 2 == 1:
            return content[:-1]
        return content

    # -----------------------------------------------------------------------

    def test_incomplete_files(self):
        # Only the frames with all their bytes are read. The number of frames of the header is still 7.
        for case in self.reference:
            self.check_incomplete(case["format"], self.get_content_without_padding(case), case["samples"],
                                  case["nchannels"], case["width"], case["width"])

    # -----------------------------------------------------------------------

    def test_incomplete_aifc_little_endian(self):
        for case, content in self.get_cases("aifc"):
            if case["width"] == 2:
                frames = pack(case["samples"], 2)
                content = content[:-len(frames)].replace(b"NONE", b"sowt") + frames
                self.check_incomplete("aifc", content, case["samples"], case["nchannels"], 2, 2)

    # -----------------------------------------------------------------------

    def test_incomplete_wav_float(self):
        values = [0., 1., -1., 0.5, -0.25, 0.]
        expected = [0, 32767, -32767, 16384, -8192, 0]
        fmt, data = self.create_float_chunks(values)
        self.check_incomplete("wav", self.create_wav(fmt + data), expected, 1, 4, 2)
        # The same samples, with 2 channels
        fmt = b"fmt " + struct.pack("<IHHIIHH", 16, 3, 2, 16000, 128000, 8, 32)
        self.check_incomplete("wav", self.create_wav(fmt + data), expected, 2, 4, 2)

    # -----------------------------------------------------------------------

    def test_incomplete_volume_and_save(self):
        # The last sample of the last channel is incomplete: 6 frames are read, and 6 frames are saved
        filename = self.get_filename("saved")
        for case in self.reference:
            if case["nchannels"] > 1:
                content = self.get_content_without_padding(case)[:-1]
                samples = case["samples"][:6 * case["nchannels"]]
                audio = self.open_content(case["format"], content)
                self.assertAlmostEqual(statistics.pstdev(samples, mu=0), audio.rms(), delta=0.01)
                for extension in self.WRITTEN_FORMATS:
                    audioopy.aio.save(filename + "." + extension, audio)
                    saved = audioopy.aio.open(filename + "." + extension)
                    self.assertEqual(6, saved.get_nframes())
                    self.assertEqual(pack(samples, case["width"]), saved.read())
                    saved.close()

    # -----------------------------------------------------------------------

    def test_no_channel(self):
        # The number of channels is 0 in the header
        case, content = self.get_cases("aiff")[0]
        audio = self.open_content("aiff", content[:20] + b"\x00\x00" + content[22:])
        self.assertEqual(b"", audio.read())
        with self.assertRaises(AudioDataError):
            audio.extract_channels()

    # -----------------------------------------------------------------------

    def test_au_annotation(self):
        # The size of the text between the header and the samples is free
        for case, content in self.get_cases("au"):
            data = content[struct.unpack(">I", content[4:8])[0]:]
            for size in (0, 1, 8):
                for data_size in (len(data), 0xFFFFFFFF):
                    header = content[:4] + struct.pack(">II", 24 + size, data_size) + content[12:24]
                    audio = self.open_content("au", header + b"a" * size + data)
                    self.assertEqual(7, audio.get_nframes())
                    self.assertEqual(pack(case["samples"], case["width"]), audio.read())

    # -----------------------------------------------------------------------

    def test_au_not_supported(self):
        for case, content in self.get_cases("au"):
            self.check_errors("au", (
                b"",
                b".sdn" + content[4:],
                content[:12] + struct.pack(">I", 6) + content[16:]))

# ---------------------------------------------------------------------------


class TestAioWriting(AioTestCase):
    """Compare the written files to the ones of the reference."""

    def save_channels(self, extension, position):
        """Save the channels, and compare the file to the one of the reference."""
        for case in self.reference:
            if case["format"] == extension:
                audio = AudioPCM()
                for i in range(case["nchannels"]):
                    frames = pack(case["samples"][i::case["nchannels"]], case["width"])
                    channel = Channel(case["framerate"], case["width"], frames)
                    channel.seek(position)
                    audio.append_channel(channel)
                filename = self.get_filename("output." + extension)
                audioopy.aio.save(filename, audio)
                self.compare_file(extension, filename, bytes.fromhex(case["content"]))

    # -----------------------------------------------------------------------

    def test_save_channels(self):
        for extension in self.WRITTEN_FORMATS:
            self.save_channels(extension, 0)

    # The saved file does not depend on the position in the channels

    def test_save_channels_position_wav(self):
        self.save_channels("wav", 2)

    def test_save_channels_position_aiff(self):
        self.save_channels("aiff", 2)

    def test_save_channels_position_au(self):
        self.save_channels("au", 2)

    # -----------------------------------------------------------------------

    def test_save_different_channels(self):
        # No file is created if the channels have not the same parameters
        others = ((":ERROR 2060:", Channel(16000, 4, pack([1, 2, 3], 4))),
                  (":ERROR 2061:", Channel(8000, 2, pack([1, 2, 3], 2))),
                  (":ERROR 2062:", Channel(16000, 2, pack([1, 2], 2))),
                  (":ERROR 2062:", Channel(16000, 2, pack([1, 2, 3, 4], 2))))
        for extension in self.WRITTEN_FORMATS:
            filename = self.get_filename("different." + extension)
            for message, other in others:
                audio = AudioPCM()
                audio.append_channel(Channel(16000, 2, pack([1, 2, 3], 2)))
                audio.append_channel(other)
                with self.assertRaises(MixChannelError) as context:
                    audioopy.aio.save(filename, audio)
                self.assertIn(message, str(context.exception))
                self.assertFalse(os.path.exists(filename))

    # -----------------------------------------------------------------------

    def test_save_any_format(self):
        # Each file is saved in each format
        nb_files = 0
        for source in self.reference:
            for target in self.reference:
                if target["format"] in self.WRITTEN_FORMATS and source["samples"] == target["samples"] \
                        and source["width"] == target["width"]:
                    audio = self.open_case(source)
                    audio.seek(3)
                    filename = self.get_filename("output." + target["format"])
                    audioopy.aio.save(filename, audio)
                    self.compare_file(target["format"], filename, bytes.fromhex(target["content"]))
                    nb_files += 1
        self.assertEqual(4 * 3 * 9, nb_files)

    # -----------------------------------------------------------------------

    def test_save_fragment(self):
        for case in self.reference:
            if case["format"] in self.WRITTEN_FORMATS:
                audio = self.open_case(case)
                audio.seek(2)
                frames = audio.read_frames(3)
                filename = self.get_filename("fragment." + case["format"])
                audioopy.aio.save_fragment(filename, audio, frames)
                fragment = audioopy.aio.open(filename)
                self._audios.append(fragment)
                self.assertEqual(3, fragment.get_nframes())
                expected = case["samples"][2 * case["nchannels"]:5 * case["nchannels"]]
                self.assertEqual(expected, unpack(fragment.read(), case["width"]))

    # -----------------------------------------------------------------------

    def test_save_audioframes(self):
        for case in self.reference:
            if case["format"] == "wav":
                frames = AudioFrames(pack(case["samples"], case["width"]), case["width"], case["nchannels"])
                filename = self.get_filename("frames.wav")
                frames.save(filename, case["framerate"])
                self.compare_file("wav", filename, bytes.fromhex(case["content"]))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
