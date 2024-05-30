# -*- coding:utf-8 -*-
"""
:filename: tests.test_po.py
:author: Brigitte Bigi
:contact: contact@sppas.org
:summary: Test the translation system.

.. _This file is part of AudiooPy
..

    Copyright (C) 2024  Brigitte Bigi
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

import unittest
from unittest.mock import MagicMock
from audioopy.po import textTranslate

# ---------------------------------------------------------------------------


class TestPo(unittest.TestCase):

    def setUp(self) -> None:
        self.mocker = MagicMock()
        self.tt = textTranslate()

    def test_error_integer_input(self):
        # The message is an integer
        self.mocker.translation.return_value.gettext.return_value = "Translated error message"
        self.tt.translation = self.mocker.translation
        self.assertEqual(self.tt.error(2000), ":ERROR 2000: Translated error message")

        # the following only works with python 3.9, not 3.11
        # self.mocker.translation.side_effect = Exception()
        # self.assertEqual(self.tt.error(12345), ":ERROR -1: 12345")

    def test_error_string_input(self):
        # The message is a string.
        # the following only works with python 3.9, not 3.11
        # self.mocker.translation.side_effect = Exception()
        # self.tt.translation = self.mocker.translation
        # self.assertEqual(self.tt.error("This is an error."), ":ERROR -1: This is an error.")

        # an empty string
        tt = textTranslate()
        result = tt.error("")
        self.assertTrue(result.startswith(":ERROR -1: "))

        # non-ascii string
        result = tt.error("Αυτό είναι ένα σφάλμα.")
        self.assertEqual(result, ":ERROR -1: Αυτό είναι ένα σφάλμα.")

    def test_error_non_string_non_integer_input(self):
        self.assertEqual(self.tt.error(3.14), ":ERROR -1: 3.14")
