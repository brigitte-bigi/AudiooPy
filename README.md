# AudiooPy - Audio manager in Python Object-Oriented Programming


## Overview

AudiooPy contains some useful operations on sound fragments. It operates on sound frames, meaning they consist of signed integer samples 8, 16, or 32 bits wide, stored in bytes-like objects.

Among others, it allows the followings:
- Audio reader/writer for wav -- based on Python standard library
- Manipulate raw audio data
- Audio mixer
- Channels extractor
- Channels mixer
- Automated calculation of statistical descriptors for audio data

AudiooPy is self-implemented, **it does not require any other external library**.


## License

AudiooPy is under the terms of the GNU General Public License version 3.


## Install AudiooPy

### From pypi.org:

```bash
> python -m pip install AudiooPy
```

### From its wheel package:

Download the wheel file (AudiooPy-xxx.whl) and install it in your python environment with:

```bash
> python -m pip install dist/<AudiooPy-xxx.whl>
```


### From its repo:

Download the repository and unpack it, or clone with `git`. Optionally, it can be installed with:

```bash
> python -m pip install .
```

Install all the optional dependencies with:

```bash
> python -m pip install ".[docs, tests]"
```

AudiooPy package includes the following folders and files:

1. "audioopy": the source code package
2. "docs": the documentation of audioop library in HTML and Markdown
3. "tests": the tests of the source code


## Quick Start

...


## Projects using AudiooPy

AudiooPy was initially developed within SPPAS <https://sppas.org>; it was extracted from its original software by the author to lead its own life as standalone package.



# The developer's corner

## Create a wheel

AudiooPy is no system dependent. Information to build its wheel are stored into the file `pyproject.toml`. 

The universal wheel is created with: `python -m build`


## Make the doc

The API documentation is available in the `docs` folder. Click the file `index.html` to browse throw the documented classes.

To re-generate the doc, install the required external program, then launch the doc generator:
```bash
>python -m pip install ".[docs]"
>python makedoc.py
```


## How to contribute

If you plan to contribute to the code, please send an e-mail to the author.


## Author/Copyright

Copyright (C) 2024 - Brigitte Bigi - <contact@sppas.org>
Laboratoire Parole et Langage, Aix-en-Provence, France.

