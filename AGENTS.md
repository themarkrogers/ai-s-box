# AGENTS.md

AI S-Box is a small research codebase for LLM-assisted generation of cryptographic S-boxes, with a
working evaluator for classical differential and linear metrics.

## Layout

| Path | Role |
| --- | --- |
| `src/evaluate_s_box.py` | Authoritative S-box scoring (DDT, WHT, bent check) |
| `src/utils.py` | System/user prompts and Ollama chat helper |
| `src/dspy_utils.py` | DSPy signature/module and BootstrapFewShot wiring |
| `src/agent-s-box.py` | Thin Ollama entry script for one generation request |
| `src/dspy_tutorial.py`, `src/textgrad_tutorial.py` | Incomplete tutorial scratchpads |
| `notebooks/` | Interactive DSPy / generation experiments |
| `data/` | Known S-box TSV examples and `system_prompt.txt` |
| `tests/test_evaluate_s_box.py` | Print-based AES/DES evaluation smoke script |

This project sets `tool.uv.package = false`. Imports use the `src.*` package path and need
`PYTHONPATH=.` (as `make test` does).

## Commands

| Task | Command |
| --- | --- |
| Install (incl. dev tools) | `make install` |
| Lint | `make lint` |
| Format | `make format` |
| Run evaluation smoke script | `make test` |

`make install` runs `uv sync --group dev`. Prefer `uv run ...` or the `.venv` created by that sync.
`make lint` currently fails on known incomplete tutorial scratchpads (`src/*_tutorial.py` and some
notebook cells). `mypy` is listed as a dependency historically, but `mypy .` currently aborts with
an internal error on the pinned version -- do not treat it as a green gate.

## Architecture rules

Domain ownership and data flow are described in `docs/architecture/README.md`; read it before
wiring new generation code to scoring.

* Keep cryptographic scoring in `src/evaluate_s_box.py`. Callers should consume its result dict
  rather than reimplementing DDT / WHT.
* Keep LLM prompt text and known-example loading in `data/` plus `src/utils.py` (or DSPy modules
  that deliberately replace that path). Do not hard-code large S-box tables inside random scripts
  when `data/` already holds the examples.
* Tutorial modules under `src/*_tutorial.py` and large notebook cells are exploratory. Do not
  "productionize" or silently delete them while fixing an unrelated task.

## Sources of truth

* Locked dependencies: `uv.lock` (edit `pyproject.toml`, then sync)
* Known reference S-boxes and the LLM system prompt template: `data/`
* Evaluation metric keys and semantics: return value of `evaluate_s_box()`
* Research target dimensions: `docs/architecture/README.md` (also summarized historically in git
  history / prior README revisions)

## Invariants and pitfalls

* `requires-python = ">=3.12,<3.13"` -- do not bump to 3.13 without an explicit project decision.
* `evaluate_s_box` flattens `list[list[str]]` row-major. Symbols parse as hex, then binary, then an
  arbitrary string-to-int map. Hex-before-binary means DES-style tokens like `"0010"` become `16`,
  not `2`; `tests/test_evaluate_s_box.py::test_evaluate_s_box_with_des` currently raises
  `IndexError` for that reason and is not part of `make test`.

* XOR DDT and WHT run only when `domain_size == 2**num_input_length` (and WHT also needs range
  consistency). Many README research targets (for example `5**3 == 125`) are not power-of-two
  domains; the evaluator will skip those metrics rather than invent a non-XOR model.
* `src/utils.py` currently opens `../data/rijndael-8-forward.tsv` and `../data/rijndael-8-reverse.tsv`,
  but the repo files are `data/rijndael-forward.tsv` and `data/rijndael-reverse.tsv`. Fix paths
  deliberately; do not assume the hyphenated `-8-` names exist.
* `tests/test_evaluate_s_box.py` prints metrics; it is not a pytest assertion suite.
* Secrets live in `.env` (`OPEN_AI_API_KEY`). Never commit `.env`.

## Before simplifying surprising code

When existing code looks incomplete, inconsistent, or odd:

1. inspect callers, notebooks, and `docs/ToDo.md`
2. check `docs/architecture/README.md`
3. inspect relevant git history
4. look for path mismatches, tutorial placeholders, or metric limitations noted above

Do not rewrite tutorial scratchpads or change evaluation formulas merely for local neatness.
