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

All 25 functions of the original audioop module are implemented.

Note on ``ratecv``: state chaining across successive calls is not supported;
the returned state is always ``None``.

"""

import math

from audioopy.audioframes import AudioFrames


class error(Exception):
    """Mirrors audioop.error for code that catches it explicitly."""
    pass


# ---------------------------------------------------------------------------

def add(fragment, fragment2, width):
    """Return the sum of two fragments sample-by-sample, with clipping."""
    return AudioFrames(fragment, width).add(AudioFrames(fragment2, width))


def adpcm2lin(fragment, width, state):
    """Decode IMA/DVI ADPCM bytes to linear PCM.

    :return: (bytes, state) decoded frames and updated encoder state.
    """
    return AudioFrames(fragment, 1).adpcm2lin(width, state)


def alaw2lin(fragment, width):
    """Decode G.711 a-law bytes to linear PCM."""
    return AudioFrames(fragment, 1).alaw2lin(width)


def avg(fragment, width):
    """Return the average sample value (as int)."""
    return int(AudioFrames(fragment, width).avg())


def avgpp(fragment, width):
    """Return the average peak-to-peak amplitude."""
    return AudioFrames(fragment, width).avgpp()


def bias(fragment, width, bias):
    """Return a fragment with a constant bias added to every sample."""
    return AudioFrames(fragment, width).bias(bias)


def byteswap(fragment, width):
    """Return a fragment with the byte order of every sample swapped."""
    return AudioFrames(fragment, width).byteswap()


def cross(fragment, width):
    """Return the number of zero crossings in the fragment."""
    return AudioFrames(fragment, width).cross()


def findfactor(fragment, reference, width):
    """Return factor F minimising rms(fragment − reference * F)."""
    return AudioFrames(fragment, width).findfactor(AudioFrames(reference, width))


def findfit(fragment, reference):
    """Return (offset, factor) for the best match of reference inside fragment.

    Both fragments must be 16-bit (width=2) mono.
    """
    return AudioFrames(fragment, 2).findfit(AudioFrames(reference, 2))


def findmax(fragment, length):
    """Return the sample offset of the length-sample window with maximum energy.

    Fragment must be 16-bit (width=2) mono.
    """
    return AudioFrames(fragment, 2).findmax(length)


def getsample(fragment, width, index):
    """Return the value of sample at position index."""
    return AudioFrames(fragment, width).get_sample(index)


def lin2adpcm(fragment, width, state):
    """Encode 16-bit linear PCM to IMA/DVI ADPCM.

    :return: (bytes, state) encoded bytes and updated encoder state.
    """
    return AudioFrames(fragment, width).lin2adpcm(state)


def lin2alaw(fragment, width):
    """Encode linear PCM to G.711 a-law."""
    return AudioFrames(fragment, width).lin2alaw()


def lin2lin(fragment, width, newwidth):
    """Convert a fragment between sample widths (1, 2, or 4 bytes)."""
    return AudioFrames(fragment, width).change_sampwidth(newwidth)


def lin2ulaw(fragment, width):
    """Encode linear PCM to G.711 µ-law."""
    return AudioFrames(fragment, width).lin2ulaw()


def max(fragment, width):
    """Return the maximum of the absolute value of all samples."""
    return AudioFrames(fragment, width).absmax()


def maxpp(fragment, width):
    """Return the maximum peak-to-peak amplitude."""
    return AudioFrames(fragment, width).maxpp()


def minmax(fragment, width):
    """Return (min, max) sample values."""
    return AudioFrames(fragment, width).minmax()


def mul(fragment, width, factor):
    """Return a fragment with every sample multiplied by factor."""
    return AudioFrames(fragment, width).mul(factor)


def ratecv(fragment, width, nchannels, inrate, outrate, state,
           weightA=1, weightB=0):
    """Convert the frame rate of the fragment.

    :param state: ignored; pass None (state chaining is not supported).
    :return: (bytes, None) resampled frames and None as new state.
    """
    af = AudioFrames(fragment, width, nchannels)
    in_nsamples = len(fragment) // (width * nchannels)
    if in_nsamples == 0:
        return b"", None
    out_nsamples = math.ceil(in_nsamples * outrate / inrate)
    frames_out = af._ratecv(inrate, outrate, in_nsamples, out_nsamples,
                             state, weightA, weightB)
    return b"".join(frames_out), None


def reverse(fragment, width):
    """Return a fragment with samples in reverse order."""
    return AudioFrames(fragment, width).reverse()


def rms(fragment, width):
    """Return the root-mean-square of the fragment (as int)."""
    return int(AudioFrames(fragment, width).rms())


def tomono(fragment, width, lfactor, rfactor):
    """Convert a stereo fragment to mono."""
    return AudioFrames(fragment, width, 2).tomono(lfactor, rfactor)


def tostereo(fragment, width, lfactor, rfactor):
    """Convert a mono fragment to stereo."""
    return AudioFrames(fragment, width, 1).tostereo(lfactor, rfactor)


def ulaw2lin(fragment, width):
    """Decode G.711 µ-law bytes to linear PCM."""
    return AudioFrames(fragment, 1).ulaw2lin(width)
