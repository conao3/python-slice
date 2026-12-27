<p align="center"><img src="docs/assets/banner.png" alt="slice: Filters stdin lines using Python's slice notation" width="880"></p>
<p align="center"><strong>Filters stdin lines using Python's slice notation</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-slice" alt="License"></a> <a href="https://github.com/conao3/python-slice/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-slice?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Install</a> | <a href="#usage">Usage</a> | <a href="#license">License</a></p>

Selecting arbitrary line ranges in shell pipelines often means juggling `head`, `tail`, `sed`, and `awk` with off-by-one arithmetic. `slice` filters lines from standard input or files using Python's zero-indexed slice notation (`start:stop[:step]`), supporting single indices, negative offsets, and reverse steps. It requires Python 3.11 or newer.

## Installation

Install the `slice-bin` package from PyPI with `pipx` or `pip`:

```bash
pipx install slice-bin
# or
pip install slice-bin
```

## Usage

Pass a Python index or slice expression to `slice`, optionally wrapped in brackets:

```bash
# Single line (0-indexed)
seq 10 | slice 3
# 4

# Range [start:stop]
seq 10 | slice 3:5
# 4
# 5

# Last 3 lines
seq 10 | slice -3:
# 8
# 9
# 10

# Reverse with step -2
seq 10 | slice ::-2
# 10
# 8
# 6
# 4
# 2

# Bracketed notation and file input
slice '[1:5:2]' input.txt
```

### Streaming vs. Buffering

- Forward slices with non-negative bounds (`3`, `3:5`, `::2`) stream line by line and exit as soon as `stop` is reached.
- Slices with negative indices or negative steps (`-3:`, `::-2`) buffer input in memory so the final positions can be resolved.

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE) for details.
