# -*- coding: UTF-8 -*-
"""
:filename: audioframes.py
:authors:  Nicolas Chazeau, Brigitte Bigi
:contact:  contact@sppas.org
:summary:  Manipulate frames of an Audio()

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024 Brigitte Bigi
    Laboratoire Parole et Langage, Aix-en-Provence, France

    Use of this software is governed by the GNU Public License, version 3.

    AudiooPy is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    AudiooPy is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with AudiooPy. If not, see <https://www.gnu.org/licenses/>.

    This banner notice must not be removed.

    ---------------------------------------------------------------------

"""

import audioop
import struct
import math

from .audioopyexc import NumberFramesError
from .audioopyexc import SampleWidthError
from .audioopyexc import ChannelIndexError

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
    def __init__(self, frames=b"", sampwidth=2, nchannels=1):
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
    # Utilities
    # -----------------------------------------------------------------------

    @staticmethod
    def get_minval(size, signed=True):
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
    def get_maxval(size, signed=True):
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

    def get_nchannels(self):
        """Return the number of channels in the frames."""
        return self._nchannels

    # -----------------------------------------------------------------------

    def get_sampwidth(self):
        """Return the size of the frames in (1, 2, 4)."""
        return self._sampwidth

    # -----------------------------------------------------------------------

    def get_sample(self, i):
        """Return the value of given sample index.

        :param i: (int) index of the sample to get value
        :return: (int) value

        """
        # Deprecated: return audioop.getsample(self._frames, self._sampwidth, int(i))
        start = i * self._sampwidth
        return self.__frame_to_sample(self._frames[start:start + self._sampwidth])

    # -----------------------------------------------------------------------

    def minmax(self):
        """Return the minimum and maximum values of all samples in the frames.

        :return: (int, int) Min and max amplitude values, or (0,0) if empty frames.

        """
        if len(self._frames) > 0:
            # Deprecated: return audioop.minmax(self._frames, self._sampwidth)
            val_min = self.get_maxval(self._sampwidth)
            val_max = self.get_minval(self._sampwidth)
            for i in range(len(self._frames) // self._sampwidth):
                val = self.get_sample(i)
                if val > val_max:
                    val_max = val
                if val < val_min:
                    val_min = val
            return val_min, val_max
        return 0, 0

    # -----------------------------------------------------------------------

    def min(self):
        """Return the minimum of the values of all samples in the frames."""
        # Deprecated: return audioop.minmax(self._frames, self._sampwidth)[0]
        return self.minmax()[0]

    # -----------------------------------------------------------------------

    def max(self):
        """Return the maximum of the values of all samples in the frames."""
        # Deprecated: return audioop.minmax(self._frames, self._sampwidth)[1]
        return self.minmax()[1]

    # -----------------------------------------------------------------------

    def absmax(self):
        """Return the maximum of the *absolute value* of all samples in the frames."""
        # Deprecated: return audioop.max(self._frames, self._sampwidth)
        val_min, val_max = self.minmax()
        return max(abs(val_min), abs(val_max))

    # -----------------------------------------------------------------------

    def avg(self):
        """Return the average over all samples in the frames.

        :return: (float) Average value rounded to 2 digits.

        """
        # Deprecated: return audioop.avg(self._frames, self._sampwidth)
        if len(self._frames) == 0:
            return 0
        samples_sum = 0.
        nb_samples = len(self._frames) / self._sampwidth
        for i in range(int(nb_samples)):
            samples_sum += self.get_sample(i)

        return round(samples_sum / nb_samples, 2)

    # -----------------------------------------------------------------------

    def rms(self):
        """Return the root-mean-square of the frames.

        :return: (float) sqrt(sum(S_i^2) / n) rounded to 2 digits

        """
        if len(self._frames) == 0:
            return 0.

        # Deprecated: return audioop.rms(self._frames, self._sampwidth)
        square_sum = 0.
        nb_samples = len(self._frames) / self._sampwidth
        for i in range(int(nb_samples)):
            val = self.get_sample(i)
            square_sum += (val*val)

        return round(math.sqrt(square_sum / nb_samples), 2)

    # -----------------------------------------------------------------------

    def cross(self):
        """Return the number of zero crossings in frames.

        :return: (int) Number of zero crossing or -1 if empty frames

        """
        # Deprecated: return audioop.cross(self._frames, self._sampwidth)
        n_cross = -1
        prev_val = 17  # Anything but 0 or 1.
        for i in range(len(self._frames) // self._sampwidth):
            # The sample is a negative value?
            val = self.get_sample(i) < 0
            # Compare to the previous sample value: if changed, there's a cross.
            if val != prev_val:
                n_cross += 1
            prev_val = val
        return n_cross

    # -----------------------------------------------------------------------

    def clip(self, factor=0.5):
        """Return the number of frames with a value higher than the one of the factor.

        :param factor: (float) All frames outside the interval are clipped.
        :return: (int)

        """
        max_val = int(AudioFrames.get_maxval(self._sampwidth) * float(factor))
        min_val = int(AudioFrames.get_minval(self._sampwidth) * float(factor))
        n_clip = 0
        for i in range(len(self._frames) // self._sampwidth):
            val = self.get_sample(i)
            if val >= max_val or val <= min_val:
                n_clip += 1
        return n_clip

    # -----------------------------------------------------------------------

    def clipping_rate(self, factor=0.5):
        """Return the clipping rate of the frames.

        Percentage of samples with a value higher than the one corresponding
        to the factor. Factor has to be between 0 and 1.

        :param factor: (float) All frames outside the interval are clipped.
        :return: (float) clipping rate value. To be multiplied by 100 to get the percentage!

        """
        if len(self._frames) == 0:
            return 0.
        return float(self.clip(factor)) / (len(self._frames) // self._sampwidth)

    # -----------------------------------------------------------------------
    # Getters returning frames, as bytes.
    # -----------------------------------------------------------------------

    def get_frames(self):
        """Return the stored frames."""
        return self._frames

    # -----------------------------------------------------------------------

    def mul(self, factor):
        """Return frames for which all samples are multiplied by factor.

        All samples in the original frames are multiplied by the floating-point
        value factor. Samples are truncated in case of overflow.

        :param factor: (float) the factor which will be applied to each sample.
        :return: (bytes) converted frames

        """
        if len(self._frames) == 0:
            return b""
        factor = float(factor)
        # Deprecated: return audioop.mul(self._frames, self._sampwidth, factor)

        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        mul_frames = self.__zero_frames()

        # Multiply each sample, providing clipping.
        for i in range(len(self._frames) // self._sampwidth):
            val = float(self.get_sample(i))
            mul_val = max(val_min, min(val_max, int(val * factor)))
            mul_frames[i] = self.__sample_to_frame(mul_val)

        return b"".join(mul_frames)

    # -----------------------------------------------------------------------

    def bias(self, value):
        """Return frames that is the original ones with a bias added to each sample.

        All samples in the original frames are summed with the given value.
        Samples are truncated in case of overflow.

        :param value: (int) the bias which will be applied to each sample.
        :return: (bytes) converted frames

        """
        if len(self._frames) == 0:
            return b""
        value = int(value)
        # Deprecated: return audioop.bias(self._frames, self._sampwidth, value)
        # Difference with our: audioop wraps around in case of overflow

        val_min = self.get_minval(self._sampwidth)
        val_max = self.get_maxval(self._sampwidth)
        mul_frames = self.__zero_frames()

        # Multiply each sample, providing clipping.
        for i in range(len(self._frames) // self._sampwidth):
            val = self.get_sample(i)
            mul_val = max(val_min, min(val_max, val + value))
            mul_frames[i] = self.__sample_to_frame(mul_val)

        return b"".join(mul_frames)

    # -----------------------------------------------------------------------

    def change_sampwidth(self, size):
        """Return frames with the given number of bytes.

        :param size: (int) new sample width of the frames.
            (1 for 8 bits, 2 for 16 bits, 4 for 32 bits)
        :return: (bytes) converted frames

        """
        if size not in (1, 2, 4):
            raise SampleWidthError(size)
        # Deprecated: return audioop.lin2lin(self._frames, self._sampwidth, size)

        # List of '0' values
        zero_byte = b"\x00" * size
        size_frames = [zero_byte] * (len(self._frames) // self._sampwidth)

        # Get actual sample, and turn into a frame of new size
        for i in range(len(self._frames) // self._sampwidth):
            # Get sample and force it to 32 bits.
            val = self.get_sample(i)
            val = val << ((4 - self._sampwidth)*8)
            # Turn sample into the expected size and convert back to frames
            if size == 2:
                size_frames[i] = struct.pack("<h", val >> 16)
            elif size == 4:
                size_frames[i] = struct.pack("<l", val)
            elif size == 1:
                size_frames[i] = struct.pack("<b", val >> 24)

        return b"".join(size_frames)

    # -----------------------------------------------------------------------

    def resample(self, rate, new_rate=16000):
        """Return re-sampled frames with the given new framerate.

        :param rate: (int) The original sample rate of the audio frames
        :param new_rate: (int) The desired sample rate to resample the audio frames to
        :return: (bytes) the resampled audio frames.

        """
        if len(self._frames) == 0:
            return b""
        bytes_per_frame = self._sampwidth * self._nchannels
        return audioop.ratecv(self._frames, self._sampwidth, self._nchannels, rate, new_rate, None)[0]

    # -----------------------------------------------------------------------
    # Private.
    # -----------------------------------------------------------------------

    def __frame_to_sample(self, frame):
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

    def __sample_to_frame(self, sample):
        """Pack a sample value into a frame.

        Make no distinction between mono and stereo frames.

        :param sample: Sample value
        :return: (bytes) Frame

        """
        if self._sampwidth == 2:
            return struct.pack("<h", sample)
        elif self._sampwidth == 4:
            return struct.pack("<l", sample)
        elif self._sampwidth == 1:
            return struct.pack("<b", sample)
        return b""

    # -----------------------------------------------------------------------

    def __zero_frames(self):
        """Return a list of frames with 0 bytes values."""
        zero_byte = b"\x00" * self._sampwidth
        return [zero_byte] * (len(self._frames) // self._sampwidth)
