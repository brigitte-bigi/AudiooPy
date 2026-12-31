# -*- coding: UTF-8 -*-
"""
:filename: aio.__init__.py
:author: Brigitte Bigi
:contributor: Nicolas Chazeau
:contact: contact@sppas.org
:summary: Readers and writers of audio data.

.. _This file was initially part of SPPAS: <https://sppas.org>
.. _This file is now part of AudiooPy:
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

from __future__ import annotations
from os.path import splitext
import wave

from ..audio import AudioPCM
from ..audioopyexc import AudioIOError
from .audiofactory import AudioFactory
from .waveio import WaveIO
from .aiffio import AiffIO
from .auio import AuIO
from .sphereio import SphereIO

__all__ = ("WaveIO", "AiffIO", "AuIO", "SphereIO")

# ----------------------------------------------------------------------------
# Variables
# ----------------------------------------------------------------------------


ext_wav = ['.wav', '.wave', '.[wWaAvV]', '.[wWaAvVeE]']
ext_aiff = ['.aif', '.aiff', '.aifc']
ext_au = ['.au', '.snd']
ext_sphere = ['.sph', '.nist']

extensions = ['.wav', '.wave', '.aif', '.aiff', '.aifc', '.au', '.snd', '.sph', '.nist']
extensionsul = ext_wav + ext_aiff + ext_au + ext_sphere

# ----------------------------------------------------------------------------


def get_extension(filename: str) -> str:
    return splitext(filename)[1][1:]

# ----------------------------------------------------------------------------
# Functions for opening and saving audio files.
# ----------------------------------------------------------------------------


def open(filename: str) -> AudioPCM:
    """Open an audio file.

    WARNING: 24-bit files are converted to 32 bits; float, A-law and u-law
    files are converted to 16 bits. They will be SAVED WITH THIS NEW FORMAT.

    :param filename: (str) the file name (including path)
    :raise: IOError, UnicodeError, Exception
    :return: sppasAudioPCM()

    >>> Open an audio file:
    >>> audio = audiodata.aio.open(filename)

    """
    ext = get_extension(filename).lower()
    aud = AudioFactory.new_audio_pcm(ext)
    try:
        aud.open(filename)
    except (IOError, wave.Error) as e:
        raise AudioIOError(message=str(e), filename=None)
    except EOFError:
        raise AudioIOError(message="Malformed file", filename=None)

    return aud

# ----------------------------------------------------------------------------


def save(filename: str, audio: AudioPCM) -> None:
    """Write an audio file.

    WARNING: a 24-bit file is SAVED AS A 32-BIT ONE; a float, A-law or u-law
    file is SAVED AS A 16-BIT PCM ONE. The SPHERE files can only be read.

    :param filename: (str) the file name (including path)
    :param audio: (sppasAudioPCM) the Audio to write.
    :raises: IOError

    """
    ext = get_extension(filename).lower()
    output = AudioFactory.new_audio_pcm(ext)

    output.set(audio)
    output.save(filename)

# ----------------------------------------------------------------------------


def save_fragment(filename: str, audio: AudioPCM, frames: bytes) -> None:
    """Write a fragment of frames of an audio file.

    :param filename: (str) the file name (including path)
    :param audio: (sppasAudioPCM) the Audio to write.
    :param frames: (bytes)
    :raises: IOError

    """
    ext = get_extension(filename).lower()
    output = AudioFactory.new_audio_pcm(ext)

    output.set(audio)
    output.save_fragment(filename, frames)
