# -*- coding:utf-8 -*-
"""
:filename: tests.test_sphereio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the NIST SPHERE audio files with the ones of sox, sndfile and audioop.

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
import tempfile
import unittest
import wave

import audioopy.aio
from audioopy.aio.sphereio import SphereIO
from audioopy.aio.waveio import WaveIO
from audioopy.audioopyexc import AudioIOError

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "sphereioreference.json")

# ---------------------------------------------------------------------------


class TestSphereIO(unittest.TestCase):
    """The files were created with sox and sndfile-convert, and decoded with audioop."""

    FORMATS = {1: "b", 2: "h", 4: "i"}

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

    def pack(self, case, samples):
        """Return the frames of the samples, with the sample width of the case."""
        return struct.pack("<%d%s" % (len(samples), self.FORMATS[case["sampwidth"]]), *samples)

    # -----------------------------------------------------------------------

    def open_audio(self, filename):
        """Open an audio file which will be closed at the end of the test."""
        audio = audioopy.aio.open(filename)
        self._audios.append(audio)
        return audio

    # -----------------------------------------------------------------------

    def open_content(self, content, extension="sph"):
        """Write the content in a file and open it."""
        filename = os.path.join(self._directory.name, "input{:d}.{:s}".format(len(self._audios), extension))
        with open(filename, "wb") as fp:
            fp.write(content)
        return self.open_audio(filename)

    # -----------------------------------------------------------------------

    def open_case(self, case):
        """Open a file of the reference."""
        return self.open_content(bytes.fromhex(case["content"]))

    # -----------------------------------------------------------------------

    def find_case(self, coding, bits, endian=""):
        """Return a stereo file of the reference, created with sox."""
        for case in self.reference:
            if case["tool"] == "sox" and case["nchannels"] == 2:
                if (case["coding"], case["bits"], case["endian"]) == (coding, bits, endian):
                    return case
        self.fail("No such file in the reference")

    # -----------------------------------------------------------------------

    @staticmethod
    def change_header(case, old, new, size=1024):
        """Return the content of the case in which the header is changed."""
        content = bytes.fromhex(case["content"])
        header = content[:1024].rstrip(b" \x00\n")
        assert header.count(old) == 1
        header = header.replace(old, new).replace(b"   1024\n", b"%7d\n" % size)
        return header + b"\n" + b" " * (size - len(header) - 1) + content[1024:]

    # -----------------------------------------------------------------------

    def test_parameters(self):
        for case in self.reference:
            audio = self.open_case(case)
            self.assertIsInstance(audio, SphereIO)
            self.assertEqual(case["sampwidth"], audio.get_sampwidth())
            self.assertEqual(case["nchannels"], audio.get_nchannels())
            self.assertEqual(case["framerate"], audio.get_framerate())
            self.assertEqual(case["nframes"], audio.get_nframes())

    # -----------------------------------------------------------------------

    def test_read_frames(self):
        for case in self.reference:
            audio = self.open_case(case)
            expected = self.pack(case, case["samples"])
            position = 4 * case["nchannels"] * case["sampwidth"]
            self.assertEqual(expected[:position], audio.read_frames(4))
            self.assertEqual(4, audio.tell())
            self.assertEqual(expected[position:], audio.read_frames(100))
            self.assertEqual(case["nframes"], audio.tell())
            self.assertEqual(b"", audio.read_frames(1))
            audio.seek(4)
            self.assertEqual(expected[position:], audio.read_frames(100))
            audio.rewind()
            self.assertEqual(expected, audio.read())

    # -----------------------------------------------------------------------

    def test_read_one_by_one(self):
        for case in self.reference:
            audio = self.open_case(case)
            frames = [audio.read_frames(1) for i in range(case["nframes"])]
            self.assertEqual(self.pack(case, case["samples"]), b"".join(frames))
            self.assertEqual(b"", audio.read_frames(1))

    # -----------------------------------------------------------------------

    def test_seek_out_of_range(self):
        # The last valid position is the end of the file
        for case in self.reference:
            audio = self.open_case(case)
            audio.seek(case["nframes"])
            self.assertEqual(b"", audio.read_frames(1))
            audio.seek(2)
            for position in (-1, case["nframes"] + 1):
                with self.assertRaises(Exception) as context:
                    audio.seek(position)
                self.assertIn("not in range", str(context.exception))
                self.assertEqual(2, audio.tell())

    # -----------------------------------------------------------------------

    def test_incomplete_files(self):
        # Only the frames with all their bytes are read
        for case in self.reference:
            filename = os.path.join(self._directory.name, "incomplete.sph")
            content = bytes.fromhex(case["content"])
            data_size = len(case["samples"]) * case["bits"] // 8
            frame_size = case["nchannels"] * case["bits"] // 8
            for nb_bytes in range(1, data_size + 1):
                with open(filename, "wb") as fp:
                    fp.write(content[:-nb_bytes])
                nb_frames = (data_size - nb_bytes) // frame_size
                audio = audioopy.aio.open(filename)
                self.assertEqual(self.pack(case, case["samples"][:nb_frames * case["nchannels"]]), audio.read())
                audio.close()

    # -----------------------------------------------------------------------

    def test_extract_channels(self):
        for case in self.reference:
            audio = self.open_case(case)
            audio.extract_channels()
            for i in range(case["nchannels"]):
                samples = case["samples"][i::case["nchannels"]]
                self.assertEqual(self.pack(case, samples), audio[i].get_frames())

    # -----------------------------------------------------------------------

    def test_extensions(self):
        case = self.find_case("pcm", 16, "little")
        for extension in ("sph", "SPH", "nist"):
            audio = self.open_content(bytes.fromhex(case["content"]), extension)
            self.assertEqual(self.pack(case, case["samples"]), audio.read())
            self.assertIn("." + extension.lower(), audioopy.aio.extensions)

    # -----------------------------------------------------------------------

    def test_other_headers(self):
        case = self.find_case("pcm", 16, "big")
        expected = self.pack(case, case["samples"])
        # The coding is pcm and the number of samples is the one of the file if they are missing
        for old in (b"sample_coding -s3 pcm\n", b"sample_count -i 12\n"):
            audio = self.open_content(self.change_header(case, old, b""))
            self.assertEqual(12, audio.get_nframes())
            self.assertEqual(expected, audio.read())
        # The other name of the u-law coding
        ulaw = self.find_case("ulaw", 8)
        audio = self.open_content(self.change_header(ulaw, b"-s4 ulaw", b"-s6 mu-law"))
        self.assertEqual(self.pack(ulaw, ulaw["samples"]), audio.read())
        # A larger header, with a comment and a text with spaces
        text = b"; sample_rate -i 1\nspeaker_id -s9 John  Doe\nsample_rate -i 16000\n"
        audio = self.open_content(self.change_header(case, b"sample_rate -i 16000\n", text, 2048))
        self.assertEqual(16000, audio.get_framerate())
        self.assertEqual(expected, audio.read())
        # The frame rate can be a real number
        audio = self.open_content(self.change_header(case, b"sample_rate -i 16000", b"sample_rate -r 16000.0"))
        self.assertEqual(16000, audio.get_framerate())

    # -----------------------------------------------------------------------

    def test_sample_count(self):
        # The number of samples is the one of the header, or the one of the file if it is missing
        for case in self.reference:
            if case["tool"] == "sox":
                field = b"sample_count -i %d\n" % case["nframes"]
                audio = self.open_content(self.change_header(case, field, b""))
                self.assertEqual(case["nframes"], audio.get_nframes())
                audio = self.open_content(self.change_header(case, field, b"sample_count -i 5\n"))
                self.assertEqual(5, audio.get_nframes())
                self.assertEqual(self.pack(case, case["samples"][:5 * case["nchannels"]]), audio.read())

    # -----------------------------------------------------------------------

    def test_byte_order_of_all_bytes(self):
        # The order can be given for each byte of the sample
        for bits, little, big in ((24, b"-s3 012", b"-s3 210"), (32, b"-s4 0123", b"-s4 3210")):
            for endian, old, new in (("little", b"-s2 01", little), ("big", b"-s2 10", big)):
                case = self.find_case("pcm", bits, endian)
                audio = self.open_content(self.change_header(case, old, new))
                self.assertEqual(self.pack(case, case["samples"]), audio.read())

    # -----------------------------------------------------------------------

    def test_not_supported(self):
        case = self.find_case("pcm", 16, "little")
        changes = (
            (b"-s3 pcm", b"-s26 pcm,embedded-shorten-v2.00"),
            (b"-s3 pcm", b"-s7 unknown"),
            (b"sample_n_bytes -i 2", b"sample_n_bytes -i 5"),
            (b"sample_n_bytes -i 2", b"sample_n_bytes -i two"),
            (b"sample_byte_format -s2 01\n", b""),
            (b"sample_rate -i 16000\n", b""),
            (b"channel_count -i 2", b"channel_count -i 0"),
            (b"NIST_1A", b"NIST_2B"),
            (b"end_head", b"")
        )
        for old, new in changes:
            with self.assertRaises(AudioIOError):
                self.open_content(self.change_header(case, old, new))
        for content in (b"", b"NIST_1A\n", b"NIST_1A\n   abcd\n"):
            with self.assertRaises(AudioIOError):
                self.open_content(content)

    # -----------------------------------------------------------------------

    def test_wav_extension(self):
        # The extension of some SPHERE files is the one of the WAV files
        for case in self.reference:
            expected = self.pack(case, case["samples"])
            for extension in ("wav", "WAV"):
                audio = self.open_content(bytes.fromhex(case["content"]), extension)
                self.assertIsInstance(audio, WaveIO)
                self.assertEqual(case["sampwidth"], audio.get_sampwidth())
                self.assertEqual(case["nchannels"], audio.get_nchannels())
                self.assertEqual(case["framerate"], audio.get_framerate())
                self.assertEqual(case["nframes"], audio.get_nframes())
                self.assertEqual(expected, audio.read())

    # -----------------------------------------------------------------------

    def test_wav_extension_save(self):
        # The saved file is a real WAV one, even if it replaces the opened one
        for case in self.reference:
            filename = os.path.join(self._directory.name, "replaced.wav")
            with open(filename, "wb") as fp:
                fp.write(bytes.fromhex(case["content"]))
            audio = self.open_audio(filename)
            audioopy.aio.save(filename, audio)
            with wave.open(filename, "rb") as fp:
                self.assertEqual(case["sampwidth"], fp.getsampwidth())
                self.assertEqual(case["nframes"], fp.getnframes())
            self.assertEqual(self.pack(case, case["samples"]), self.open_audio(filename).read())

    # -----------------------------------------------------------------------

    def test_wav_extension_not_supported(self):
        # The error is the one of the SPHERE files
        case = self.find_case("pcm", 16, "little")
        content = self.change_header(case, b"-s3 pcm", b"-s26 pcm,embedded-shorten-v2.00")
        with self.assertRaises(AudioIOError) as context:
            self.open_content(content, "wav")
        self.assertIn("embedded-shorten", str(context.exception))

    # -----------------------------------------------------------------------

    def test_save(self):
        # The samples can be saved in the other formats
        for case in self.reference:
            for extension in ("wav", "aiff", "au"):
                filename = os.path.join(self._directory.name, "output." + extension)
                audioopy.aio.save(filename, self.open_case(case))
                saved = self.open_audio(filename)
                self.assertEqual(case["sampwidth"], saved.get_sampwidth())
                self.assertEqual(self.pack(case, case["samples"]), saved.read())

    # -----------------------------------------------------------------------

    def test_save_sphere(self):
        # The SPHERE files can only be read: no file is created
        audio = self.open_case(self.reference[0])
        filename = os.path.join(self._directory.name, "output.sph")
        with self.assertRaises(NotImplementedError):
            audioopy.aio.save(filename, audio)
        with self.assertRaises(NotImplementedError):
            audioopy.aio.save_fragment(filename, audio, b"\x00\x00")
        self.assertFalse(os.path.exists(filename))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
