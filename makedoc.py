# makedoc.py
# Summary: Create the documentation of AudiooPy, using Clamming library.
# Usage: python makedoc.py
#
# This file is part of AudiooPy tool.
# (C) 2024 Brigitte Bigi, Laboratoire Parole et Langage,
# Aix-en-Provence, France.
#
# Use of this software is governed by the GNU Public License, version 3.
#
# AudiooPy is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# AudiooPy is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with AudiooPy. If not, see <http://www.gnu.org/licenses/>.
#
# This banner notice must not be removed.
#
# ---------------------------------------------------------------------------

import audioopy
import sys
try:
    import clamming
except ImportError:
    print("This program requires `Clamming` documentation generator.")
    print("It can be installed with: pip install Clamming.")
    print("See <https://pypi.org/project/Clamming/> for details.")
    sys.exit(-1)


# List of modules to be documented.
packages = list()
# Automatically create the documentation of all known classes of 'AudiooPy'.
packages.append(clamming.ClamsPack(audioopy))

# Options for HTML exportation
html_export = clamming.HTMLDocExport()
html_export.software = 'AudiooPy ' + audioopy.__version__
html_export.copyright = audioopy.__copyright__
html_export.title = 'AudiooPy doc'
# ... statics is the relative path to a folder with the CSS, JS, etc.
html_export.wexa_statics = './wexa_statics'
html_export.statics = './statics'
# ... the theme must correspond to a statics/<theme>.css file
html_export.theme = 'light'
# ... the favicon and icon are files in the statics folder
html_export.favicon = 'audioopy32x32.ico'
html_export.icon = 'audioopy.png'

# Export documentation into HTML files.
# One .html file = one documented class.
clamming.ClamsPack.html_export_packages(packages, "docs", html_export)

# Export documentation into a Markdown file.
# One .md file = one documented module.
clamming.ClamsPack.markdown_export_packages(packages, "docs", html_export)
