<p align="center"><img src="docs/assets/banner.png" alt="slice: Filters stdin lines using Python's slice notation" width="880"></p>

<p align="center"><strong>Filters stdin lines using Python's slice notation</strong></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-slice" alt="License"></a> <a href="https://github.com/conao3/python-slice/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-slice?style=flat" alt="GitHub stars"></a></p>

<p align="center"><a href="#installation">Install</a> | <a href="#usage">Usage</a> | <a href="#license">License</a></p>

<h1>slice</h1>

A command-line tool that filters stdin using Python's slice notation.

## Overview

`slice` reads lines from stdin and outputs a subset based on Python slice syntax. If you're familiar with Python's `list[start:stop:step]` notation, you already know how to use it.

## Installation

Requires Python 3.11 or newer.

```bash
pipx install slice-bin
```

Using [pipx](https://pipx.pypa.io/) is recommended as it installs the tool in an isolated environment while making the `slice` command available globally. Alternatively, you can use `pip install slice-bin`.

## Usage

`slice EXPRESSION [FILE]` selects zero-based line indices. Stops are exclusive,
negative indices count from the end of input, and the default step is `1`.
A single index outside the input or an empty slice prints nothing.

Use either the bare expression (for example, `1:5:2`) or a quoted expression
with brackets (for example, `'[1:5:2]'`). With no file or with `-`, read
from stdin. A named file is read as UTF-8 with its original line endings. Lines
end at a newline (`\n`); a lone carriage return does not split a line. The
command does not add a newline to a line that does not have one.

Invalid expressions and zero steps exit with status 2. Errors opening or
decoding a named file, or writing the output, exit with status 1. If the reader
of the output closes the pipe early, the command exits with status 1 and prints
no message. Forward slices with non-negative bounds can start
output without waiting for end of input. Negative stops on forward slices keep
a trailing buffer, while reverse slices buffer the input.

### Get a single line

```bash
$ seq 10 | slice 3
4
```

### Get lines from index to end

```bash
$ seq 10 | slice 3:
4
5
6
7
8
9
10
```

### Get a range of lines

```bash
$ seq 10 | slice 3:5
4
5
```

### Get the last N lines

```bash
$ seq 10 | slice -3:
8
9
10
```

### Get the first N lines

```bash
$ seq 10 | slice :3
1
2
3
```

### Exclude the last N lines

```bash
$ seq 10 | slice :-3
1
2
3
4
5
6
7
```

### Get every Nth line

```bash
$ seq 10 | slice ::2
1
3
5
7
9
```

### Reverse order with step

```bash
$ seq 10 | slice ::-2
10
8
6
4
2
```

### Read directly from a file

```bash
slice '[:-1]' input.txt
```

This prints all but the last line of `input.txt`. To read from stdin, use `slice :-1 < input.txt`. If the console script isn't on PATH, use
`python -m slice_bin '[:-1]' input.txt` from the installed environment.

## Development

Run the standard-library test suite from the checkout:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

## License

Apache-2.0
