# -*- coding:utf-8 -*-
"""
:filename: tests.test_aiolaw_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the u-law and A-law audio files with the ones of afconvert and audioop.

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

import audioopy.aio
from audioopy.audioopyexc import AudioIOError

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "aiolawreference.json")

# ---------------------------------------------------------------------------


class TestAioLaw(unittest.TestCase):
    """The files were created with afconvert of macOS, and decoded with audioop."""

    # The format tags of the WAV files
    TAGS = {"alaw": 6, "ulaw": 7}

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

    @staticmethod
    def pack(samples):
        """Return the 16-bit frames of the samples."""
        return struct.pack("<%dh" % len(samples), *samples)

    # -----------------------------------------------------------------------

    def open_audio(self, filename):
        """Open an audio file which will be closed at the end of the test."""
        audio = audioopy.aio.open(filename)
        self._audios.append(audio)
        return audio

    # -----------------------------------------------------------------------

    def open_content(self, extension, content):
        """Write the content in a file and open it."""
        filename = os.path.join(self._directory.name, "input{:d}.{:s}".format(len(self._audios), extension))
        with open(filename, "wb") as fp:
            fp.write(content)
        return self.open_audio(filename)

    # -----------------------------------------------------------------------

    def open_case(self, case):
        """Open a file of the reference."""
        return self.open_content(case["format"], bytes.fromhex(case["content"]))

    # -----------------------------------------------------------------------

    def test_parameters(self):
        # The sample width is the one of the decoded samples
        for case in self.reference:
            audio = self.open_case(case)
            self.assertEqual(2, audio.get_sampwidth())
            self.assertEqual(case["nchannels"], audio.get_nchannels())
            self.assertEqual(case["framerate"], audio.get_framerate())
            self.assertEqual(case["nframes"], audio.get_nframes())

    # -----------------------------------------------------------------------

    def test_read_frames(self):
        for case in self.reference:
            audio = self.open_case(case)
            expected = self.pack(case["samples"])
            position = 4 * case["nchannels"] * 2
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
            self.assertEqual(self.pack(case["samples"]), b"".join(frames))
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
            filename = os.path.join(self._directory.name, "incomplete." + case["format"])
            content = bytes.fromhex(case["content"])
            data_size = len(case["samples"])
            frame_size = case["nchannels"]
            for nb_bytes in range(1, data_size + 1):
                with open(filename, "wb") as fp:
                    fp.write(content[:-nb_bytes])
                nb_frames = (data_size - nb_bytes) // frame_size
                audio = audioopy.aio.open(filename)
                self.assertEqual(self.pack(case["samples"][:nb_frames * case["nchannels"]]), audio.read())
                audio.close()

    # -----------------------------------------------------------------------

    def test_extract_channels(self):
        for case in self.reference:
            audio = self.open_case(case)
            audio.extract_channels()
            for i in range(case["nchannels"]):
                self.assertEqual(self.pack(case["samples"][i::case["nchannels"]]), audio[i].get_frames())

    # -----------------------------------------------------------------------

    def test_wav_other_headers(self):
        # The format can have an empty extension, or be in the extension
        for case in self.reference:
            if case["format"] == "wav":
                content = bytes.fromhex(case["content"])
                tag = self.TAGS[case["law"]]
                parameters = content[22:36]
                data = content[-case["nframes"] * case["nchannels"]:]
                extension = struct.pack("<HHIH", 22, 8, 0, tag)
                extension += b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71"
                for fmt in (struct.pack("<H", tag) + parameters + b"\x00\x00",
                            struct.pack("<H", 0xFFFE) + parameters + extension):
                    body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt
                    body += b"fact" + struct.pack("<II", 4, case["nframes"])
                    body += b"data" + struct.pack("<I", len(data)) + data
                    audio = self.open_content("wav", b"RIFF" + struct.pack("<I", len(body)) + body)
                    self.assertEqual((2, case["nframes"]), (audio.get_sampwidth(), audio.get_nframes()))
                    self.assertEqual(self.pack(case["samples"]), audio.read())

    # -----------------------------------------------------------------------

    def test_wav_not_supported(self):
        # The u-law and A-law codes are 8-bit ones
        for tag in self.TAGS.values():
            fmt = struct.pack("<HHIIHH", tag, 1, 16000, 32000, 2, 16)
            body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", 4) + b"abcd"
            with self.assertRaises(AudioIOError):
                self.open_content("wav", b"RIFF" + struct.pack("<I", len(body)) + body)

    # -----------------------------------------------------------------------

    def test_au_unknown_size(self):
        for case in self.reference:
            if case["format"] == "au":
                content = bytes.fromhex(case["content"])
                audio = self.open_content("au", content[:8] + b"\xff\xff\xff\xff" + content[12:])
                self.assertEqual(case["nframes"], audio.get_nframes())
                self.assertEqual(self.pack(case["samples"]), audio.read())

    # -----------------------------------------------------------------------

    def test_save(self):
        # The saved file is a 16-bit PCM one: the samples are the same, but not the format
        for case in self.reference:
            for extension in ("wav", "aiff", "au"):
                filename = os.path.join(self._directory.name, "output." + extension)
                audioopy.aio.save(filename, self.open_case(case))
                saved = self.open_audio(filename)
                self.assertEqual(2, saved.get_sampwidth())
                self.assertEqual(self.pack(case["samples"]), saved.read())
                with open(filename, "rb") as fp:
                    content = fp.read()
                if extension == "wav":
                    self.assertEqual(1, struct.unpack("<H", content[20:22])[0])
                if extension == "au":
                    self.assertEqual(3, struct.unpack(">I", content[12:16])[0])

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
