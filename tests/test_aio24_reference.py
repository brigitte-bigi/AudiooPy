# -*- coding:utf-8 -*-
"""
:filename: tests.test_aio24_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the 24-bit audio files with the ones of wave, aifc and audioop.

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
from audioopy.audioconvert import AudioConverter

TESTS = os.path.dirname(os.path.abspath(__file__))
REFERENCE = os.path.join(TESTS, "samples", "aio24reference.json")

# ---------------------------------------------------------------------------


class TestAio24Bits(unittest.TestCase):
    """The 24-bit files are created with wave, aifc and sunau, and converted to 32 bits with audioop."""

    EXTENSIONS = {"wav": "wav", "wav_extensible": "wav", "aiff": "aiff", "aifc": "aifc", "au": "au"}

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
        """Return the 32-bit frames of the samples."""
        return struct.pack("<%di" % len(samples), *samples)

    # -----------------------------------------------------------------------

    def open_audio(self, filename):
        """Open an audio file which will be closed at the end of the test."""
        audio = audioopy.aio.open(filename)
        self._audios.append(audio)
        return audio

    # -----------------------------------------------------------------------

    def open_case(self, case):
        """Open a file of the reference."""
        name = "input{:d}.{:s}".format(len(self._audios), self.EXTENSIONS[case["format"]])
        filename = os.path.join(self._directory.name, name)
        with open(filename, "wb") as fp:
            fp.write(bytes.fromhex(case["content"]))
        return self.open_audio(filename)

    # -----------------------------------------------------------------------

    def test_convert(self):
        frames = b"\x01\x02\x03\xff\xff\xff\x00\x00\x80"
        self.assertEqual(self.pack([0x03020100, -256, -2 ** 31]), AudioConverter.frames24to32(frames))
        self.assertEqual(b"", AudioConverter.frames24to32(b""))
        # The bytes of an incomplete sample are ignored
        self.assertEqual(self.pack([0x03020100]), AudioConverter.frames24to32(frames[:5]))

    # -----------------------------------------------------------------------

    def test_parameters(self):
        # The sample width is the one of the converted samples
        for case in self.reference:
            audio = self.open_case(case)
            self.assertEqual(4, audio.get_sampwidth())
            self.assertEqual(case["nchannels"], audio.get_nchannels())
            self.assertEqual(case["framerate"], audio.get_framerate())
            self.assertEqual(case["nframes"], audio.get_nframes())

    # -----------------------------------------------------------------------

    def test_read_frames(self):
        for case in self.reference:
            audio = self.open_case(case)
            expected = self.pack(case["samples"])
            position = 2 * case["nchannels"] * 4
            self.assertEqual(expected[:position], audio.read_frames(2))
            self.assertEqual(2, audio.tell())
            self.assertEqual(expected[position:], audio.read_frames(100))
            self.assertEqual(case["nframes"], audio.tell())
            self.assertEqual(b"", audio.read_frames(1))
            audio.seek(2)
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

    def test_incomplete_files(self):
        # Only the frames with all their bytes are read
        for case in self.reference:
            filename = os.path.join(self._directory.name, "incomplete." + self.EXTENSIONS[case["format"]])
            content = bytes.fromhex(case["content"])
            data_size = len(case["samples"]) * 3
            if case["format"] in ("aiff", "aifc") and data_size % 2 == 1:
                # A byte is added after the samples because their size is odd
                content = content[:-1]
            frame_size = case["nchannels"] * 3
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

    def test_aifc_little_endian(self):
        for case in self.reference:
            if case["format"] == "aifc":
                size = 3 * len(case["samples"])
                content = bytes.fromhex(case["content"])
                # The chunk of the samples is padded if its size is odd
                begin = content.index(b"SSND") + 16
                samples = b"".join((sample // 256).to_bytes(3, "little", signed=True) for sample in case["samples"])
                content = content[:begin].replace(b"NONE", b"sowt") + samples + content[begin + size:]
                audio = self.open_case(dict(case, content=content.hex()))
                self.assertEqual(self.pack(case["samples"]), audio.read())

    # -----------------------------------------------------------------------

    def test_save(self):
        # The saved file is a 32-bit one: the samples are the same, but not the format
        for case in self.reference:
            for extension in ("wav", "aiff", "au"):
                filename = os.path.join(self._directory.name, "output." + extension)
                audioopy.aio.save(filename, self.open_case(case))
                saved = self.open_audio(filename)
                self.assertEqual(4, saved.get_sampwidth())
                self.assertEqual(self.pack(case["samples"]), saved.read())
                if extension == "wav":
                    with wave.open(filename, "rb") as fp:
                        self.assertEqual(4, fp.getsampwidth())

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
