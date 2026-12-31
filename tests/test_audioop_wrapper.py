# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioop_wrapper.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Tests for the audioopy.audioop compatibility wrapper.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024-2026 Brigitte Bigi, CNRS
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

import struct
import unittest

import audioopy.audioop as audioop
from audioopy.audioframes import AudioFrames


def pack16(*samples):
    return struct.pack('<%dh' % len(samples), *samples)


def pack8(*samples):
    return bytes(samples)


# Eight 16-bit mono samples: 1..8
F16 = pack16(1, 2, 3, 4, 5, 6, 7, 8)
# Eight 8-bit mono samples: 1..8
F8 = pack8(1, 2, 3, 4, 5, 6, 7, 8)
# Four 32-bit mono samples
F32 = struct.pack('<4i', 100, 200, 300, 400)
# Eight 16-bit stereo samples (4 frames × 2 channels)
F16_STEREO = pack16(100, 200, 300, 400, 500, 600, 700, 800)
# Silence
SILENCE_16 = pack16(0, 0, 0, 0)
# Oscillating signal for peak-to-peak tests
F16_OSC = pack16(0, 100, 0, -100, 0, 100, 0, -100)


# ---------------------------------------------------------------------------

class TestAudiopWrapperModule(unittest.TestCase):
    """Smoke tests — verify the module is importable and exposes error."""

    def test_import(self):
        import audioopy.audioop  # noqa

    def test_error_is_exception(self):
        self.assertTrue(issubclass(audioop.error, Exception))

    def test_all_functions_present(self):
        expected = [
            "add", "adpcm2lin", "alaw2lin", "avg", "avgpp", "bias",
            "byteswap", "cross", "findfactor", "findfit", "findmax",
            "getsample", "lin2adpcm", "lin2alaw", "lin2lin", "lin2ulaw",
            "max", "maxpp", "minmax", "mul", "ratecv", "reverse",
            "rms", "tomono", "tostereo", "ulaw2lin",
        ]
        for name in expected:
            self.assertTrue(callable(getattr(audioop, name, None)), name)


# ---------------------------------------------------------------------------

class TestAudiopScalarFunctions(unittest.TestCase):
    """Functions that return a scalar value."""

    def test_avg_returns_int(self):
        result = audioop.avg(F16, 2)
        self.assertIsInstance(result, int)
        self.assertEqual(result, int(AudioFrames(F16, 2).avg()))

    def test_avg_empty(self):
        self.assertEqual(audioop.avg(b"", 2), 0)

    def test_rms_returns_int(self):
        result = audioop.rms(F16, 2)
        self.assertIsInstance(result, int)
        self.assertEqual(result, int(AudioFrames(F16, 2).rms()))

    def test_rms_silence(self):
        self.assertEqual(audioop.rms(SILENCE_16, 2), 0)

    def test_max_16bit(self):
        self.assertEqual(audioop.max(F16, 2), 8)

    def test_max_8bit(self):
        self.assertEqual(audioop.max(F8, 1), 8)

    def test_minmax(self):
        lo, hi = audioop.minmax(F16, 2)
        self.assertEqual(lo, 1)
        self.assertEqual(hi, 8)

    def test_minmax_empty(self):
        self.assertEqual(audioop.minmax(b"", 2), (2147483647, -2147483648))

    def test_cross_oscillating(self):
        result = audioop.cross(F16_OSC, 2)
        self.assertIsInstance(result, int)
        self.assertGreater(result, 0)

    def test_getsample(self):
        self.assertEqual(audioop.getsample(F16, 2, 0), 1)
        self.assertEqual(audioop.getsample(F16, 2, 7), 8)

    def test_avgpp_flat(self):
        self.assertEqual(audioop.avgpp(SILENCE_16, 2), 0)

    def test_avgpp_oscillating(self):
        result = audioop.avgpp(F16_OSC, 2)
        self.assertIsInstance(result, int)
        self.assertGreater(result, 0)

    def test_maxpp_oscillating(self):
        result = audioop.maxpp(F16_OSC, 2)
        self.assertIsInstance(result, int)
        self.assertGreater(result, 0)

    def test_findfactor(self):
        ref = pack16(1, 2, 3, 4, 5, 6, 7, 8)
        doubled = pack16(2, 4, 6, 8, 10, 12, 14, 16)
        factor = audioop.findfactor(doubled, ref, 2)
        self.assertAlmostEqual(factor, 2.0, places=5)

    def test_findfit(self):
        needle = pack16(3, 4, 5)
        haystack = pack16(1, 2, 3, 4, 5, 6, 7)
        offset, factor = audioop.findfit(haystack, needle)
        self.assertIsInstance(offset, int)
        self.assertEqual(offset, 2)
        self.assertAlmostEqual(factor, 1.0, places=5)

    def test_findmax(self):
        # Max energy is in the high-value region
        fragment = pack16(1, 1, 1, 100, 200, 100, 1, 1)
        offset = audioop.findmax(fragment, 3)
        self.assertIsInstance(offset, int)
        self.assertEqual(offset, 3)


# ---------------------------------------------------------------------------

