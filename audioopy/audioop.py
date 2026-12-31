# -*- coding:utf-8 -*-
"""
:filename: audioopy.audioop.py
:summary: Drop-in compatibility wrapper for the removed audioop stdlib module.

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

Replace::

    import audioop

with::

    import audioopy.audioop

or::

    from audioop import add, rms, ...

with::

    from audioopy.audioop import add, rms, ...

All 26 functions of the original audioop module are implemented.

Note on ``ratecv``: state chaining across successive calls is not supported;
the returned state is always ``None``.

"""

from __future__ import annotations
import math

from audioopy.audioframes import AudioFrames
from audioopy.audioopyexc import ChannelIndexError
from audioopy.audioopyexc import NumberFramesError
from audioopy.audioopyexc import SampleWidthError


class error(Exception):
    """Mirrors audioop.error for code that catches it explicitly."""
    pass


# ---------------------------------------------------------------------------


def _create_frames(fragment: bytes, width: int, nchannels: int = 1) -> AudioFrames:
    """Return the AudioFrames of a fragment.

    :raises: error: invalid width, number of channels or number of frames
    """
    try:
        return AudioFrames(fragment, width, nchannels)
    except (SampleWidthError, ChannelIndexError, NumberFramesError) as e:
        raise error(str(e))


def _create_16bits_frames(fragment: bytes, width: int) -> AudioFrames:
    """Return the AudioFrames of a fragment, converted to 16-bit samples."""
    return AudioFrames(_create_frames(fragment, width).change_sampwidth(2), 2)


def _check_width(width: int) -> None:
    """Raise an error if the width is not a valid one."""
    _create_frames(b"", width)


def _swap_adpcm_codes(codes: bytes) -> bytes:
    """Exchange the two 4-bit codes of each byte.

    The first code is in the high bits with audioop, and in the low ones with
    AudioFrames.
    """
    return bytes([((code & 0x0F) << 4) | (code >> 4) for code in codes])


def _check_adpcm_state(state: tuple | None) -> None:
    """Raise an exception if the state of the ADPCM codec is not a valid one.

    :param state: (tuple|None) The predicted value and the index of the step
    :raises: TypeError: not a tuple of two integers
    :raises: ValueError: a value is out of range
    """
    if state is None:
        return
    if isinstance(state, tuple) is False:
        raise TypeError("state must be a tuple or None")
    if len(state) != 2 or isinstance(state[0], int) is False or isinstance(state[1], int) is False:
        raise TypeError("illegal state argument")
    if state[0] < AudioFrames.get_minval(2) or state[0] > AudioFrames.get_maxval(2):
        raise ValueError("bad state")
    if state[1] < 0 or state[1] > 88:
        raise ValueError("bad state")


# ---------------------------------------------------------------------------

def add(fragment: bytes, fragment2: bytes, width: int) -> bytes:
    """Return the sum of two fragments sample-by-sample, with clipping."""
    frames = _create_frames(fragment, width)
    frames2 = _create_frames(fragment2, width)
    if len(frames) != len(frames2):
        raise error("Lengths should be the same")
    return frames.add(frames2)


def adpcm2lin(fragment: bytes, width: int, state: tuple | None) -> tuple:
    """Decode IMA/DVI ADPCM bytes to linear PCM.

    :return: (bytes, state) decoded frames and updated encoder state.
    """
    _check_width(width)
    _check_adpcm_state(state)
    frames, new_state = AudioFrames(_swap_adpcm_codes(fragment), 1).adpcm2lin(2, state)
    return AudioFrames(frames, 2).change_sampwidth(width), new_state


def alaw2lin(fragment: bytes, width: int) -> bytes:
    """Decode G.711 a-law bytes to linear PCM."""
    _check_width(width)
    return AudioFrames(fragment, 1).alaw2lin(width)


def avg(fragment: bytes, width: int) -> int:
    """Return the average sample value (as int), rounded down."""
    samples = _create_frames(fragment, width)._unpack_samples()
    if len(samples) == 0:
        return 0
    return math.floor(sum(samples) / len(samples))


def avgpp(fragment: bytes, width: int) -> int:
    """Return the average peak-to-peak amplitude."""
    return _create_frames(fragment, width).avgpp()


def bias(fragment: bytes, width: int, bias: int) -> bytes:
    """Return a fragment with a constant bias added to every sample.

    Samples wrap around in case of overflow. It allows to convert signed 8-bit
    samples into the unsigned ones of a WAV file, with a bias of 128.
    AudioFrames.bias() truncates the samples instead.
    """
    frames = _create_frames(fragment, width).get_frames()
    bias = int(bias)
    nb_values = 2 ** (8 * width)
    result = bytearray()
    for i in range(0, len(frames), width):
        value = int.from_bytes(frames[i:i + width], "little")
        result.extend(((value + bias) % nb_values).to_bytes(width, "little"))
    return bytes(result)


def byteswap(fragment: bytes, width: int) -> bytes:
    """Return a fragment with the byte order of every sample swapped."""
    return _create_frames(fragment, width).byteswap()


def cross(fragment: bytes, width: int) -> int:
    """Return the number of zero crossings in the fragment."""
    return _create_frames(fragment, width).cross()


def findfactor(fragment: bytes, reference: bytes, width: int = 2) -> float:
    """Return factor F minimising rms(fragment − reference * F).

    Both fragments must be 16-bit (width=2) mono. The factor is nan if all the
    samples of the reference are 0.
    """
    frames = _create_frames(fragment, width)
    reference_frames = _create_frames(reference, width)
    if len(frames) != len(reference_frames):
        raise error("Samples should be same size")
    if reference_frames.absmax() == 0:
        return math.nan
    return frames.findfactor(reference_frames)


