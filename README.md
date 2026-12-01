# AI S-Box

## Installation

This project requires Python 3.12 (not Python 3.13).

Install [uv](https://docs.astral.sh/uv/), then sync dependencies into a local `.venv`:

```
make install
```

This runs `uv sync` using the locked dependency set in `uv.lock`.


## Introduction

The goal of this project is to use an LLM to generate a few cryptographically secure S-Boxes.

Specifically, I want to generate S-Boxes that fit these criteria:
* Input Length: 3, Output Length: 3, Num Symbols: 125 (5^3)
* Input Length: 3, Output Length: 3, Num Symbols: 216 (6^3)
* Input Length: 3, Output Length: 3, Num Symbols: 343 (7^3)
* Input Length: 3, Output Length: 3, Num Symbols: 512 (8^3)
* Input Length: 3, Output Length: 3, Num Symbols: 729 (9^3)
* Input Length: 3, Output Length: 3, Num Symbols: 1000 (10^3)
* Input Length: 3, Output Length: 3, Num Symbols: 1331 (11^3)

Bonus Points if I can also generate s-boxes for these criteria
* Input Length: 3, Output Length: 3, Num Symbols: 150 (5x5x6)
* Input Length: 3, Output Length: 3, Num Symbols: 175 (5x5x8)
* Input Length: 3, Output Length: 3, Num Symbols: 180 (5x6x6)
* Input Length: 3, Output Length: 3, Num Symbols: 210 (5x6x7)
* Input Length: 3, Output Length: 3, Num Symbols: 225 (5x6x9)
* Input Length: 3, Output Length: 3, Num Symbols: 250 (5x5x10)
* Input Length: 3, Output Length: 3, Num Symbols: 252 (6x6x7)
* Input Length: 3, Output Length: 3, Num Symbols: 275 (5x5x11)
* Input Length: 3, Output Length: 3, Num Symbols: 294 (6x7x7)


## Resources

Useful cryptography links:
* https://en.wikipedia.org/wiki/S-box
* https://en.wikipedia.org/wiki/Rijndael_S-box
* https://en.wikipedia.org/wiki/DES_supplementary_material

Useful AI links:
* [DSPy tutorial 1](https://www.youtube.com/watch?v=41EfOY0Ldkc)
* [DSPy tutorial 2](https://www.youtube.com/watch?v=_ROckQHGHsU)
* [TextGrad tutorial](https://www.youtube.com/watch?v=Qks4UEsRwl0)


# Maintenance

## Linting

```
ruff check .
ruff format .
mypy .
```
