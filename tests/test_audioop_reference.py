# -*- coding:utf-8 -*-
"""
:filename: tests.test_audioop_reference.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Compare audioopy to the audioop standard library.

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
import math
import os.path
import statistics
import struct
import tempfile
import unittest
import wave

import audioopy.audioop as audioop
from audioopy.audioframes import AudioFrames
from audioopy.audioframes import gcd

REFERENCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples", "audioopreference.json")

# ---------------------------------------------------------------------------


class ReferenceTestCase(unittest.TestCase):
    """Compare results to the ones of the 'audioop' standard library.

    The reference values were estimated with audioop of Python 3.9.25.
    All the results of a test are compared before it fails: the message is
    indicating the number of differences and the first one.

    """

    FORMATS = {1: "b", 2: "h", 4: "i"}

    @classmethod
    def setUpClass(cls):
        with open(REFERENCE, "r", encoding="utf-8") as fp:
            cls.reference = json.load(fp)

    # -----------------------------------------------------------------------

    def setUp(self):
        self._nb_results = 0
        self._differences = list()

    # -----------------------------------------------------------------------

    @staticmethod
    def pack(samples, width):
        """Return the frames of the given samples."""
        return struct.pack("<%d%s" % (len(samples), ReferenceTestCase.FORMATS[width]), *samples)

    # -----------------------------------------------------------------------

    @staticmethod
    def unpack(frames, width):
        """Return the samples of the given frames."""
        return list(struct.unpack("<%d%s" % (len(frames) // width, ReferenceTestCase.FORMATS[width]), frames))

    # -----------------------------------------------------------------------

    def get_signals(self):
        """Return a list of (width, samples)."""
        signals = list()
        for width in (1, 2, 4):
            for samples in self.reference["signals"][str(width)].values():
                signals.append((width, samples))
        return signals

    # -----------------------------------------------------------------------

    def get_cases(self, name, widths=(1, 2, 4)):
        """Return a list of (width, samples, parameters and expected results)."""
        cases = list()
        for width in widths:
            for case in self.reference[name][str(width)]:
                samples = self.reference["signals"][str(width)][case[0]]
                cases.append((width, samples, case[1:]))
        return cases

    # -----------------------------------------------------------------------

    def get_codes(self, name):
        """Return the expected code of each of the 65536 samples of 16 bits."""
        changes = self.reference[name + "_changes"]
        codes = list()
        for i, (sample, code) in enumerate(changes):
            next_sample = 32768
            if i + 1 < len(changes):
                next_sample = changes[i + 1][0]
            codes.extend([code] * (next_sample - sample))
        return codes

    # -----------------------------------------------------------------------

    def compare(self, expected, result, *context):
        """Store the difference between the expected value and the result."""
        self._nb_results += 1
        if expected != result:
            self._differences.append((context, expected, result))

    # -----------------------------------------------------------------------

    def assert_no_difference(self):
        """Fail if at least one of the compared results was different."""
        self.assertGreater(self._nb_results, 0)
        if len(self._differences) > 0:
            context, expected, result = self._differences[0]
            self.fail("{} differences for {} results. First one, with {}: expected {}, got {}".format(
                len(self._differences), self._nb_results, context, expected, result))

# ---------------------------------------------------------------------------


class TestAudioopReference(ReferenceTestCase):
    """The functions of audioopy.audioop return the results of audioop."""

    def compare_values(self, name):
        """Compare the values returned by a function for each signal."""
        for width, samples, (expected,) in self.get_cases(name):
            result = getattr(audioop, name)(self.pack(samples, width), width)
            self.assertIsInstance(result, int)
            self.compare(expected, result, width, samples)
        self.assert_no_difference()

    # -----------------------------------------------------------------------
    # Functions which return a value
    # -----------------------------------------------------------------------

    def test_avg(self):
        self.compare_values("avg")

    def test_avg_is_not_rounded(self):
        # The mean is 0.995
        self.assertEqual(0, audioop.avg(self.pack([1] * 199 + [0], 2), 2))
        # The mean is -0.005
        self.assertEqual(-1, audioop.avg(self.pack([0] * 199 + [-1], 2), 2))

    def test_avgpp(self):
        self.compare_values("avgpp")

    def test_cross(self):
        self.compare_values("cross")

    def test_max(self):
        self.compare_values("max")

    def test_maxpp(self):
        self.compare_values("maxpp")

    def test_rms(self):
        self.compare_values("rms")

    def test_rms_is_not_rounded(self):
        # The root-mean-square is 5.9967
        self.assertEqual(5, audioop.rms(self.pack([6] * 22 + [7, 7, 3], 2), 2))

    def test_minmax(self):
        for width, samples, (expected,) in self.get_cases("minmax"):
            result = audioop.minmax(self.pack(samples, width), width)
            self.compare(tuple(expected), result, width, samples)
        self.assert_no_difference()

    def test_getsample(self):
        for width, samples in self.get_signals():
            for i, sample in enumerate(samples):
                self.compare(sample, audioop.getsample(self.pack(samples, width), width, i), width, samples, i)
        self.assert_no_difference()

    # -----------------------------------------------------------------------

    def test_findfactor(self):
        # The original function has no parameter for the width
        for fragment, other, expected in self.reference["findfactor"]:
            factor = audioop.findfactor(self.pack(fragment, 2), self.pack(other, 2))
            self.assertAlmostEqual(expected, factor, places=9)

    def test_findfactor_low_reference(self):
        self.assertEqual(3., audioop.findfactor(self.pack([3, 0], 2), self.pack([1, 0], 2)))

    def test_findfactor_null_reference(self):
        self.assertTrue(math.isnan(audioop.findfactor(self.pack([1, 2], 2), self.pack([0, 0], 2))))

    def test_findfit(self):
        for fragment, other, (expected, expected_factor) in self.reference["findfit"]:
            offset, factor = audioop.findfit(self.pack(fragment, 2), self.pack(other, 2))
            self.compare(expected, offset, fragment, other)
            if expected == offset:
                self.assertAlmostEqual(expected_factor, factor, places=9)
        self.assert_no_difference()

    # The results of audioop for short fragments: same lengths, equal errors, low volumes
    FINDFIT = (([5, 7, 9], [1], 0, 5.), ([3, 0, 7, 1], [1, 0], 0, 3.), ([2, 4, 6], [1, 2, 3], 0, 2.),
               ([2, 4, 7], [1, 2, 3], 0, 31. / 14.), ([9, 1, 8, 2, 9, 9, 1], [2, 5, 1], 1, 44. / 30.))

    def test_findfit_short_fragments(self):
        for fragment, other, expected, expected_factor in self.FINDFIT:
            offset, factor = audioop.findfit(self.pack(fragment, 2), self.pack(other, 2))
            self.assertEqual(expected, offset)
            self.assertAlmostEqual(expected_factor, factor, places=9)

    def test_findfit_null_reference(self):
        offset, factor = audioop.findfit(self.pack([1, 5, 2, 7], 2), self.pack([0, 0], 2))
        self.assertEqual(0, offset)
        self.assertTrue(math.isnan(factor))

    def test_findfit_silence(self):
        # The search stops if the fragment starts with a silence
        other = self.pack([1, 2], 2)
        self.assertEqual((0, 0.), audioop.findfit(self.pack([0, 0, 0, 100, 200, 0], 2), other))
        self.assertEqual((4, 100.), audioop.findfit(self.pack([5, 1, 0, 0, 100, 200], 2), other))

    def test_findmax(self):
        for fragment, length, expected in self.reference["findmax"]:
            self.compare(expected, audioop.findmax(self.pack(fragment, 2), length), fragment, length)
        self.assert_no_difference()

    def test_findmax_equal_volumes(self):
        # The first one is returned
        self.assertEqual(0, audioop.findmax(self.pack([5, 5, 5, 5], 2), 2))
        self.assertEqual(0, audioop.findmax(self.pack([3, -3, 3], 2), 1))

    def test_findmax_null_length(self):
        self.assertEqual(0, audioop.findmax(self.pack([1, 2, 3], 2), 0))

    # -----------------------------------------------------------------------
    # Functions which return frames
    # -----------------------------------------------------------------------

    def test_byteswap(self):
        for width, samples, (expected,) in self.get_cases("byteswap"):
            frames = audioop.byteswap(self.pack(samples, width), width)
            self.compare(expected, self.unpack(frames, width), width, samples)
        self.assert_no_difference()

    def test_reverse(self):
        for width, samples, (expected,) in self.get_cases("reverse"):
            frames = audioop.reverse(self.pack(samples, width), width)
            self.compare(expected, self.unpack(frames, width), width, samples)
        self.assert_no_difference()

    def test_bias(self):
        for width, samples, (value, expected) in self.get_cases("bias"):
            frames = audioop.bias(self.pack(samples, width), width, value)
            self.compare(expected, self.unpack(frames, width), width, samples, value)
        self.assert_no_difference()

    def test_bias_overflow(self):
        # The samples wrap around
        for width in (1, 2, 4):
            lowest = -(2 ** (8 * width - 1))
            highest = 2 ** (8 * width - 1) - 1
            frames = self.pack([lowest, 0, highest], width)
            self.assertEqual([lowest + 10, 10, lowest + 9], self.unpack(audioop.bias(frames, width, 10), width))
            self.assertEqual([highest - 9, -10, highest - 10], self.unpack(audioop.bias(frames, width, -10), width))

    def test_bias_signed_to_unsigned(self):
        # The 8 bits samples of a wav file are unsigned
        frames = self.pack(list(range(-128, 128)), 1)
        self.assertEqual(bytes(range(256)), audioop.bias(frames, 1, 128))

    def test_mul(self):
        for width, samples, (factor, expected) in self.get_cases("mul"):
            frames = audioop.mul(self.pack(samples, width), width, factor)
            self.compare(expected, self.unpack(frames, width), width, samples, factor)
        self.assert_no_difference()

    def test_add(self):
        for width, samples, (other, expected) in self.get_cases("add"):
            frames = audioop.add(self.pack(samples, width), self.pack(other, width), width)
            self.compare(expected, self.unpack(frames, width), width, samples, other)
        self.assert_no_difference()

    def test_lin2lin(self):
        for width, samples, (new_width, expected) in self.get_cases("lin2lin"):
            frames = audioop.lin2lin(self.pack(samples, width), width, new_width)
            self.compare(expected, self.unpack(frames, new_width), width, samples, new_width)
        self.assert_no_difference()

    def test_tomono(self):
        for width, samples, (left, right, expected) in self.get_cases("tomono"):
            frames = audioop.tomono(self.pack(samples, width), width, left, right)
            self.compare(expected, self.unpack(frames, width), width, samples, left, right)
        self.assert_no_difference()

    def test_tostereo(self):
        for width, samples, (left, right, expected) in self.get_cases("tostereo"):
            frames = audioop.tostereo(self.pack(samples, width), width, left, right)
            self.compare(expected, self.unpack(frames, width), width, samples, left, right)
        self.assert_no_difference()

    # -----------------------------------------------------------------------
    # ratecv
    # -----------------------------------------------------------------------

    def compare_ratecv(self, nb_channels):
        """Compare the re-sampled frames of signals with the given channels."""
        for width, samples, parameters in self.get_cases("ratecv"):
            nchannels, in_rate, out_rate, weight_a, weight_b, expected = parameters
            if nchannels == nb_channels:
                frames = audioop.ratecv(
                    self.pack(samples, width), width, nchannels, in_rate, out_rate, None, weight_a, weight_b)[0]
                self.compare(expected, self.unpack(frames, width), width, samples, parameters[:-1])
        self.assert_no_difference()

    def test_ratecv_mono(self):
        self.compare_ratecv(1)

    def test_ratecv_stereo(self):
        self.compare_ratecv(2)

    def test_ratecv_default_weights(self):
        samples = self.pack([0, 1000, -2000, 3000, -4000, 5000], 2)
        for in_rate, out_rate, expected in (
                (2, 1, [0, -2000, -4000]),
                (1, 1, [0, 1000, -2000, 3000, -4000, 5000]),
                (1, 2, [0, 500, 1000, -500, -2000, 500, 3000, -500, -4000, 500, 5000])):
            frames = audioop.ratecv(samples, 2, 1, in_rate, out_rate, None)[0]
            self.assertEqual(expected, list(self.unpack(frames, 2)))

    # -----------------------------------------------------------------------
    # Codecs
    # -----------------------------------------------------------------------

    def compare_encoder(self, name, widths):
        """Compare the codes of the samples of each signal."""
        for width, samples, (expected,) in self.get_cases(name, widths):
            self.compare(expected, list(getattr(audioop, name)(self.pack(samples, width), width)), width, samples)
        self.assert_no_difference()

    def compare_decoder(self, name):
        """Compare the samples of the 256 codes."""
        for width in (1, 2, 4):
            samples = self.unpack(getattr(audioop, name)(bytes(range(256)), width), width)
            for code, expected in enumerate(self.reference[name][str(width)]):
                self.compare(expected, samples[code], width, code)
        self.assert_no_difference()

    def test_lin2ulaw(self):
        self.compare_encoder("lin2ulaw", (2,))

    def test_lin2ulaw_8_and_32_bits(self):
        self.compare_encoder("lin2ulaw", (1, 4))

    def test_lin2alaw(self):
        self.compare_encoder("lin2alaw", (2,))

    def test_lin2alaw_8_and_32_bits(self):
        self.compare_encoder("lin2alaw", (1, 4))

    def test_ulaw2lin(self):
        self.compare_decoder("ulaw2lin")

    def test_alaw2lin(self):
        self.compare_decoder("alaw2lin")

    # -----------------------------------------------------------------------

    def compare_lin2adpcm(self, widths):
        """Compare the ADPCM codes and the state."""
        for width, samples, (state, expected, expected_state) in self.get_cases("lin2adpcm", widths):
            if state is not None:
                state = tuple(state)
            codes, new_state = audioop.lin2adpcm(self.pack(samples, width), width, state)
            self.compare((expected, tuple(expected_state)), (list(codes), new_state), width, samples, state)
        self.assert_no_difference()

    def compare_adpcm2lin(self, widths):
        """Compare the samples of ADPCM codes and the state."""
        for width in widths:
            for state, expected, expected_state in self.reference["adpcm2lin"][str(width)]:
                if state is not None:
                    state = tuple(state)
                frames, new_state = audioop.adpcm2lin(bytes(range(256)), width, state)
                self.compare((expected, tuple(expected_state)), (self.unpack(frames, width), new_state), width, state)
        self.assert_no_difference()

    def test_lin2adpcm(self):
        self.compare_lin2adpcm((2,))

    def test_lin2adpcm_8_and_32_bits(self):
        self.compare_lin2adpcm((1, 4))

    def test_adpcm2lin(self):
        self.compare_adpcm2lin((2,))

    def test_adpcm2lin_8_and_32_bits(self):
        self.compare_adpcm2lin((1, 4))

    # -----------------------------------------------------------------------
    # Errors
    # -----------------------------------------------------------------------

    def test_error_width(self):
        with self.assertRaises(audioop.error):
            audioop.rms(b"\x01\x00", 5)

    def test_error_number_of_frames(self):
        with self.assertRaises(audioop.error):
            audioop.rms(b"\x01\x00\x02", 2)

    def test_error_getsample(self):
        for i in (-1, -2, 3):
            with self.assertRaises(audioop.error):
                audioop.getsample(self.pack([1, 2, 3], 2), 2, i)

    def test_error_add_lengths(self):
        with self.assertRaises(audioop.error):
            audioop.add(self.pack([1, 2, 3], 2), self.pack([1, 2], 2), 2)

    def test_error_findfactor_lengths(self):
        with self.assertRaises(audioop.error):
            audioop.findfactor(self.pack([1, 2, 3], 2), self.pack([1, 2], 2))

    def test_error_findfit_lengths(self):
        with self.assertRaises(audioop.error):
            audioop.findfit(self.pack([1, 2], 2), self.pack([1, 2, 3], 2))

    def test_error_findmax_length(self):
        with self.assertRaises(audioop.error):
            audioop.findmax(self.pack([1, 2], 2), 3)

    def test_error_ratecv(self):
        # in_rate, out_rate, weight_a, weight_b
        for parameters in ((8000, 8000, 0, 0), (8000, 8000, 1, -1),
                           (0, 8000, 1, 0), (8000, 0, 1, 0), (-1, 8000, 1, 0)):
            in_rate, out_rate, weight_a, weight_b = parameters
            with self.assertRaises(audioop.error):
                audioop.ratecv(self.pack([1, 2, 3], 2), 2, 1, in_rate, out_rate, None, weight_a, weight_b)

    def test_error_adpcm_state(self):
        for name in ("lin2adpcm", "adpcm2lin"):
            function = getattr(audioop, name)
            for state in ((0, 89), (0, -1), (32768, 0), (-32769, 0)):
                with self.assertRaises(ValueError):
                    function(b"\x01\x00", 2, state)
            for state in ([0, 0], (0,), (0, 0, 0), (0, 1.5), (1.5, 0), "state"):
                with self.assertRaises(TypeError):
                    function(b"\x01\x00", 2, state)
            for state in ((32767, 88), (-32768, 0)):
                self.assertEqual(2, len(function(b"\x01\x00", 2, state)))

# ---------------------------------------------------------------------------


class TestAudioFramesReference(ReferenceTestCase):
    """The methods of AudioFrames return the results of audioop.

    An other expected result is used if the documentation of the method is
    different: rounded values, truncated samples, order of the ADPCM codes.

    """

    # -----------------------------------------------------------------------
    # Methods which return a value
    # -----------------------------------------------------------------------

    def test_avg(self):
        for width, samples in self.get_signals():
            if len(samples) > 0:
                expected = round(statistics.fmean(samples), 2)
                self.compare(expected, AudioFrames(self.pack(samples, width), width).avg(), width, samples)
        self.assert_no_difference()

    def test_rms(self):
        # The root-mean-square is the standard deviation around 0
        for width, samples in self.get_signals():
            if len(samples) > 0:
                expected = round(statistics.pstdev(samples, mu=0), 2)
                self.compare(expected, AudioFrames(self.pack(samples, width), width).rms(), width, samples)
        self.assert_no_difference()

    def test_minmax(self):
        for width, samples, (expected,) in self.get_cases("minmax"):
            audio = AudioFrames(self.pack(samples, width), width)
            if len(samples) == 0:
                expected = [0, 0]
            self.compare(tuple(expected), audio.minmax(), width, samples)
            self.compare(expected[0], audio.min(), width, samples)
            self.compare(expected[1], audio.max(), width, samples)
        self.assert_no_difference()

    def compare_values(self, name, method_name):
        """Compare the values returned by a method for each signal."""
        for width, samples, (expected,) in self.get_cases(name):
            audio = AudioFrames(self.pack(samples, width), width)
            self.compare(expected, getattr(audio, method_name)(), width, samples)
        self.assert_no_difference()

    def test_absmax(self):
        self.compare_values("max", "absmax")

    def test_cross(self):
        self.compare_values("cross", "cross")

    def test_avgpp(self):
        self.compare_values("avgpp", "avgpp")

    def test_maxpp(self):
        self.compare_values("maxpp", "maxpp")

    def test_first_extreme_value(self):
        # The first extreme value is not compared to 0. The expected values are the ones of audioop.
        for width in (1, 2, 4):
            for samples, maxpp, avgpp in (([100, 120, 110, 120, 110], 10, 10),
                                          ([-100, -120, -110, -120, -110], 10, 10),
                                          ([100, 120, 110], 0, 0), ([5, 9], 0, 0),
                                          ([0, 100, -100, 50, 60, 40], 200, 180)):
                audio = AudioFrames(self.pack(samples, width), width)
                self.assertEqual(maxpp, audio.maxpp())
                self.assertEqual(avgpp, audio.avgpp())

    def test_ratecv_state(self):
        # The expected values are the ones of audioop, with the same state and weights
        for width in (1, 2, 4):
            audio = AudioFrames(self.pack([100, 60, 20, -40], width), width)
            for in_rate, out_rate, expected in ((16000, 32000, [90, 82, 75, 61, 47, 25, 3]), (16000, 8000, [90, 47])):
                frames = audio._ratecv(in_rate, out_rate, 4, 4, ((50, 80),), 1, 1)
                self.assertEqual(expected, self.unpack(b"".join(frames), width))

    def test_default_values(self):
        # The default factor is 0.5, and the default frame rate is 16000 Hz
        audio = AudioFrames(self.pack([0, 16000, 17000, -16000, -17000], 2), 2)
        self.assertEqual(2. / 5., audio.clipping_rate())
        self.assertEqual(self.pack([0, 16000, 17000, -16000, -17000], 2), audio.resample(16000))

    def test_get_sample(self):
        for width, samples in self.get_signals():
            audio = AudioFrames(self.pack(samples, width), width)
            for i, sample in enumerate(samples):
                self.compare(sample, audio.get_sample(i), width, samples, i)
        self.assert_no_difference()

    def test_get_sample_out_of_range(self):
        audio = AudioFrames(self.pack([1, 2, 3], 2), 2)
        for i in (-1, -2, 3):
            with self.assertRaises(IndexError):
                audio.get_sample(i)

    def test_clip(self):
        # The threshold is 63.5 with 8 bits samples, and 16383.5 with 16 bits ones
        audio = AudioFrames(self.pack([0, 60, 70, 127, -60, -70, -128], 1), 1)
        self.assertEqual(4, audio.clip(0.5))
        self.assertEqual(4. / 7., audio.clipping_rate(0.5))
        audio = AudioFrames(self.pack([0, 16000, 17000, -16000, -17000], 2), 2)
        self.assertEqual(2, audio.clip(0.5))
        self.assertEqual(2. / 5., audio.clipping_rate(0.5))

    def test_clip_threshold(self):
        # A sample is counted if it is equal to the threshold
        audio = AudioFrames(self.pack([0, 62, 63, 64, 127, -63, -64, -128], 1), 1)
        self.assertEqual(5, audio.clip(0.5))
        self.assertEqual(2, audio.clip(1.))
        self.assertEqual(audio.clip(0.5), audio.clip())

    def test_findfactor(self):
        for fragment, other, expected in self.reference["findfactor"]:
            factor = AudioFrames(self.pack(fragment, 2), 2).findfactor(AudioFrames(self.pack(other, 2), 2))
            self.assertAlmostEqual(expected, factor, places=9)
        # The energy of the reference is 1
        reference = AudioFrames(self.pack([1, 0], 2), 2)
        self.assertEqual(3., AudioFrames(self.pack([3, 0], 2), 2).findfactor(reference))

    def test_findfit_short_fragments(self):
        for fragment, other, expected, expected_factor in TestAudioopReference.FINDFIT:
            offset, factor = AudioFrames(self.pack(fragment, 2), 2).findfit(AudioFrames(self.pack(other, 2), 2))
            self.assertEqual(expected, offset)
            self.assertAlmostEqual(expected_factor, factor, places=9)

    def test_findfit_without_result(self):
        for fragment, other in (([1, 2], []), ([], [1]), ([1, 2], [1, 2, 3]), ([1, 2, 3], [0, 0])):
            result = AudioFrames(self.pack(fragment, 2), 2).findfit(AudioFrames(self.pack(other, 2), 2))
            self.assertEqual((0, 0.), result)

    def test_findfit(self):
        for fragment, other, (expected, expected_factor) in self.reference["findfit"]:
            offset, factor = AudioFrames(self.pack(fragment, 2), 2).findfit(AudioFrames(self.pack(other, 2), 2))
            self.compare(expected, offset, fragment, other)
            if expected == offset:
                self.assertAlmostEqual(expected_factor, factor, places=9)
        self.assert_no_difference()

    def test_findfit_silence(self):
        other = AudioFrames(self.pack([1, 2], 2), 2)
        for samples, expected in (([0, 0, 0, 100, 200, 0], (3, 100.)), ([5, 1, 0, 0, 100, 200], (4, 100.)),
                                  ([0, 0, 0, 0], (0, 0.))):
            self.assertEqual(expected, AudioFrames(self.pack(samples, 2), 2).findfit(other))

    def test_findmax_equal_volumes(self):
        self.assertEqual(0, AudioFrames(self.pack([5, 5, 5, 5], 2), 2).findmax(2))
        self.assertEqual(0, AudioFrames(self.pack([3, -3, 3], 2), 2).findmax(1))

    def test_findmax(self):
        for fragment, length, expected in self.reference["findmax"]:
            self.compare(expected, AudioFrames(self.pack(fragment, 2), 2).findmax(length), fragment, length)
        self.assert_no_difference()

    # -----------------------------------------------------------------------
    # Methods which return frames
    # -----------------------------------------------------------------------

    def test_byteswap(self):
        for width, samples, (expected,) in self.get_cases("byteswap"):
            frames = AudioFrames(self.pack(samples, width), width).byteswap()
            self.compare(expected, self.unpack(frames, width), width, samples)
        self.assert_no_difference()

    def test_reverse(self):
        for width, samples, (expected,) in self.get_cases("reverse"):
            frames = AudioFrames(self.pack(samples, width), width).reverse()
            self.compare(expected, self.unpack(frames, width), width, samples)
        self.assert_no_difference()

    def test_bias(self):
        for width, samples, (value, expected) in self.get_cases("bias"):
            frames = AudioFrames(self.pack(samples, width), width).bias(value)
            self.compare(expected, self.unpack(frames, width), width, samples, value)
        self.assert_no_difference()

    def test_bias_overflow(self):
        for width in (1, 2, 4):
            lowest = -(2 ** (8 * width - 1))
            highest = 2 ** (8 * width - 1) - 1
            audio = AudioFrames(self.pack([lowest, 0, highest], width), width)
            self.assertEqual([lowest + 10, 10, highest], self.unpack(audio.bias(10), width))
            self.assertEqual([lowest, -10, highest - 10], self.unpack(audio.bias(-10), width))

    def test_mul(self):
        for width, samples, (factor, expected) in self.get_cases("mul"):
            frames = AudioFrames(self.pack(samples, width), width).mul(factor)
            self.compare(expected, self.unpack(frames, width), width, samples, factor)
        self.assert_no_difference()

    def test_add(self):
        for width, samples, (other, expected) in self.get_cases("add"):
            frames = AudioFrames(self.pack(samples, width), width).add(AudioFrames(self.pack(other, width), width))
            self.compare(expected, self.unpack(frames, width), width, samples, other)
        self.assert_no_difference()

    def test_change_sampwidth(self):
        for width, samples, (new_width, expected) in self.get_cases("lin2lin"):
            frames = AudioFrames(self.pack(samples, width), width).change_sampwidth(new_width)
            self.compare(expected, self.unpack(frames, new_width), width, samples, new_width)
        self.assert_no_difference()

    def test_tomono(self):
        for width, samples, (left, right, expected) in self.get_cases("tomono"):
            frames = AudioFrames(self.pack(samples, width), width, 2).tomono(left, right)
            self.compare(expected, self.unpack(frames, width), width, samples, left, right)
        self.assert_no_difference()

    def test_tostereo(self):
        for width, samples, (left, right, expected) in self.get_cases("tostereo"):
            frames = AudioFrames(self.pack(samples, width), width).tostereo(left, right)
            self.compare(expected, self.unpack(frames, width), width, samples, left, right)
        self.assert_no_difference()

    # -----------------------------------------------------------------------
    # resample
    # -----------------------------------------------------------------------

    def compare_resample(self, nb_channels):
        """Compare the re-sampled frames of signals with the given channels.

        The rates 48000 -> 16000 are ignored: the average is used instead.

        """
        for width, samples, parameters in self.get_cases("ratecv"):
            nchannels, in_rate, out_rate, weight_a, weight_b, expected = parameters
            if nchannels == nb_channels and in_rate != 48000 and (weight_a, weight_b) == (1, 0):
                frames = AudioFrames(self.pack(samples, width), width, nchannels).resample(in_rate, out_rate)
                self.compare(expected, self.unpack(frames, width), width, samples, nchannels, in_rate, out_rate)
        self.assert_no_difference()

    def test_resample_mono(self):
        self.compare_resample(1)

    def test_resample_stereo(self):
        self.compare_resample(2)

    # -----------------------------------------------------------------------

    def assert_averages(self, samples, step, resampled):
        """Compare re-sampled values to the average of each group of samples."""
        nb_groups = len(samples) // step
        self.assertGreater(nb_groups, 0)
        self.assertGreaterEqual(len(resampled), nb_groups)
        for i in range(nb_groups):
            expected = statistics.fmean(samples[i * step:(i + 1) * step])
            self.assertLess(abs(expected - resampled[i]), 1.)

    def test_resample_average_mono(self):
        for width in (1, 2, 4):
            samples = self.reference["signals"][str(width)]["random"]
            for step in (2, 3, 6, 12):
                frames = AudioFrames(self.pack(samples, width), width).resample(16000 * step, 16000)
                self.assert_averages(samples, step, self.unpack(frames, width))

    def test_resample_average_incomplete_group(self):
        # The last group has not enough samples, but all of them have the same value
        for step in (2, 3, 6):
            for nb_samples in range(1, step):
                samples = [3] * step + [30] * nb_samples
                frames = AudioFrames(self.pack(samples, 2), 2).resample(16000 * step, 16000)
                self.assertEqual([3, 30], self.unpack(frames, 2))

    def test_resample_average_stereo(self):
        for width in (1, 2, 4):
            samples = self.reference["signals"][str(width)]["random"]
            for step in (2, 3, 6):
                frames = AudioFrames(self.pack(samples, width), width, 2).resample(16000 * step, 16000)
                resampled = self.unpack(frames, width)
                self.assert_averages(samples[0::2], step, resampled[0::2])
                self.assert_averages(samples[1::2], step, resampled[1::2])

    # -----------------------------------------------------------------------
    # Codecs
    # -----------------------------------------------------------------------

    def compare_all_samples(self, name):
        """Compare the codes of all the samples of 16 bits."""
        samples = list(range(-32768, 32768))
        codes = getattr(AudioFrames(self.pack(samples, 2), 2), name)()
        self.assertEqual(65536, len(codes))
        for sample, expected, code in zip(samples, self.get_codes(name), codes):
            self.compare(expected, code, sample)
        self.assert_no_difference()

    def test_lin2ulaw(self):
        self.compare_all_samples("lin2ulaw")

    def test_lin2alaw(self):
        self.compare_all_samples("lin2alaw")

    def compare_decoder(self, name):
        """Compare the samples of the 256 codes."""
        for width in (1, 2, 4):
            samples = self.unpack(getattr(AudioFrames(bytes(range(256)), 1), name)(width), width)
            for code, expected in enumerate(self.reference[name][str(width)]):
                self.compare(expected, samples[code], width, code)
        self.assert_no_difference()

    def test_ulaw2lin(self):
        self.compare_decoder("ulaw2lin")

    def test_alaw2lin(self):
        self.compare_decoder("alaw2lin")

    # -----------------------------------------------------------------------

    @staticmethod
    def swap_codes(codes):
        """Exchange the two ADPCM codes of each byte.

        The first code is in the low bits with AudioFrames, and in the high
        ones with audioop.

        """
        return bytes([((code & 0x0F) << 4) | (code >> 4) for code in codes])

    def test_lin2adpcm(self):
        for width, samples, (state, expected, expected_state) in self.get_cases("lin2adpcm", (2,)):
            if len(samples) % 2 == 0:
                codes, new_state = AudioFrames(self.pack(samples, width), width).lin2adpcm(state)
                self.compare((self.swap_codes(expected), tuple(expected_state)), (codes, new_state), samples, state)
        self.assert_no_difference()

    def test_adpcm2lin(self):
        codes = self.swap_codes(range(256))
        for state, expected, expected_state in self.reference["adpcm2lin"]["2"]:
            frames, new_state = AudioFrames(codes, 1).adpcm2lin(2, state)
            self.compare((expected, tuple(expected_state)), (self.unpack(frames, 2), new_state), state)
        self.assert_no_difference()

    def test_adpcm2lin_index_out_of_range(self):
        # The highest index of the steps is 88
        for index in (89, 200):
            self.assertEqual(AudioFrames(b"\x77\x1f", 1).adpcm2lin(2, (0, 88)),
                             AudioFrames(b"\x77\x1f", 1).adpcm2lin(2, (0, index)))

    def test_default_sample_width(self):
        # The codes are decoded to 16-bit samples
        for name in ("ulaw2lin", "alaw2lin", "adpcm2lin"):
            codes = AudioFrames(bytes(range(256)), 1)
            self.assertEqual(getattr(codes, name)(2), getattr(codes, name)())

    # -----------------------------------------------------------------------
    # Files and rates
    # -----------------------------------------------------------------------

    def test_save(self):
        # The 8-bit samples are unsigned in a WAV file
        with tempfile.TemporaryDirectory() as directory:
            filename = os.path.join(directory, "saved.wav")
            for width in (1, 2, 4):
                samples = [0, 100, -100, 127, -128, 1]
                AudioFrames(self.pack(samples, width), width, 2).save(filename, 16000)
                with wave.open(filename, "rb") as fp:
                    self.assertEqual((2, width, 16000, 3), fp.getparams()[:4])
                    frames = fp.readframes(3)
                if width == 1:
                    self.assertEqual([sample + 128 for sample in samples], list(frames))
                else:
                    self.assertEqual(self.pack(samples, width), frames)

    def test_gcd(self):
        for a in (1, 7, 8000, 11025, 16000, 22050, 44100, 48000):
            for b in (1, 3, 8000, 16000, 44100, 44101):
                self.assertEqual(math.gcd(a, b), gcd(a, b))

# ---------------------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()
