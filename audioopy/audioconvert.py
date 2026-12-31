# -*- coding: UTF-8 -*-
"""
:filename: audioopy.audioconvert.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: A utility class to convert audio data formats

.. _This file was initially part of SPPAS: <https://sppas.org>
.. _This file is now part of AudiooPy:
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

from __future__ import annotations
import struct
import math

from .audioopyexc import SampleWidthError
from .audioopyexc import ChannelIndexError

# ---------------------------------------------------------------------------


class AudioConverter(object):
    """A utility to convert data formats.

    """

    # The new value of each one of the 256 values of a byte
    _CHANGE_SIGN = bytes((value + 128) % 256 for value in range(256))

    def __init__(self):
        """Create an AudioConverter instance."""
        pass

    # -----------------------------------------------------------------------

    @staticmethod
    def unpack_data(frames: bytes, samples_width: int, nchannels: int = 1) -> list:
        """Turn frames into samples.

        Unpack the data frames depending on their sample width. The samples
        are signed, whatever the sample width.

        :param frames: (bytes) Audio frames
        :param samples_width: (int)
        :param nchannels: (int) number of channels in the frames

        """
        samples_width = int(samples_width)

        # Unpack to get all values, depending on the number of bytes of each value.
        if samples_width == 4:
            data = list(struct.unpack("<%ul" % (len(frames) // 4), frames))

        elif samples_width == 2:
            data = list(struct.unpack("<%uh" % (len(frames) // 2), frames))

        elif samples_width == 1:
            data = list(struct.unpack("%ub" % len(frames), frames))

        else:
            raise SampleWidthError(samples_width)

        samples = list()
        if nchannels > 1:
            # Split channels
            for i in range(nchannels):
                samples.append([data[j] for j in range(i, len(data), nchannels)])
        else:
            samples.append(list(data))

        return samples

    # ----------------------------------------------------------------------------

    @staticmethod
    def samples2frames(samples: list, samples_width: int, nchannels: int = 1) -> bytes:
        """Turn samples into frames.

        It is the opposite of unpack_data(): the samples are signed, whatever
        the sample width.

        :param samples: (int[][]) samples list,
        first index is the index of the channel, second is the index of the sample.
        :param samples_width: (int) sample width of the frames.
        :param nchannels: (int) number of channels in the samples
        :return: (bytes) frames

        """
        samples_width = int(samples_width)
        nchannels = int(nchannels)
        if nchannels < 1:
            raise ChannelIndexError(nchannels)

        nframes = len(samples[0])
        frames = b""

        if samples_width == 4:
            for i in range(nframes):
                for j in range(nchannels):
                    frames += struct.pack("<l", samples[j][i])
            return frames

        if samples_width == 2:
            for i in range(nframes):
                for j in range(nchannels):
                    frames += struct.pack("<h", samples[j][i])
            return frames

        if samples_width == 1:
            for i in range(nframes):
                for j in range(nchannels):
                    frames += struct.pack("<b", samples[j][i])
            return frames

        raise SampleWidthError(samples_width)

    # -----------------------------------------------------------------------

    @staticmethod
    def change_sign(frames: bytes) -> bytes:
        """Turn signed 8-bit frames into unsigned ones, or the opposite.

        The 8-bit samples of a WAV file are unsigned: the silence is 128. All
        the other samples are signed: the silence is 0.

        :param frames: (bytes) Audio frames with a sample width of 1
        :return: (bytes) frames

        """
        return frames.translate(AudioConverter._CHANGE_SIGN)

    # -----------------------------------------------------------------------

    @staticmethod
    def frames24to32(frames: bytes) -> bytes:
        """Turn 24-bit frames into 32-bit ones.

        Each sample is multiplied by 256, so the conversion is lossless. The
        bytes of an incomplete sample at the end are ignored.

        :param frames: (bytes) Little-endian frames with 3 bytes per sample
        :return: (bytes) Little-endian frames with 4 bytes per sample

        """
        nb_samples = len(frames) // 3
        end = nb_samples * 3
        converted = bytearray(nb_samples * 4)
        # The first byte of each converted sample, the lowest one, is 0
        converted[1::4] = frames[0:end:3]
        converted[2::4] = frames[1:end:3]
        converted[3::4] = frames[2:end:3]

        return bytes(converted)

    # -----------------------------------------------------------------------

    @staticmethod
    def hz2mel(value: int | float) -> float:
        """Return the equivalent value in a mel scale, from a frequency value.

        Mel is a unit of pitch proposed by Stevens, Volkmann and Newmann in
        1937. The mel scale is a scale of pitches judged by listeners to be
        equal in distance one from another.
        The name mel comes from the word melody to indicate that the scale
        is based on pitch comparisons.

        :param value: (int|float) the value to convert
        :return: (int) the value in mel

        """
        return 2595 * math.log10(1. + (float(value) / 700.))

    # -----------------------------------------------------------------------

    @staticmethod
    def mel2hz(value: int | float) -> float:
        """Return the equivalent value in frequency, from a mel value.

        :param value: (int) the value in mel to convert
        :return: (int) the value in dB

        """
        return round(700*(10**(float(value)/2595)-1), 2)

    # -----------------------------------------------------------------------

    @staticmethod
    def amp2db(value: int) -> float:
        """Return the equivalent value in a dB scale, from an amplitude value.

        Decibels express a power ratio, not an amount. They tell how many times
        more (positive dB) or less (negative dB) but not how much in absolute terms.
        Decibels are logarithmic, not linear.
        Doubling of the value leads to an increase of 6.02dB.

        :param value: (int) the amplitude value to convert
        :return: (float) the value in dB

        """
        if value == 0:
            return 0.
        if value < 3:
            return 0.
        return round(20. * math.log10(value), 2)
