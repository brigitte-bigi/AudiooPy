# -*- coding:utf-8 -*-
"""
:filename: tests.test_waveio.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the WaveIO class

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
import time
import wave
import unittest
import unittest.mock as mock

from audioopy.aio import WaveIO
from audioopy.aio.waveio import _FloatWavFile
from audioopy.channel import Channel


# ---------------------------------------------------------------------------
# Helper: build a float32 or float64 WAV file in memory
# ---------------------------------------------------------------------------

def _make_float_wav(samples, framerate=16000, bits=32):
    nchannels = 1
    sampwidth = bits // 8
    fmt_char = 'f' if bits == 32 else 'd'
    raw = struct.pack('<%d%s' % (len(samples), fmt_char), *samples)
    fmt = struct.pack('<HHIIHH',
                     3, nchannels, framerate,
                     framerate * nchannels * sampwidth,
                     nchannels * sampwidth, bits)
    fmt_chunk = b'fmt ' + struct.pack('<I', len(fmt)) + fmt
    data_chunk = b'data' + struct.pack('<I', len(raw)) + raw
    body = b'WAVE' + fmt_chunk + data_chunk
    return b'RIFF' + struct.pack('<I', len(body)) + body


def _write_float_wav(samples, framerate=16000, bits=32):
    data = _make_float_wav(samples, framerate, bits)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        f.write(data)
        return f.name

# ---------------------------------------------------------------------------


class TestWaveIO(unittest.TestCase):

    def test_init(self):
        pass

    def test_open(self):
        """Test WaveIO open an audio."""

        # mock an empty channel
        mock_wave_open = mock.MagicMock()
        mock_wave_open.getnchannels.return_value = 2
        mock_wave_open.getsampwidth.return_value = 2
        mock_wave_open.getframerate.return_value = 48000
        mock_wave_open.getnframes.return_value = 1000

        with mock.patch('wave.open', return_value=mock_wave_open):
            wave_io = WaveIO()
            wave_io.open("valid_audio.wav")

            self.assertEqual(wave_io.get_nchannels(), 2)
            self.assertEqual(wave_io.get_sampwidth(), 2)
            self.assertEqual(wave_io.get_framerate(), 48000)
            self.assertEqual(wave_io.get_nframes(), 1000)

        # add frames to the channel
        mock_wave_open.readframes.return_value = b'\x00\x01\x02\x03' * 500
        with mock.patch('wave.open', return_value=mock_wave_open):
            wave_io = WaveIO()
            wave_io.open("valid_audio.wav")
            channel_index = wave_io.extract_channel(0)

            self.assertEqual(channel_index, 0)
            self.assertIsInstance(wave_io.get_channel(0), Channel)

        # non-existing audio file
        wave_io = WaveIO()
        with self.assertRaises(FileNotFoundError):
            wave_io.open("missing_audio.wav")

    def test_save(self):
        """Test WaveIO save an audio."""

        # One channel -- mono
        mock_channel = mock.MagicMock()
        mock_channel.get_sampwidth.return_value = 2
        mock_channel.get_framerate.return_value = 48000
        mock_channel.get_nframes.return_value = 1000
        mock_channel.get_frames.return_value = b'\x00\x01' * 1000

        wave_io = WaveIO()
        wave_io.append_channel(mock_channel)

        with mock.patch('wave.Wave_write') as mock_wave_write:
            wave_io.save("output.wav")
            mock_wave_write.assert_called_once_with("output.wav")

        # Two channels -- stereo
        mock_channel2 = mock.MagicMock()
        mock_channel2.get_sampwidth.return_value = 2
        mock_channel2.get_framerate.return_value = 48000
        mock_channel2.get_nframes.return_value = 1000
        mock_channel2.get_frames.return_value = b'\x02\x03' * 1000

        wave_io = WaveIO()
        wave_io.append_channel(mock_channel)
        wave_io.append_channel(mock_channel2)

        with mock.patch('wave.Wave_write') as mock_wave_write:
            wave_io.save("output.wav")
            mock_wave_write.assert_called_once_with("output.wav")

    def test_save_fragment(self):
        """Test WaveIO save fragment of an audio."""
        wave_io = WaveIO()
        wave_io._audio_fp = mock.MagicMock()
        wave_io._audio_fp.getnchannels.return_value = 1
        wave_io._audio_fp.getsampwidth.return_value = 2
        wave_io._audio_fp.getframerate.return_value = 48000

        # a few frames only
        frames = b'\x00\x01' * 1000
        with mock.patch('wave.open', mock.mock_open()) as mocked_wave_open:
            try:
                wave_io.save_fragment("output.wav", frames)
            except Exception as e:
                self.fail(f"save_fragment raised an exception {e}")
        frames = b'\x00\x01' * (10**7)  # Large frame data

        # large amount of frames
        with mock.patch('wave.open', mock.mock_open()) as mocked_wave_open:
            start_time = time.time()
            wave_io.save_fragment("output.wav", frames)
            end_time = time.time()
            # Ensure it completes within 5 seconds
            self.assertLess(end_time - start_time, 5)

        # invalid frames
        frames = "not bytes"
        with self.assertRaises(TypeError):
            wave_io.save_fragment("output.wav", frames)

# ---------------------------------------------------------------------------


class TestFloatWavFile(unittest.TestCase):

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            _FloatWavFile("no_such_file.wav")

    def test_invalid_format_tag(self):
        # PCM (format tag 1) should be rejected by _FloatWavFile
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            fmt = struct.pack('<HHIIHH', 1, 1, 16000, 32000, 2, 16)
            fmt_chunk = b'fmt ' + struct.pack('<I', len(fmt)) + fmt
            raw = b'\x00' * 8
            data_chunk = b'data' + struct.pack('<I', len(raw)) + raw
            body = b'WAVE' + fmt_chunk + data_chunk
            f.write(b'RIFF' + struct.pack('<I', len(body)) + body)
            path = f.name
        try:
            with self.assertRaises(OSError):
                _FloatWavFile(path)
        finally:
            os.unlink(path)

    def test_properties_float32(self):
        path = _write_float_wav([0.0, 0.5, -0.5], framerate=16000, bits=32)
        try:
            f = _FloatWavFile(path)
            self.assertEqual(f.getnchannels(), 1)
            self.assertEqual(f.getsampwidth(), 2)   # always int16 out
            self.assertEqual(f.getframerate(), 16000)
            self.assertEqual(f.getnframes(), 3)
            f.close()
        finally:
            os.unlink(path)

    def test_readframes_float32(self):
        floats = [0.0, 0.5, 1.0, -1.0, -0.5, 0.25]
        path = _write_float_wav(floats, framerate=16000, bits=32)
        try:
            f = _FloatWavFile(path)
            data = f.readframes(len(floats))
            f.close()
            ints = struct.unpack('<%dh' % len(floats), data)
            expected = [int(round(v * 32767.0)) for v in floats]
            self.assertEqual(list(ints), expected)
        finally:
            os.unlink(path)

    def test_readframes_float64(self):
        floats = [0.0, 0.5, -0.5, 1.0, -1.0]
        path = _write_float_wav(floats, framerate=44100, bits=64)
        try:
            f = _FloatWavFile(path)
            self.assertEqual(f.getframerate(), 44100)
            data = f.readframes(len(floats))
            f.close()
            ints = struct.unpack('<%dh' % len(floats), data)
            expected = [int(round(v * 32767.0)) for v in floats]
            self.assertEqual(list(ints), expected)
        finally:
            os.unlink(path)

    def test_nan_inf_clamping(self):
        floats = [float('inf'), float('-inf'), float('nan'), 0.5]
        path = _write_float_wav(floats, bits=32)
        try:
            f = _FloatWavFile(path)
            data = f.readframes(4)
            f.close()
            ints = struct.unpack('<4h', data)
            self.assertEqual(ints[0], 32767)                    # +inf → +1.0
            self.assertEqual(ints[1], -32767)                   # -inf → -1.0
            self.assertEqual(ints[2], 0)                        # NaN  → 0
            self.assertEqual(ints[3], int(round(0.5 * 32767)))
        finally:
            os.unlink(path)

    def test_tell_setpos_rewind(self):
        path = _write_float_wav([0.1, 0.2, 0.3, 0.4, 0.5], bits=32)
        try:
            f = _FloatWavFile(path)
            self.assertEqual(f.tell(), 0)
            f.readframes(2)
            self.assertEqual(f.tell(), 2)
            f.setpos(4)
            self.assertEqual(f.tell(), 4)
            f.rewind()
            self.assertEqual(f.tell(), 0)
            f.close()
        finally:
            os.unlink(path)

    def test_setpos_out_of_range(self):
        path = _write_float_wav([0.1, 0.2, 0.3], bits=32)
        try:
            f = _FloatWavFile(path)
            with self.assertRaises(OSError):
                f.setpos(-1)
            with self.assertRaises(OSError):
                f.setpos(100)
            f.close()
        finally:
            os.unlink(path)

    def test_readframes_past_end(self):
        path = _write_float_wav([0.1, 0.2], bits=32)
        try:
            f = _FloatWavFile(path)
            f.readframes(2)
            self.assertEqual(f.readframes(10), b'')
            f.close()
        finally:
            os.unlink(path)

    def test_waveio_fallback_on_float_wav(self):
        """WaveIO.open() must fall back to _FloatWavFile for float32 WAV."""
        floats = [0.0, 0.5, -0.5, 1.0]
        path = _write_float_wav(floats, framerate=22050, bits=32)
        try:
            w = WaveIO()
            w.open(path)
            self.assertIsInstance(w._audio_fp, _FloatWavFile)
            self.assertEqual(w.get_framerate(), 22050)
            self.assertEqual(w.get_sampwidth(), 2)
            self.assertEqual(w.get_nframes(), len(floats))
            w.close()
        finally:
            os.unlink(path)