def findfit(fragment: bytes, reference: bytes) -> tuple:
    """Return (offset, factor) for the best match of reference inside fragment.

    Both fragments must be 16-bit (width=2) mono. The factor is nan if all the
    samples of the reference are 0. The result is (0, 0.) if the fragment starts
    with a silence of the length of the reference, like the original function.
    """
    frames = _create_frames(fragment, 2)
    reference_frames = _create_frames(reference, 2)
    if len(frames) < len(reference_frames):
        raise error("First sample should be longer")
    if reference_frames.absmax() == 0:
        return 0, math.nan
    if AudioFrames(fragment[:len(reference)], 2).absmax() == 0:
        return 0, 0.
    return frames.findfit(reference_frames)


def findmax(fragment: bytes, length: int) -> int:
    """Return the sample offset of the length-sample window with maximum energy.

    Fragment must be 16-bit (width=2) mono.
    """
    frames = _create_frames(fragment, 2)
    if length < 0 or len(frames) < length:
        raise error("Input sample should be longer")
    if length == 0:
        return 0
    return frames.findmax(length)


def getsample(fragment: bytes, width: int, index: int) -> int:
    """Return the value of sample at position index."""
    try:
        return _create_frames(fragment, width).get_sample(index)
    except IndexError:
        raise error("Index out of range")


def lin2adpcm(fragment: bytes, width: int, state: tuple | None) -> tuple:
    """Encode linear PCM to IMA/DVI ADPCM.

    :return: (bytes, state) encoded bytes and updated encoder state.
    """
    frames = _create_16bits_frames(fragment, width)
    _check_adpcm_state(state)
    codes, new_state = frames.lin2adpcm(state)
    # The code of the last sample is ignored if it can't be paired
    return _swap_adpcm_codes(codes[:len(frames) // 2]), new_state


def lin2alaw(fragment: bytes, width: int) -> bytes:
    """Encode linear PCM to G.711 a-law."""
    return _create_16bits_frames(fragment, width).lin2alaw()


def lin2lin(fragment: bytes, width: int, newwidth: int) -> bytes:
    """Convert a fragment between sample widths (1, 2, or 4 bytes)."""
    frames = _create_frames(fragment, width)
    _check_width(newwidth)
    return frames.change_sampwidth(newwidth)


def lin2ulaw(fragment: bytes, width: int) -> bytes:
    """Encode linear PCM to G.711 µ-law."""
    return _create_16bits_frames(fragment, width).lin2ulaw()


def max(fragment: bytes, width: int) -> int:
    """Return the maximum of the absolute value of all samples."""
    return _create_frames(fragment, width).absmax()


def maxpp(fragment: bytes, width: int) -> int:
    """Return the maximum peak-to-peak amplitude."""
    return _create_frames(fragment, width).maxpp()


def minmax(fragment: bytes, width: int) -> tuple:
    """Return (min, max) sample values.

    The values of an empty fragment are the highest and the lowest 32-bit ones.
    """
    frames = _create_frames(fragment, width)
    if len(frames) == 0:
        return AudioFrames.get_maxval(4), AudioFrames.get_minval(4)
    return frames.minmax()


def mul(fragment: bytes, width: int, factor: float) -> bytes:
    """Return a fragment with every sample multiplied by factor."""
    return _create_frames(fragment, width).mul(factor)


def ratecv(fragment: bytes, width: int, nchannels: int, inrate: int, outrate: int, state: tuple | None,
           weightA: int = 1, weightB: int = 0) -> tuple:
    """Convert the frame rate of the fragment.

    :param state: ignored; pass None (state chaining is not supported).
    :return: (bytes, None) resampled frames and None as new state.
    """
    af = _create_frames(fragment, width, nchannels)
    if weightA < 1 or weightB < 0:
        raise error("weightA should be >= 1, weightB should be >= 0")
    if inrate <= 0 or outrate <= 0:
        raise error("sampling rate not > 0")
    in_nsamples = len(fragment) // (width * nchannels)
    if in_nsamples == 0:
        return b"", None
    out_nsamples = math.ceil(in_nsamples * outrate / inrate)
    frames_out = af._ratecv(inrate, outrate, in_nsamples, out_nsamples,
                             state, weightA, weightB)
    return b"".join(frames_out), None


def reverse(fragment: bytes, width: int) -> bytes:
    """Return a fragment with samples in reverse order."""
    return _create_frames(fragment, width).reverse()


def rms(fragment: bytes, width: int) -> int:
    """Return the root-mean-square of the fragment (as int), rounded down."""
    samples = _create_frames(fragment, width)._unpack_samples()
    if len(samples) == 0:
        return 0
    return int(math.sqrt(sum(sample * sample for sample in samples) / len(samples)))


def tomono(fragment: bytes, width: int, lfactor: float, rfactor: float) -> bytes:
    """Convert a stereo fragment to mono."""
    return _create_frames(fragment, width, 2).tomono(lfactor, rfactor)


def tostereo(fragment: bytes, width: int, lfactor: float, rfactor: float) -> bytes:
    """Convert a mono fragment to stereo."""
    return _create_frames(fragment, width, 1).tostereo(lfactor, rfactor)


def ulaw2lin(fragment: bytes, width: int) -> bytes:
    """Decode G.711 µ-law bytes to linear PCM."""
    _check_width(width)
    return AudioFrames(fragment, 1).ulaw2lin(width)
