#!/usr/bin/env python
# -*- coding: UTF-8 -*-
"""
:filename: audioopy.scripts.audioclaps.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: A script to find the two claps in an audio file.

.. _This file is part of AudiooPy:
..
    ---------------------------------------------------------------------

    Copyright (C) 2024 Brigitte Bigi, CNRS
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

from __future__ import annotations
from argparse import ArgumentParser
from argparse import Namespace
import os
import sys

PROGRAM = os.path.abspath(__file__)
AUDIOOPY = os.path.dirname(os.path.dirname(os.path.dirname(PROGRAM)))
sys.path.insert(0, AUDIOOPY)

from audioopy.aio import open as aio_open
from audioopy.audioframes import AudioFrames
from audioopy.channel import Channel
from audioopy.channelvolume import ChannelVolume

# ----------------------------------------------------------------------------

DEFAULT_WIN_LEN = 0.01       # 10 ms coarse RMS windows
DEFAULT_FINE_WIN_LEN = 0.001  # 1 ms fine RMS windows (< 3 ms precision)
DEFAULT_FINE_MARGIN = 0.1     # ±100 ms search region around the coarse peak
DEFAULT_START_WINDOW = 30.0   # search first clap within the first N seconds
DEFAULT_END_WINDOW = 20.0     # search second clap within the last N seconds
DEFAULT_MIN_ZSCORE = 3.0      # peak must be at least Z standard deviations above mean

# ----------------------------------------------------------------------------


def find_peak_idx(volumes: list, start_idx: int, end_idx: int, threshold: float) -> int:
    """Return the index of the maximum RMS above threshold in volumes[start_idx:end_idx].

    :return: (int) Index of the peak, or -1 if no value exceeds the threshold.

    """
    best_idx = -1
    best_val = threshold
    for i in range(start_idx, end_idx):
        if volumes[i] > best_val:
            best_val = volumes[i]
            best_idx = i
    return best_idx


def refine_peak_time(channel: Channel, approx_time: float, fine_win_len: float, margin: float) -> float:
    """Refine a coarse peak time using fine-grained RMS windows.

    Scans [approx_time - margin, approx_time + margin] with windows of
    fine_win_len seconds and returns the time of the maximum RMS window.

    :param channel: (Channel)
    :param approx_time: (float) coarse estimate in seconds
    :param fine_win_len: (float) fine window size in seconds
    :param margin: (float) half-width of the scan region in seconds
    :return: (float) refined time in seconds

    """
    framerate = channel.get_framerate()
    sampwidth = channel.get_sampwidth()
    total_frames = int(channel.get_nframes())

    nb_fine_frames = max(1, int(fine_win_len * framerate))
    start_frame = max(0, int((approx_time - margin) * framerate))
    end_frame = min(total_frames, int((approx_time + margin) * framerate))

    channel.seek(start_frame)

    best_rms = -1.0
    best_frame = start_frame
    pos = start_frame

    while pos + nb_fine_frames <= end_frame:
        frames = channel.get_frames(nb_fine_frames)
        rms = AudioFrames(frames, sampwidth, 1).rms()
        if rms > best_rms:
            best_rms = rms
            best_frame = pos
        pos += nb_fine_frames

    return best_frame / framerate


# ----------------------------------------------------------------------------


def get_args_from_cmd() -> Namespace:
    parser = ArgumentParser(
        usage="%s -w <input file> [options]" % os.path.basename(PROGRAM),
        description="Find the two claps in an audio file and print their timestamps "
                    "(in seconds) on stdout as '{t1:.3f} {t2:.3f}'. "
                    "The first clap is searched in the first --start seconds, "
                    "the second in the last --end seconds. "
                    "Exits with status 1 if either clap cannot be found."
    )

    parser.add_argument("-w",
                        metavar="file",
                        required=True,
                        help="Audio input filename")

    parser.add_argument("-c",
                        metavar="value",
                        default=1,
                        type=int,
                        help="Channel number to analyse (default: 1 = first/left)")

    parser.add_argument("-l",
                        metavar="value",
                        default=DEFAULT_WIN_LEN,
                        type=float,
                        help="Coarse RMS window size in seconds (default: 0.01)")

    parser.add_argument("--start",
                        metavar="value",
                        default=DEFAULT_START_WINDOW,
                        type=float,
                        help="Search the first clap within the first N seconds (default: 30)")

    parser.add_argument("--end",
                        metavar="value",
                        default=DEFAULT_END_WINDOW,
                        type=float,
                        help="Search the second clap within the last N seconds (default: 20)")

    parser.add_argument("-z",
                        metavar="value",
                        default=DEFAULT_MIN_ZSCORE,
                        type=float,
                        help="Minimum z-score for a valid clap peak (default: 3.0)")

    if len(sys.argv) <= 1:
        sys.argv.append('-h')

    return parser.parse_args()


# ----------------------------------------------------------------------------


def audioclaps() -> None:
    args = get_args_from_cmd()

    audio = aio_open(args.w)
    ch_idx = audio.extract_channel(args.c - 1)
    channel = audio[ch_idx]

    # Coarse pass: 10 ms windows over the full signal
    cv = ChannelVolume(channel, win_len=args.l)
    win_len = cv.get_winlen()
    volumes = cv.volumes()
    n = len(volumes)

    threshold = cv.mean() + args.z * cv.stdev()

    start_end = min(int(args.start / win_len), n)
    end_start = max(n - int(args.end / win_len), 0)

    idx1 = find_peak_idx(volumes, 0, start_end, threshold)
    idx2 = find_peak_idx(volumes, end_start, n, threshold)

    if idx1 == -1:
        sys.stderr.write("ERROR: no clap found in the first {:.0f} seconds of {:s}.\n"
                         "".format(args.start, args.w))
        sys.exit(1)

    if idx2 == -1:
        sys.stderr.write("ERROR: no clap found in the last {:.0f} seconds of {:s}.\n"
                         "".format(args.end, args.w))
        sys.exit(1)

    # Fine pass: 1 ms windows within ±100 ms of each coarse peak
    t1 = refine_peak_time(channel, idx1 * win_len, DEFAULT_FINE_WIN_LEN, DEFAULT_FINE_MARGIN)
    t2 = refine_peak_time(channel, idx2 * win_len, DEFAULT_FINE_WIN_LEN, DEFAULT_FINE_MARGIN)

    print("{:.3f} {:.3f}".format(t1, t2))


# ----------------------------------------------------------------------------

if __name__ == "__main__":
    audioclaps()