class TestAudiopBytesFunctions(unittest.TestCase):
    """Functions that return bytes."""

    def test_add(self):
        a = pack16(1, 2, 3, 4)
        b = pack16(10, 20, 30, 40)
        result = audioop.add(a, b, 2)
        self.assertIsInstance(result, bytes)
        self.assertEqual(result, AudioFrames(a, 2).add(AudioFrames(b, 2)))

    def test_bias(self):
        result = audioop.bias(F16, 2, 10)
        self.assertIsInstance(result, bytes)
        self.assertEqual(result, AudioFrames(F16, 2).bias(10))

    def test_bias_empty(self):
        self.assertEqual(audioop.bias(b"", 2, 10), b"")

    def test_byteswap_round_trip(self):
        swapped = audioop.byteswap(F16, 2)
        self.assertIsInstance(swapped, bytes)
        self.assertEqual(len(swapped), len(F16))
        # swapping twice gives back the original
        self.assertEqual(audioop.byteswap(swapped, 2), F16)

    def test_byteswap_8bit_unchanged(self):
        self.assertEqual(audioop.byteswap(F8, 1), F8)

    def test_mul(self):
        result = audioop.mul(F16, 2, 2.0)
        self.assertIsInstance(result, bytes)
        self.assertEqual(result, AudioFrames(F16, 2).mul(2.0))

    def test_mul_zero(self):
        result = audioop.mul(F16, 2, 0.0)
        self.assertEqual(result, pack16(0, 0, 0, 0, 0, 0, 0, 0))

    def test_reverse(self):
        result = audioop.reverse(F16, 2)
        self.assertIsInstance(result, bytes)
        expected = pack16(8, 7, 6, 5, 4, 3, 2, 1)
        self.assertEqual(result, expected)

    def test_lin2lin_8to16(self):
        result = audioop.lin2lin(F8, 1, 2)
        self.assertIsInstance(result, bytes)
        self.assertEqual(len(result), len(F8) * 2)

    def test_lin2lin_16to8(self):
        result = audioop.lin2lin(F16, 2, 1)
        self.assertIsInstance(result, bytes)
        self.assertEqual(len(result), len(F16) // 2)

    def test_lin2lin_round_trip_32(self):
        up = audioop.lin2lin(F16, 2, 4)
        self.assertEqual(len(up), len(F16) * 2)
        down = audioop.lin2lin(up, 4, 2)
        self.assertEqual(len(down), len(F16))

    def test_tomono(self):
        result = audioop.tomono(F16_STEREO, 2, 0.5, 0.5)
        self.assertIsInstance(result, bytes)
        # 4 stereo frames → 4 mono samples (8 bytes for width=2)
        self.assertEqual(len(result), len(F16_STEREO) // 2)

    def test_tostereo(self):
        mono = pack16(10, 20, 30, 40)
        result = audioop.tostereo(mono, 2, 1.0, 0.5)
        self.assertIsInstance(result, bytes)
        self.assertEqual(len(result), len(mono) * 2)

    def test_tostereo_tomono_round_trip(self):
        mono = pack16(100, 200, 300, 400)
        stereo = audioop.tostereo(mono, 2, 1.0, 1.0)
        back = audioop.tomono(stereo, 2, 0.5, 0.5)
        self.assertEqual(back, mono)


# ---------------------------------------------------------------------------

class TestAudiopCodecs(unittest.TestCase):
    """Codec encode/decode round-trips."""

    def test_ulaw_round_trip(self):
        encoded = audioop.lin2ulaw(F16, 2)
        self.assertIsInstance(encoded, bytes)
        self.assertEqual(len(encoded), len(F16) // 2)
        decoded = audioop.ulaw2lin(encoded, 2)
        self.assertIsInstance(decoded, bytes)
        self.assertEqual(len(decoded), len(F16))

    def test_alaw_round_trip(self):
        encoded = audioop.lin2alaw(F16, 2)
        self.assertIsInstance(encoded, bytes)
        self.assertEqual(len(encoded), len(F16) // 2)
        decoded = audioop.alaw2lin(encoded, 2)
        self.assertIsInstance(decoded, bytes)
        self.assertEqual(len(decoded), len(F16))

    def test_adpcm_round_trip(self):
        encoded, state = audioop.lin2adpcm(F16, 2, None)
        self.assertIsInstance(encoded, bytes)
        self.assertIsInstance(state, tuple)
        decoded, state2 = audioop.adpcm2lin(encoded, 2, None)
        self.assertIsInstance(decoded, bytes)
        self.assertIsInstance(state2, tuple)
        # decoded length should match original
        self.assertEqual(len(decoded), len(F16))

    def test_adpcm_state_propagates(self):
        # State returned from lin2adpcm is accepted by adpcm2lin
        _, enc_state = audioop.lin2adpcm(F16, 2, None)
        _, dec_state = audioop.adpcm2lin(b'\x00' * 4, 2, enc_state)
        self.assertIsInstance(dec_state, tuple)


# ---------------------------------------------------------------------------

class TestAudiopRatecv(unittest.TestCase):
    """ratecv: basic contract tests."""

    def test_returns_tuple(self):
        # 8 samples at 16000 Hz down to 8000 Hz → expect ~4 samples
        result = audioop.ratecv(F16, 2, 1, 16000, 8000, None)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)

    def test_second_element_is_none(self):
        _, state = audioop.ratecv(F16, 2, 1, 16000, 8000, None)
        self.assertIsNone(state)

    def test_output_is_bytes(self):
        out, _ = audioop.ratecv(F16, 2, 1, 16000, 8000, None)
        self.assertIsInstance(out, bytes)

    def test_empty_fragment(self):
        out, state = audioop.ratecv(b"", 2, 1, 16000, 8000, None)
        self.assertEqual(out, b"")
        self.assertIsNone(state)

    def test_same_rate(self):
        # No change needed when inrate == outrate; _ratecv still runs
        out, _ = audioop.ratecv(F16, 2, 1, 16000, 16000, None)
        self.assertIsInstance(out, bytes)


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main()
