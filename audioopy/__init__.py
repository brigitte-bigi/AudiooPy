"""
:filename: audioopy.__init__.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Works easily with a recorded audio file.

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

from .audio import AudioPCM
from .audioframes import AudioFrames
from .audioconvert import AudioConverter
from .channel import Channel
from .channelframes import ChannelFrames
from .channelformatter import ChannelFormatter
from .channelsmixer import ChannelMixer
from .basevolume import BaseVolume
from .audiovolume import AudioVolume
from .channelvolume import ChannelVolume
import audioopy.ipus
import audioopy.aio

__author__ = "Brigitte Bigi"
__copyright__ = "Copyright (C) 2024-2026  Brigitte Bigi, CNRS, Laboratoire Parole et Langage, Aix-en-Provence, France"
__version__ = "1.0"
__all__ = [
    "AudioPCM",
    "AudioFrames",
    "AudioConverter",
    "Channel",
    "ChannelFrames",
    "ChannelFormatter",
    "ChannelMixer",
    "BaseVolume",
    "AudioVolume",
    "ChannelVolume"
]
