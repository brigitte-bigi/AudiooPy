# -*- coding: UTF-8 -*-
"""
:filename: audioframes.py
:authors: Nicolas Chazeau, Brigitte Bigi
:contact: contact@sppas.org
:summary: Manipulate frames of an Audio()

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

from __future__ import annotations
import logging
import struct
import math
import wave

from .audioopyexc import NumberFramesError
from .audioopyexc import SampleWidthError
from .audioopyexc import ChannelIndexError
from .audioopyexc import FrameRateError
from .audioconvert import AudioConverter

# ---------------------------------------------------------------------------

# Pre-compiled struct formats for bulk pack/unpack (1, 2, 4 bytes per sample).
# Keyed by sampwidth; value is the struct format character.
_FMT_CHAR = {1: 'b', 2: 'h', 4: 'l'}


def gcd(a: int, b: int) -> int:
    """Return the greatest common divisor."""
    while b > 0:
        tmp = a % b
        a = b
        b = tmp
    return a

# ---------------------------------------------------------------------------


class AudioFrames(object):
    """A utility class for audio frames.

    Initially based on audioop (2011-2023), this class is self-implemented
    in 02-2024 due to PEP 594 (dead batteries). Actually, 'audioop' is one
    of the 19 removed libraries with no proposed alternative.

    :Example:
    >>> frames = b'\x01\x00\x02\x00\x03\x00\x04\x00'
    >>> a = AudioFrames(frames, sampwidth=2, nchannels=1)
    >>> a.rms()
    3
    >>> a.minmax()
    (1,5)

    Supported sample width is only either 1 (8bits) or 2 (16bits) or 4 (32bits).

    Note that operations such as rms() or mul() make no distinction between
    mono and stereo fragments, i.e. all samples are treated equal. If this is
    a problem the stereo fragment should be split into two mono fragments first
    and recombined later.

    """
    def __init__(self, frames: bytes = b"", sampwidth: int = 2, nchannels: int = 1):
        """Create an instance.

        :param frames: (str) input frames
        :param sampwidth: (int) sample width of the frames (1, 2 or 4)
        :param nchannels: (int) number of channels in the samples

        """
        # Check the type and if values are appropriate
        # frames = str(frames)
        sampwidth = int(sampwidth)
        if sampwidth not in [1, 2, 4]:
            raise SampleWidthError(sampwidth)
        nchannels = int(nchannels)
        if nchannels < 1:
            raise ChannelIndexError(nchannels)
        bytes_per_frame = sampwidth * nchannels
        if len(frames) % bytes_per_frame != 0:
            raise NumberFramesError(len(frames), sampwidth, nchannels)

        # Set data
        self._frames = frames
        self._sampwidth = sampwidth
        self._nchannels = nchannels

    # -----------------------------------------------------------------------

    def save(self, filename: str, framerate: int) -> None:
        """Save the audio frames to a WAV file.

        :param filename: (str) output filename
        :param framerate: (int) frames per second

        """
        frames = self._frames
        if self.get_sampwidth() == 1:
            # The 8-bit samples are unsigned in a WAV file
            frames = AudioConverter.change_sign(frames)

        f = wave.Wave_write(filename)
        f.setnchannels(self.get_nchannels())
        f.setsampwidth(self.get_sampwidth())
        f.setframerate(framerate)
        try:
            f.writeframes(frames)
        finally:
            f.close()

    # -----------------------------------------------------------------------
    # Utilities
    # -----------------------------------------------------------------------

    @staticmethod
    def get_minval(size: int, signed: bool = True) -> int:
        """Return the min value for a given sampwidth.

        :param size: (int) the sampwidth
        :param signed: (bool) if the values will be signed or not
        :raise: SampleWidthError: Invalid given size.
        :return: (int) the min value

        """
        if not signed:
            return 0
        elif size == 1:
            return -0x80
        elif size == 2:
            return -0x8000
        elif size == 4:
            return -0x80000000

        raise SampleWidthError(size)

    # -----------------------------------------------------------------------

    @staticmethod
    def get_maxval(size: int, signed: bool = True) -> int:
        """Return the max value for a given sampwidth.

        :param size: (int) the sampwidth
        :param signed: (bool) if the values will be signed or not
        :raise: SampleWidthError: Invalid given size.
        :return: (int) the max value

        """
        if signed and size == 1:
            return 0x7f
        elif size == 1:
            return 0xff
        elif signed and size == 2:
            return 0x7fff
        elif size == 2:
            return 0xffff
        elif signed and size == 4:
            return 0x7fffffff
        elif size == 4:
            return 0xffffffff

        raise SampleWidthError(size)

    # -----------------------------------------------------------------------
    # Getters returning an information, i.e. a value.
    # -----------------------------------------------------------------------

    def get_nchannels(self) -> int:
        """Return the number of channels in the frames."""
        return self._nchannels

    # -----------------------------------------------------------------------

    def get_sampwidth(self) -> int:
        """Return the size of the frames in (1, 2, 4)."""
        return self._sampwidth

    # -----------------------------------------------------------------------

    def get_sample(self, i: int) -> int:
        """Return the value of given sample index.

        :param i: (int) index of the sample to get value
        :return: (int) value
        :raises: IndexError: Invalid sample index.

        """
        start = i * self._sampwidth
        end = start + self._sampwidth
        if i < 0 or end > len(self._frames):
            raise IndexError("Sample index out of range")
        return self.__frame_to_sample(self._frames[start:end])

    # -----------------------------------------------------------------------

    def minmax(self) -> tuple:
        """Return the minimum and maximum values of all samples in the frames.

        :return: (int, int) Min and max amplitude values, or (0,0) if empty frames.

        """
        if len(self._frames) == 0:
            return 0, 0
        samples = self._unpack_samples()
        return min(samples), max(samples)

    # -----------------------------------------------------------------------

    def min(self) -> int:
        """Return the minimum of the values of all samples in the frames."""
        return self.minmax()[0]

    # -----------------------------------------------------------------------

    def max(self) -> int:
        """Return the maximum of the values of all samples in the frames."""
        return self.minmax()[1]

    # -----------------------------------------------------------------------

    def absmax(self) -> int:
        """Return the maximum of the *absolute value* of all samples in the frames."""
        val_min, val_max = self.minmax()
        return max(abs(val_min), abs(val_max))

    # -----------------------------------------------------------------------

    def avg(self) -> float:
        """Return the average over all samples in the frames.

        :return: (float) Average value rounded to 2 digits.

        """
        if len(self._frames) == 0:
            return 0
        samples = self._unpack_samples()
        return round(sum(samples) / len(samples), 2)

    # -----------------------------------------------------------------------

    def rms(self) -> float:
        """Return the root-mean-square of the frames.

        :return: (float) sqrt(sum(S_i^2) / n) rounded to 2 digits

        """
        if len(self._frames) == 0:
            return 0.
        samples = self._unpack_samples()
        n = len(samples)
        return round(math.sqrt(sum(s * s for s in samples) / n), 2)

    # -----------------------------------------------------------------------

    def cross(self) -> int:
        """Return the number of zero crossings in frames.

        :return: (int) Number of zero crossing or -1 if empty frames

        """
        samples = self._unpack_samples()
        if not samples:
            return -1
        n_cross = -1
        prev_neg = 17  # sentinel: neither True nor False
        for s in samples:
            neg = s < 0
            if neg != prev_neg:
                n_cross += 1
            prev_neg = neg
        return n_cross

    # -----------------------------------------------------------------------

    def clip(self, factor: float = 0.5) -> int:
        """Return the number of samples which reach the clipping threshold.

        The thresholds are the integer parts of factor * max_val and of
        factor * min_val. A sample which is equal to a threshold is counted:
        with a factor of 1, the result is the number of saturated samples.

        :param factor: (float) Fraction of the maximum sample value used as the clipping threshold.
        :return: (int) Number of clipped samples.

        """
        max_val = int(AudioFrames.get_maxval(self._sampwidth) * float(factor))
        min_val = int(AudioFrames.get_minval(self._sampwidth) * float(factor))
        samples = self._unpack_samples()
        return sum(1 for s in samples if s >= max_val or s <= min_val)

    # -----------------------------------------------------------------------

    def clipping_rate(self, factor: float = 0.5) -> float:
        """Return the clipping rate of the frames.

        Percentage of samples with a value higher than or equal to the one
        corresponding to the factor. Factor has to be between 0 and 1.

        :param factor: (float) All frames outside the interval are clipped.
        :return: (float) clipping rate value. To be multiplied by 100 to get the percentage!

        """
        if len(self._frames) == 0:
            return 0.
        n = len(self._frames) // self._sampwidth
        return float(self.clip(factor)) / n

    # -----------------------------------------------------------------------

    def autocorrelation(self, order: int) -> list:
        """Return the autocorrelation of the samples for the first lags.

        The value of the lag k is the sum of the products of each sample with
        the k-th next one. The value of the lag 0 is the energy of the frames.
        self must have nchannels=1.

        :param order: (int) Highest lag, less than the number of samples
        :return: (list of int) The order+1 values, from the lag 0
        :raises: ChannelIndexError: if nchannels != 1
        :raises: TypeError: if order is not an integer
        :raises: ValueError: if order is negative or too high

        """
        if self._nchannels != 1:
            raise ChannelIndexError(self._nchannels)
        if isinstance(order, int) is False:
            raise TypeError("Expected an order of type int. Got {} instead.".format(type(order)))
        samples = self._unpack_samples()
        if order < 0 or order >= len(samples):
            raise ValueError("order {} out of range for {} samples".format(order, len(samples)))

        return [AudioFrames._dot(samples, samples[lag:]) for lag in range(order + 1)]

    # -----------------------------------------------------------------------
    # Getters returning frames, as bytes.
    # -----------------------------------------------------------------------

    def get_frames(self) -> bytes:
        """Return the stored frames."""
        return self._frames

    # -----------------------------------------------------------------------

    def byteswap(self) -> bytes:
        """Convert big-endian samples to little-endian and vice versa.

        :return: (bytes) byte-swapped frames

        """
        if self._sampwidth == 1:
            return bytes(self._frames)
        result = bytearray()
        for i in range(0, len(self._frames), self._sampwidth):
            result.extend(reversed(self._frames[i:i + self._sampwidth]))
        return bytes(result)

    # -----------------------------------------------------------------------

    def findfactor(self, reference: AudioFrames) -> float:
        """Return factor F such that rms(add(self, mul(reference, -F))) is minimal.

        Estimates the factor by which reference should be multiplied to best
        match self. Only valid for sampwidth=2 (16-bit) mono fragments of equal
        length.

        :param reference: (AudioFrames) reference fragment
        :return: (float) scaling factor
        :raises: SampleWidthError: if sampwidth != 2

        """
        if self._sampwidth != 2:
            raise SampleWidthError(self._sampwidth)
        s1 = self._unpack_samples()
        s2 = reference._unpack_samples()
        sum_ri_2 = sum(r * r for r in s2)
        if sum_ri_2 < 1e-10:
            return 0.0
        return sum(a * r for a, r in zip(s1, s2)) / sum_ri_2

    # -----------------------------------------------------------------------

    def reverse(self) -> bytes:
        """Return a fragment with all samples in reverse order.

        :return: (bytes) reversed frames

        """
        samples = self._unpack_samples()
        return self._pack_samples(samples[::-1])

    # -----------------------------------------------------------------------

    def mul(self, factor: float) -> bytes:
        """Return frames for which all samples are multiplied by factor.

        All samples in the original frames are multiplied by the floating-point
        value factor. Samples are truncated in case of overflow. The results are
        rounded down to the nearest integer.

        :param factor: (float) the factor which will be applied to each sample.
        :return: (bytes) converted frames

        """
        if len(self._frames) == 0:
            return b""
        factor = float(factor)
        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        samples = self._unpack_samples()
        out = [max(val_min, min(val_max, math.floor(s * factor))) for s in samples]
        return self._pack_samples(out)

    # -----------------------------------------------------------------------

    def bias(self, value: int) -> bytes:
        """Return frames that is the original ones with a bias added to each sample.

        All samples in the original frames are summed with the given value.
        Samples are truncated in case of overflow.

        :param value: (int) the bias which will be applied to each sample.
        :return: (str) converted frames

        """
        if len(self._frames) == 0:
            return b""
        value = int(value)
        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        samples = self._unpack_samples()
        out = [max(val_min, min(val_max, s + value)) for s in samples]
        return self._pack_samples(out)

    # -----------------------------------------------------------------------

    def pre_emphasis(self, coefficient: float = 0.97) -> bytes:
        """Return frames after a first-order high-pass filter.

        The previous sample, multiplied by the coefficient, is subtracted from
        each sample. The first sample is unchanged. The high frequencies of a
        voiced speech have less energy than the low ones: this filter is
        compensating for it.
        Samples are truncated in case of overflow. self must have nchannels=1.

        :param coefficient: (float) Weight of the previous sample, ranging [0; 1]
        :return: (bytes) converted frames
        :raises: ChannelIndexError: if nchannels != 1
        :raises: TypeError: if coefficient is not a number
        :raises: ValueError: if coefficient is out of range

        """
        if self._nchannels != 1:
            raise ChannelIndexError(self._nchannels)
        if isinstance(coefficient, (int, float)) is False:
            raise TypeError("Expected a coefficient of type float. Got {} instead.".format(type(coefficient)))
        if coefficient < 0. or coefficient > 1.:
            raise ValueError("Expected a coefficient ranging [0; 1]. Got {} instead.".format(coefficient))
        if len(self._frames) == 0:
            return b""

        samples = self._unpack_samples()
        out = [samples[0]]
        for i in range(1, len(samples)):
            out.append(samples[i] - (coefficient * samples[i - 1]))

        return self._pack_values(out)

    # -----------------------------------------------------------------------

    def hamming(self) -> bytes:
        """Return frames multiplied by a symmetric Hamming window.

        self must have nchannels=1.

        :return: (bytes) converted frames
        :raises: ChannelIndexError: if nchannels != 1

        """
        if self._nchannels != 1:
            raise ChannelIndexError(self._nchannels)
        samples = self._unpack_samples()
        # The window of a single sample is its center, which is 1.
        if len(samples) < 2:
            return self._frames

        step = 2. * math.pi / (len(samples) - 1)
        out = list()
        for i, sample in enumerate(samples):
            out.append(sample * (0.54 - (0.46 * math.cos(step * i))))

        return self._pack_values(out)

    # -----------------------------------------------------------------------

    def change_sampwidth(self, size: int) -> bytes:
        """Return frames with the given number of bytes.

        :param size: (int) new sample width of the frames.
            (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)
        :return: (bytes) converted frames

        """
        if size not in (1, 2, 4):
            raise SampleWidthError(size)
        samples = self._unpack_samples()
        shift_in = (4 - self._sampwidth) * 8   # normalise to 32 bits
        shift_out = {1: 24, 2: 16, 4: 0}[size]  # truncate to target width
        fmt_char = _FMT_CHAR[size]
        n = len(samples)
        out = [(s << shift_in) >> shift_out for s in samples]
        return struct.pack('<%d%s' % (n, fmt_char), *out)

    # -----------------------------------------------------------------------

    def resample(self, in_rate: int, out_rate: int = 16000) -> bytes:
        """Return re-sampled frames with the given new framerate.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to
        :return: (bytes) the resampled audio frames.
        :raise: FrameRateError: invalid given in_rate
        :raise: FrameRateError: invalid given out_rate

        """
        if len(self._frames) == 0:
            return b""
        in_rate = int(in_rate)
        out_rate = int(out_rate)
        if in_rate < 8000:
            raise FrameRateError(in_rate)
        if out_rate < 8000:
            raise FrameRateError(out_rate)
        if in_rate == out_rate:
            return self._frames

        return self._re_sample(in_rate, out_rate)

    # -----------------------------------------------------------------------

    # Number of zero-crossings of the polyphase filter on each of its sides
    _POLY_ZEROS = 10

    # Shape of the Kaiser window which is applied to the polyphase filter
    _POLY_BETA = 5.

    # The polyphase filters which were already created. The coefficients depend
    # on the rates only, and they are used for all the segments of an audio.
    _POLY_FILTERS = dict()

    # -----------------------------------------------------------------------

    def resample_poly(self, in_rate: int, out_rate: int = 16000) -> bytes:
        """Return re-sampled frames, with a low-pass polyphase filter.

        The frequencies higher than the half of the lowest rate can't be
        represented by the re-sampled frames. They are removed by the filter,
        while resample() adds them to the lower frequencies. This method is
        then relevant for a spectral analysis.

        The filter has no delay: the re-sampled frames are synchronized with
        the original ones.
        Samples are truncated in case of overflow. self must have nchannels=1.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to
        :return: (bytes) the resampled audio frames.
        :raises: ChannelIndexError: if nchannels != 1
        :raises: FrameRateError: invalid given in_rate
        :raises: FrameRateError: invalid given out_rate

        """
        if self._nchannels != 1:
            raise ChannelIndexError(self._nchannels)
        in_rate = int(in_rate)
        out_rate = int(out_rate)
        if in_rate < 8000:
            raise FrameRateError(in_rate)
        if out_rate < 8000:
            raise FrameRateError(out_rate)
        if len(self._frames) == 0:
            return b""
        if in_rate == out_rate:
            return self._frames

        gcd_rates = gcd(in_rate, out_rate)
        up = out_rate // gcd_rates
        down = in_rate // gcd_rates
        coefficients = AudioFrames._get_poly_filter(up, down)
        half_len = len(coefficients) // 2
        samples = self._unpack_samples()
        in_nsamples = len(samples)
        out_nsamples = math.ceil(in_nsamples * up / down)

        # The samples are virtually up-sampled by adding zeros between them.
        # The filter is centered on the position of each re-sampled value. Only
        # the original samples are relevant: there's one of them every "up"
        # coefficients of the filter.
        out = list()
        for i in range(out_nsamples):
            last_position = (i * down) + half_len
            first_position = (i * down) - half_len
            first_sample = max(0, math.ceil(first_position / up))
            last_sample = min(in_nsamples - 1, last_position // up)

            weights = coefficients[last_position - (first_sample * up)::-up]
            out.append(AudioFrames._dot(samples[first_sample:last_sample + 1], weights))

        return self._pack_values(out)

    # -----------------------------------------------------------------------

    @staticmethod
    def _get_poly_filter(up: int, down: int) -> list:
        """Return the coefficients of the polyphase filter of the given factors.

        :param up: (int) Up-sampling factor
        :param down: (int) Down-sampling factor
        :return: (list of float) An odd number of coefficients

        """
        if (up, down) not in AudioFrames._POLY_FILTERS:
            AudioFrames._POLY_FILTERS[(up, down)] = AudioFrames._create_poly_filter(up, down)

        return AudioFrames._POLY_FILTERS[(up, down)]

    # -----------------------------------------------------------------------

    @staticmethod
    def _create_poly_filter(up: int, down: int) -> list:
        """Create the low-pass polyphase filter of the given factors.

        It is the sinc function of the cutoff frequency, truncated by a Kaiser
        window. The sum of the coefficients is "up", in order to compensate for
        the zeros of the up-sampled signal.

        :param up: (int) Up-sampling factor
        :param down: (int) Down-sampling factor
        :return: (list of float) An odd number of coefficients

        """
        cutoff = 1. / max(up, down)
        half_len = AudioFrames._POLY_ZEROS * max(up, down)
        highest = AudioFrames._bessel(AudioFrames._POLY_BETA)

        coefficients = list()
        for i in range(-half_len, half_len + 1):
            angle = math.pi * cutoff * i
            sinc = 1.
            if i != 0:
                sinc = math.sin(angle) / angle

            position = i / half_len
            shape = AudioFrames._POLY_BETA * math.sqrt(1. - (position * position))
            window = AudioFrames._bessel(shape) / highest
            coefficients.append(sinc * window)

        gain = up / sum(coefficients)

        return [coefficient * gain for coefficient in coefficients]

    # -----------------------------------------------------------------------

    @staticmethod
    def _bessel(value: float) -> float:
        """Return the modified Bessel function of the first kind, of order 0.

        It is the sum of a series: the terms are added until they are too small
        to change the result.

        :param value: (float)
        :return: (float)

        """
        total = 1.
        term = 1.
        rank = 1
        while total + term != total:
            term *= (value / (2. * rank)) ** 2
            total += term
            rank += 1

        return total

    # -----------------------------------------------------------------------

    def _re_sample(self, in_rate: int, out_rate: int) -> bytes:
        """Do re-sampling, or not if in a not implemented condition.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to
        :return: (bytes) the resampled audio frames.

        """
        # ... from a sequence of in_n input samples, out_n will be generated.
        # The number of samples is the one of each channel.
        in_nsamples = len(self) // self._nchannels
        out_nsamples = math.ceil(in_nsamples * out_rate / in_rate)

        # Handle the case of empty input
        if in_nsamples == 0:
            return b""

        if AudioFrames._re_sample_valid_16kHz_rates(in_rate, out_rate) is False:
            frames_out = self._ratecv(in_rate, out_rate, in_nsamples, out_nsamples)
        else:
            try:
                frames_out = self._re_sample_channels(in_rate, out_rate, in_nsamples, out_nsamples)
            except NotImplementedError:
                frames_out = self._ratecv(in_rate, out_rate, in_nsamples, out_nsamples)

        return b"".join(frames_out)

    # -----------------------------------------------------------------------

    def _re_sample_channels(self, in_rate: int, out_rate: int, in_nsamples: int, out_nsamples: int) -> list:
        """Do re-sampling of each channel to 16kHz from a multiple.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to (expected 16kHz)
        :param in_nsamples: (int) The number of samples of a channel
        :param out_nsamples: (int) The number of re-sampled samples of a channel
        :return: (list of bytes) Resampled audio frames, one bytes object per output sample

        """
        samples = self._unpack_samples()
        channels = list()
        for chan in range(self._nchannels):
            frames = self._pack_samples(samples[chan::self._nchannels])
            audio = AudioFrames(frames, self._sampwidth, 1)
            channels.append(audio._re_sample_for_down16kHz(in_rate, out_rate, in_nsamples, out_nsamples))

        return [frame for frames in zip(*channels) for frame in frames]

    # -----------------------------------------------------------------------

    def _ratecv(self, in_rate: int, out_rate: int, in_nsamples: int, out_nsamples: int, state: tuple | None = None,
                weightA: int = 1, weightB: int = 0) -> list:
        """Interpolate input samples to produce output samples.

        Pure-Python implementation of the audioop.ratecv algorithm.
        Samples are linearly interpolated from in_rate to out_rate.
        A simple digital filter is applied using weightA and weightB.

        The first output frame is the first input one. The number of output
        frames depends on the rates only: in_nsamples and out_nsamples are
        only checked.

        :param in_rate: (int) Input sample rate in Hz
        :param out_rate: (int) Output sample rate in Hz
        :param in_nsamples: (int) Total number of input samples per channel
        :param out_nsamples: (int) Desired number of output samples per channel
        :param state: (tuple or None) Filter state from a previous call; None to start fresh
        :param weightA: (int) Filter weight A (>= 1)
        :param weightB: (int) Filter weight B (>= 0)
        :return: (list of bytes) Resampled audio frames, one bytes object per output sample

        """
        if in_rate*out_rate*in_nsamples*out_nsamples == 0:
            raise ValueError("Unexpected zero rate.")
        # Validate input parameters
        if weightA < 1 or weightB < 0:
            raise ValueError("weightA should be >= 1, weightB should be >= 0")

        # Divide in_rate and out_rate by their greatest common divisor. But do not overflow.
        gcd_rates = gcd(in_rate, out_rate)
        in_n = in_rate // gcd_rates
        out_n = out_rate // gcd_rates

        # Calculate the number of bytes per frame and the fragment length
        bytes_per_frame = self._sampwidth * self._nchannels
        if len(self._frames) % bytes_per_frame != 0:
            raise ValueError("Fragment is not a whole number of frames")

        # Samples are normalized to 32 bits, in order to interpolate with the
        # same precision for any sample width.
        shift = (4 - self._sampwidth) * 8
        samples = [sample << shift for sample in self._unpack_samples()]

        # Initialize the state (if provided)
        if state is None:
            prev_i = [0] * self._nchannels
            cur_i = [0] * self._nchannels
        else:
            if not isinstance(state, tuple):
                raise TypeError("State must be a tuple or None")
            if len(state) != self._nchannels:
                raise ValueError("State tuple size must match number of channels")
            prev_i, cur_i = zip(*state)
            prev_i = [sample << shift for sample in prev_i]
            cur_i = [sample << shift for sample in cur_i]

        # Process the frames. An output frame is created each time the
        # accumulator is not negative.
        output_frames = list()
        d_accumulator = -out_n
        for i in range(0, len(samples), self._nchannels):
            # Update state
            for chan in range(self._nchannels):
                prev_i[chan] = cur_i[chan]
                # Simple filtering: implements a simple digital filter
                cur_i[chan] = int((weightA * samples[i + chan] + weightB * prev_i[chan]) / (weightA + weightB))
            d_accumulator += out_n

            while d_accumulator >= 0:
                for chan in range(self._nchannels):
                    # Linear interpolation of samples
                    val = int((prev_i[chan] * d_accumulator + cur_i[chan] * (out_n - d_accumulator)) / out_n)
                    output_frames.append(self.__sample_to_frame(val >> shift))
                d_accumulator -= in_n

        return output_frames

    # -----------------------------------------------------------------------

    @staticmethod
    def _re_sample_valid_16kHz_rates(in_rate: int, out_rate: int) -> bool:
        """Check if given frame rates are supported for simple re-sampling.

        :return: (bool) False if interpolation needed

        """
        if in_rate < out_rate:
            return False
        if out_rate != 16000:
            return False
        if in_rate not in (192000, 96000, 48000, 32000, 16000):
            return False
        return True

    # -----------------------------------------------------------------------

    def _re_sample_for_down16kHz(self, in_rate: int, out_rate: int, in_nsamples: int, out_nsamples: int) -> list:
        """Do re-sampling to 16kHz from a multiple.

        Get actual frames, turn into samples, and reduce into the new expected
        number of samples. Implemented solution algorithm is:

        1. add "in_n" samples into a buffer from frames;
        2. reduce the buffer to "out_n" samples;
        3. Go to 1. until the end of the frames is reached.

        :param in_rate: (int) The original sample rate of the audio frames
        :param out_rate: (int) The desired sample rate to resample the audio frames to (expected 16kHz)
        :param in_nsamples: (int) The number of samples required for re-sampling
        :param out_nsamples: (int) The number of re-sampled samples
        :return: (bytes) the resampled audio frames.

        """
        # Divide in_rate and out_rate by their greatest common divisor. But do not overflow.
        gcd_rates = gcd(in_rate, out_rate)
        in_n = in_rate // gcd_rates
        in_n = min(in_n, in_nsamples)
        out_n = out_rate // gcd_rates
        out_n = min(out_n, out_nsamples)

        # Create the output list of frames, filled with 0 values.
        zero_byte = b"\x00" * self._sampwidth
        size_frames = [zero_byte] * out_nsamples

        # Bulk-unpack all samples once instead of per-sample get_sample() calls.
        all_samples = self._unpack_samples()

        in_buffer = [0] * in_n
        cur_n = 0
        i = 0
        while i < in_nsamples:
            # Fill-in buffer. Get sample from frames.
            in_buffer[cur_n] = all_samples[i]
            cur_n = cur_n + 1
            i = i + 1

            # It's time to down-sample the content of the buffer.
            if cur_n == in_n or i == in_nsamples:
                if cur_n == in_n and in_n % out_n == 0:
                    # The input buffer is full.
                    out_buffer = self._down_sample(in_buffer, out_n)
                else:
                    # if not enough initial number of samples
                    while in_n % out_n != 0:
                        in_n += 1
                        in_buffer.append(in_buffer[cur_n - 1])
                    # It's not a full buffer because it's the last one.
                    while cur_n < in_n:
                        in_buffer[cur_n] = in_buffer[cur_n-1]
                        cur_n = cur_n + 1
                        i = i + 1
                    out_buffer = self._down_sample(in_buffer, out_n)
                # Store the content of down_buffer into the new list of frames
                for x in range(len(out_buffer)):
                    val = out_buffer[x]
                    size_frames[(i//in_n)-1+x] = self.__sample_to_frame(val)

                cur_n = 0

        return size_frames

    # -----------------------------------------------------------------------

    @staticmethod
    def _down_sample(samples: list, n: int) -> list:
        """Reduce the given samples to n items.

        Requires len(samples) to be divisible by n.

        :param samples: (list) List of sample values
        :param n: (int) Number of expected sample values in the returned list
        :return: (list) Reduced list of samples

        """
        if len(samples) % n == 0:
            down = [0] * n
            # One sample over x is kept. No approximation needed.
            step = len(samples) // n
            buffer = []
            cur = 0
            for i in range(len(samples) + 1):
                if len(buffer) == step:
                    # Full buffer is full.
                    # --> interpolation method is 'average' ...
                    down[cur] = int(sum(buffer) / len(buffer))
                    buffer = []
                    cur = cur + 1
                if i < len(samples):
                    buffer.append(samples[i])
        else:
            raise NotImplementedError("Down-sample is not applicable {:d}%{:d} != 0."
                                      "".format(len(samples), n))
        return down

    # -----------------------------------------------------------------------
    # New in audioopy-1.2
    # -----------------------------------------------------------------------

    def add(self, other: AudioFrames) -> bytes:
        """Return the sum of two fragments sample by sample, with clipping.

        Both fragments must have the same sampwidth and the same number of
        samples. Samples are clipped (not wrapped) on overflow.

        :param other: (AudioFrames) fragment to add
        :return: (bytes) resulting frames

        """
        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        s1 = self._unpack_samples()
        s2 = other._unpack_samples()
        out = [max(val_min, min(val_max, a + b)) for a, b in zip(s1, s2)]
        return self._pack_samples(out)

    # -----------------------------------------------------------------------

    def avgpp(self) -> int:
        """Return the average peak-to-peak value of all samples.

        Finds all local extrema and averages the absolute distances between
        consecutive ones, matching the behaviour of audioop.avgpp.

        :return: (int) average peak-to-peak amplitude, or 0 if flat/empty.

        """
        samples = self._unpack_samples()
        n = len(samples)
        if n < 2:
            return 0
        prevval = samples[0]
        # There's no previous difference: the first sample is not an extremum.
        prevdiff = 0
        prevextreme = 0
        prevextreme_valid = False
        total = 0.0
        count = 0
        for val in samples[1:]:
            diff = val - prevval
            if diff * prevdiff < 0:
                extreme = prevval
                if prevextreme_valid:
                    total += abs(extreme - prevextreme)
                    count += 1
                prevextreme = extreme
                prevextreme_valid = True
            prevval = val
            if diff != 0:
                prevdiff = diff
        return int(total / count) if count else 0

    # -----------------------------------------------------------------------

    def maxpp(self) -> int:
        """Return the maximum peak-to-peak value of all samples.

        Finds all local extrema and returns the maximum absolute distance
        between consecutive ones, matching the behaviour of audioop.maxpp.

        :return: (int) maximum peak-to-peak amplitude, or 0 if flat/empty.

        """
        samples = self._unpack_samples()
        n = len(samples)
        if n < 2:
            return 0
        prevval = samples[0]
        # There's no previous difference: the first sample is not an extremum.
        prevdiff = 0
        prevextreme = 0
        prevextreme_valid = False
        max_pp = 0
        for val in samples[1:]:
            diff = val - prevval
            if diff * prevdiff < 0:
                extreme = prevval
                if prevextreme_valid:
                    pp = abs(extreme - prevextreme)
                    if pp > max_pp:
                        max_pp = pp
                prevextreme = extreme
                prevextreme_valid = True
            prevval = val
            if diff != 0:
                prevdiff = diff
        return max_pp

    # -----------------------------------------------------------------------

    def findfit(self, reference: AudioFrames) -> tuple:
        """Find the best position where reference fits within self.

        Uses a sliding-window least-squares criterion: the error is divided by
        the energy of the window, in order to not prefer the low volumes. Only
        valid for sampwidth=2 (16-bit) mono fragments where
        len(self) >= len(reference). The silences are ignored.

        :param reference: (AudioFrames) the reference fragment to search for
        :return: (int, float) (offset, factor) — sample index of the best
            match and the corresponding scaling factor.
        :raises: SampleWidthError: if sampwidth != 2

        """
        if self._sampwidth != 2:
            raise SampleWidthError(self._sampwidth)
        s_frag = self._unpack_samples()
        s_ref = reference._unpack_samples()
        n_frag = len(s_frag)
        n_ref = len(s_ref)
        if n_ref == 0 or n_frag < n_ref:
            return (0, 0.0)
        sum_ri_2 = sum(r * r for r in s_ref)
        if sum_ri_2 < 1e-10:
            return (0, 0.0)
        best_offset = 0
        best_error = float('inf')
        best_factor = 0.0
        for i in range(n_frag - n_ref + 1):
            window = s_frag[i:i + n_ref]
            sum_aij_2 = sum(a * a for a in window)
            if sum_aij_2 == 0:
                # The error of a silence is undefined
                continue
            sum_aij_ri = sum(a * r for a, r in zip(window, s_ref))
            factor = sum_aij_ri / sum_ri_2
            error = (sum_aij_2 * sum_ri_2 - sum_aij_ri * sum_aij_ri) / sum_aij_2
            if error < best_error:
                best_error = error
                best_offset = i
                best_factor = factor
        return (best_offset, best_factor)

    # -----------------------------------------------------------------------

    def findmax(self, length: int) -> int:
        """Find the slice of length samples with maximum energy.

        Uses a sliding window with O(n) incremental updates. Only valid for
        sampwidth=2 (16-bit) mono fragments.

        :param length: (int) number of samples in the search window
        :return: (int) sample offset of the start of the max-energy window
        :raises: SampleWidthError: if sampwidth != 2
        :raises: ValueError: if length is out of range

        """
        if self._sampwidth != 2:
            raise SampleWidthError(self._sampwidth)
        samples = self._unpack_samples()
        n = len(samples)
        length = int(length)
        if length <= 0 or n < length:
            raise ValueError("length {} out of range for {} samples".format(length, n))
        energy = sum(s * s for s in samples[:length])
        best_energy = energy
        best_offset = 0
        for i in range(1, n - length + 1):
            energy += samples[i + length - 1] ** 2 - samples[i - 1] ** 2
            if energy > best_energy:
                best_energy = energy
                best_offset = i
        return best_offset

    # -----------------------------------------------------------------------

    def tomono(self, lfactor: float, rfactor: float) -> bytes:
        """Convert stereo frames to a mono fragment.

        Each output sample = left * lfactor + right * rfactor, clipped and
        rounded down to the nearest integer.
        self must have nchannels=2.

        :param lfactor: (float) factor applied to the left channel
        :param rfactor: (float) factor applied to the right channel
        :return: (bytes) mono frames
        :raises: ChannelIndexError: if nchannels != 2

        """
        if self._nchannels != 2:
            raise ChannelIndexError(self._nchannels)
        lfactor = float(lfactor)
        rfactor = float(rfactor)
        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        samples = self._unpack_samples()
        n = len(samples) // 2
        fmt_char = _FMT_CHAR[self._sampwidth]
        out = [math.floor(max(val_min, min(val_max, samples[i * 2] * lfactor + samples[i * 2 + 1] * rfactor)))
               for i in range(n)]
        return struct.pack('<%d%s' % (n, fmt_char), *out)

    # -----------------------------------------------------------------------

    def tostereo(self, lfactor: float, rfactor: float) -> bytes:
        """Convert mono frames to a stereo fragment.

        Left = sample * lfactor, Right = sample * rfactor, both clipped and
        rounded down to the nearest integer.
        self must have nchannels=1.

        :param lfactor: (float) factor applied to produce the left channel
        :param rfactor: (float) factor applied to produce the right channel
        :return: (bytes) interleaved stereo frames (L, R, L, R, …)
        :raises: ChannelIndexError: if nchannels != 1

        """
        if self._nchannels != 1:
            raise ChannelIndexError(self._nchannels)
        lfactor = float(lfactor)
        rfactor = float(rfactor)
        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        samples = self._unpack_samples()
        fmt_char = _FMT_CHAR[self._sampwidth]
        n = len(samples)
        out = [0] * (n * 2)
        for i, s in enumerate(samples):
            out[i * 2] = math.floor(max(val_min, min(val_max, s * lfactor)))
            out[i * 2 + 1] = math.floor(max(val_min, min(val_max, s * rfactor)))
        return struct.pack('<%d%s' % (n * 2, fmt_char), *out)

    # -----------------------------------------------------------------------
    # µ-law codec (ITU-T G.711)
    # -----------------------------------------------------------------------

    _ULAW_BIAS = 0x84
    _ULAW_CLIP = 32635

    @staticmethod
    def _val_seg(val: int) -> int:
        """Return the G.711 segment number for a-law and µ-law encoding."""
        r = 0
        val >>= 7  # skip the low 7 bits (quantisation bits)
        if val & 0xF0:
            val >>= 4
            r += 4
        if val & 0x0C:
            val >>= 2
            r += 2
        if val & 0x02:
            r += 1
        return r

    # -----------------------------------------------------------------------

    def lin2ulaw(self) -> bytes:
        """Encode 16-bit linear PCM samples to µ-law (G.711), 1 byte per sample.

        :return: (bytes) µ-law encoded data
        :raises: SampleWidthError: if sampwidth != 2

        """
        if self._sampwidth != 2:
            raise SampleWidthError(self._sampwidth)
        samples = struct.unpack('<%dh' % (len(self._frames) // 2), self._frames)
        n = len(samples)
        result = bytearray(n)
        for i, pcm in enumerate(samples):
            # Only the 14 highest bits are encoded
            pcm = (pcm >> 2) << 2
            if pcm < 0:
                pcm = self._ULAW_BIAS - pcm
                mask = 0x7F
            else:
                pcm += self._ULAW_BIAS
                mask = 0xFF
            if pcm > self._ULAW_CLIP:
                pcm = self._ULAW_CLIP
            seg = self._val_seg(pcm)
            uval = 0x7F if seg >= 8 else (seg << 4) | ((pcm >> (seg + 3)) & 0x0F)
            result[i] = uval ^ mask
        return bytes(result)

    # -----------------------------------------------------------------------

    def ulaw2lin(self, out_sampwidth: int = 2) -> bytes:
        """Decode µ-law (G.711) bytes to linear PCM.

        self must contain raw µ-law data (1 encoded byte per sample).

        :param out_sampwidth: (int) output sample width (1, 2 or 4)
        :return: (bytes) linear PCM frames
        :raises: SampleWidthError: if out_sampwidth is invalid

        """
        if out_sampwidth not in (1, 2, 4):
            raise SampleWidthError(out_sampwidth)
        fmt_char = _FMT_CHAR[out_sampwidth]
        n = len(self._frames)
        out = [0] * n
        for i in range(n):
            u_val = (~self._frames[i]) & 0xFF
            t = ((u_val & 0x0F) << 3) + self._ULAW_BIAS
            t <<= (u_val & 0x70) >> 4
            linear = self._ULAW_BIAS - t if (u_val & 0x80) else t - self._ULAW_BIAS
            if out_sampwidth == 1:
                out[i] = max(-128, min(127, linear >> 8))
            elif out_sampwidth == 2:
                out[i] = max(-32768, min(32767, linear))
            else:
                out[i] = linear << 16
        return struct.pack('<%d%s' % (n, fmt_char), *out)

    # -----------------------------------------------------------------------
    # a-law codec (ITU-T G.711)
    # -----------------------------------------------------------------------

    def lin2alaw(self) -> bytes:
        """Encode 16-bit linear PCM samples to a-law (G.711), 1 byte per sample.

        :return: (bytes) a-law encoded data
        :raises: SampleWidthError: if sampwidth != 2

        """
        if self._sampwidth != 2:
            raise SampleWidthError(self._sampwidth)
        samples = struct.unpack('<%dh' % (len(self._frames) // 2), self._frames)
        n = len(samples)
        result = bytearray(n)
        for i, pcm in enumerate(samples):
            if pcm >= 0:
                mask = 0xD5
            else:
                mask = 0x55
                pcm = -pcm - 1
            seg = self._val_seg(pcm)
            # Only the 13 highest bits are encoded
            pcm >>= 3
            if seg >= 8:
                aval = 0x7F
            elif seg < 2:
                aval = (seg << 4) | ((pcm >> 1) & 0x0F)
            else:
                aval = (seg << 4) | ((pcm >> seg) & 0x0F)
            result[i] = aval ^ mask
        return bytes(result)

    # -----------------------------------------------------------------------

    def alaw2lin(self, out_sampwidth: int = 2) -> bytes:
        """Decode a-law (G.711) bytes to linear PCM.

        self must contain raw a-law data (1 encoded byte per sample).

        :param out_sampwidth: (int) output sample width (1, 2 or 4)
        :return: (bytes) linear PCM frames
        :raises: SampleWidthError: if out_sampwidth is invalid

        """
        if out_sampwidth not in (1, 2, 4):
            raise SampleWidthError(out_sampwidth)
        fmt_char = _FMT_CHAR[out_sampwidth]
        n = len(self._frames)
        out = [0] * n
        for i in range(n):
            a_val = self._frames[i] ^ 0x55
            t = (a_val & 0x0F) << 4
            seg = (a_val & 0x70) >> 4
            if seg == 0:
                t += 8
            elif seg == 1:
                t += 0x108
            else:
                t = (t + 0x108) << (seg - 1)
            linear = t if (a_val & 0x80) else -t
            if out_sampwidth == 1:
                out[i] = max(-128, min(127, linear >> 8))
            elif out_sampwidth == 2:
                out[i] = max(-32768, min(32767, linear))
            else:
                out[i] = linear << 16
        return struct.pack('<%d%s' % (n, fmt_char), *out)

    # -----------------------------------------------------------------------
    # IMA/DVI ADPCM codec
    # -----------------------------------------------------------------------

    _ADPCM_STEP_TABLE = (
        7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34,
        37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
        157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494,
        544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552,
        1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026,
        4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442,
        11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623,
        27086, 29794, 32767,
    )
    _ADPCM_INDEX_TABLE = (-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8)

    @staticmethod
    def _adpcm_quantize(diff: int, step: int) -> tuple:
        """Encode a magnitude difference to a 3-bit delta and predicted step.

        :return: (int, int) (delta, vpdiff) where delta is 3-bit (0-7).

        """
        delta = 0
        vpdiff = step >> 3
        if diff >= step:
            delta |= 4
            diff -= step
            vpdiff += step
        step >>= 1
        if diff >= step:
            delta |= 2
            diff -= step
            vpdiff += step
        step >>= 1
        if diff >= step:
            delta |= 1
            vpdiff += step
        return delta, vpdiff

    @staticmethod
    def _adpcm_reconstruct(delta: int, step: int) -> int:
        """Reconstruct a predicted step from a 3-bit delta magnitude."""
        vpdiff = step >> 3
        if delta & 4:
            vpdiff += step
        if delta & 2:
            vpdiff += step >> 1
        if delta & 1:
            vpdiff += step >> 2
        return vpdiff

    # -----------------------------------------------------------------------

    def lin2adpcm(self, state: tuple | None = None) -> tuple:
        """Encode 16-bit linear PCM to 4-bit IMA/DVI ADPCM.

        Two nibbles are packed per output byte (low nibble first). Only valid
        for sampwidth=2 (16-bit) mono frames.

        :param state: (tuple) (valpred, index) encoder state, or None.
        :return: (bytes, tuple) encoded bytes and updated (valpred, index).
        :raises: SampleWidthError: if sampwidth != 2

        """
        if self._sampwidth != 2:
            raise SampleWidthError(self._sampwidth)
        valpred, index = state if state is not None else (0, 0)
        index = max(0, min(88, index))
        samples = struct.unpack('<%dh' % (len(self._frames) // 2), self._frames)
        n = len(samples)
        result = bytearray((n + 1) // 2)
        outputbuffer = 0
        bufferstep = False  # False = buffer low nibble; True = pack and flush
        out_idx = 0
        for pcm in samples:
            diff = pcm - valpred
            sign = 8 if diff < 0 else 0
            delta, vpdiff = self._adpcm_quantize(abs(diff), self._ADPCM_STEP_TABLE[index])
            valpred = max(-32768, min(32767, valpred + (vpdiff if not sign else -vpdiff)))
            index = max(0, min(88, index + self._ADPCM_INDEX_TABLE[delta]))
            bufferstep = not bufferstep
            if bufferstep:
                outputbuffer = delta | sign
            else:
                result[out_idx] = outputbuffer | ((delta | sign) << 4)
                out_idx += 1
        if bufferstep:
            result[out_idx] = outputbuffer
        return bytes(result), (valpred, index)

    # -----------------------------------------------------------------------

    def adpcm2lin(self, out_sampwidth: int = 2, state: tuple | None = None) -> tuple:
        """Decode 4-bit IMA/DVI ADPCM bytes to linear PCM.

        Each input byte contains two 4-bit nibbles (low nibble first).
        self must contain raw ADPCM data.

        :param out_sampwidth: (int) output sample width (must be 2)
        :param state: (tuple) (valpred, index) decoder state, or None.
        :return: (bytes, tuple) decoded PCM frames and updated (valpred, index).
        :raises: SampleWidthError: if out_sampwidth != 2

        """
        if out_sampwidth != 2:
            raise SampleWidthError(out_sampwidth)
        valpred, index = state if state is not None else (0, 0)
        index = max(0, min(88, index))
        n = len(self._frames)
        out = [0] * (n * 2)
        out_idx = 0
        for i in range(n):
            byte = self._frames[i]
            for shift in (0, 4):
                delta = (byte >> shift) & 0x0F
                step = self._ADPCM_STEP_TABLE[index]
                vpdiff = self._adpcm_reconstruct(delta, step)
                valpred = max(-32768, min(32767, valpred + (vpdiff if not (delta & 8) else -vpdiff)))
                index = max(0, min(88, index + self._ADPCM_INDEX_TABLE[delta]))
                out[out_idx] = valpred
                out_idx += 1
        return struct.pack('<%dh' % len(out), *out), (valpred, index)

    # -----------------------------------------------------------------------
    # Private.
    # -----------------------------------------------------------------------

    def _unpack_samples(self) -> tuple:
        """Bulk-unpack all samples from _frames in a single C-level call.

        :return: (tuple of int) all sample values

        """
        n = len(self._frames) // self._sampwidth
        return struct.unpack('<%d%s' % (n, _FMT_CHAR[self._sampwidth]), self._frames)

    # -----------------------------------------------------------------------

    def _pack_samples(self, samples: list | tuple) -> bytes:
        """Bulk-pack sample values into bytes in a single C-level call.

        :param samples: (sequence of int) sample values matching self._sampwidth
        :return: (bytes)

        """
        n = len(samples)
        return struct.pack('<%d%s' % (n, _FMT_CHAR[self._sampwidth]), *samples)

    # -----------------------------------------------------------------------

    def _pack_values(self, values: list) -> bytes:
        """Turn the given values into samples and pack them into bytes.

        The decimals are removed, and the values are truncated in case of
        overflow.

        :param values: (sequence of int|float) a value for each sample
        :return: (bytes)

        """
        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)

        return self._pack_samples([max(val_min, min(val_max, int(value))) for value in values])

    # -----------------------------------------------------------------------

    @staticmethod
    def _dot(values: list | tuple, others: list | tuple) -> int | float:
        """Return the sum of the products of the values of two sequences.

        The additional values of the longest sequence are ignored.

        :param values: (sequence of int|float)
        :param others: (sequence of int|float)
        :return: (int|float)

        """
        return sum([value * other for value, other in zip(values, others)])

    # -----------------------------------------------------------------------

    def __frame_to_sample(self, frame: bytes) -> int:
        """Unpack a frame into its sample value.

        Make no distinction between mono and stereo frames.

        :param frame: (bytes) Frames with a length equal to the sample width (1, 2 or 4).
        :raise: SampleWidthError: if len(frame) != sample width
        :return: (int) value or 0

        """
        if self._sampwidth == 2 and len(frame) == 2:
            return struct.unpack("<%uh" % 1, frame)[0]
        elif self._sampwidth == 1 and len(frame) == 1:
            return struct.unpack("<%ub" % 1, frame)[0]
        elif self._sampwidth == 4 and len(frame) == 4:
            return struct.unpack("<%ul" % 1, frame)[0]
        raise SampleWidthError(len(frame))

    # -----------------------------------------------------------------------

    def __sample_to_frame(self, sample: int) -> bytes:
        """Pack a sample value into a frame.

        Make no distinction between mono and stereo frames.

        :param sample: Sample value
        :return: (bytes) Frame

        """
        if isinstance(sample, int) is False:
            raise TypeError("Given sample must be an integer. Got {}".format(type(sample)))
        if self._sampwidth == 2:
            return struct.pack("<h", sample)
        elif self._sampwidth == 4:
            return struct.pack("<l", sample)
        elif self._sampwidth == 1:
            return struct.pack("<b", sample)
        return b""

    # -----------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._frames) // self._sampwidth
