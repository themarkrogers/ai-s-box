# AGENTS.md

AI S-Box is a small research codebase for LLM-assisted generation of cryptographic S-boxes, with a
working evaluator for classical differential and linear metrics.

## Layout

| Path | Role |
| --- | --- |
| `src/evaluate_s_box.py` | Authoritative S-box scoring (DDT, WHT, bent check) |
| `src/utils.py` | Prompts, TSV loading, Ollama helper, LLM output parse |
| `src/dspy_utils.py` | DSPy signature/module, metric adapter, BootstrapFewShot |
| `src/agent-s-box.py` | CLI PoC entry: parameters in, candidate + metrics out |
| `notebooks/generate_s_box.ipynb` | Experiment driver over library code |
| `data/` | Known S-box TSV examples and `system_prompt.txt` |
| `tests/test_evaluate_s_box.py` | Assertion-based Rijndael / DES / skip-behavior tests |
| `docs/alternative-approaches.md` | Non-LLM generators and external analyzers |
| `docs/roadmap.sh` | Planned work beyond the LLM / DSPy PoC |

This project sets `tool.uv.package = false`. Imports use the `src.*` package path and need
`PYTHONPATH=.` (Makefile `test` and `[tool.pytest.ini_options] pythonpath` set this).

## Commands

| Task | Command |
| --- | --- |
| Install (runtime + dev) | `make install` |
| Install + notebook extras | `make install-notebook` |
| Lint | `make lint` |
| Format | `make format` |
| Run evaluation tests | `make test` |
| LLM PoC CLI | `PYTHONPATH=. uv run python src/agent-s-box.py` |

`make install` runs `uv sync --group dev`. Prefer `uv run ...` or the `.venv` created by that sync.
Runtime deps are the evaluator + LLM / DSPy stack. Jupyter / pandas live in the optional `notebook`
group. There is no mypy gate.

## Architecture rules

Domain ownership and data flow are described in `docs/architecture/README.md`; read it before
wiring new generation code to scoring.

* Keep cryptographic scoring in `src/evaluate_s_box.py`. Callers should consume its result dict
  rather than reimplementing DDT / WHT.
* Keep LLM prompt text and known-example loading in `data/` plus `src/utils.py` (or DSPy modules
  that deliberately replace that path). Do not hard-code large S-box tables inside random scripts
  when `data/` already holds the examples.
* Non-LLM / evolutionary / Sage-style approaches belong in docs until a follow-on ticket adopts
  them; see `docs/alternative-approaches.md` and `docs/roadmap.sh`.

## Sources of truth

* Locked dependencies: `uv.lock` (edit `pyproject.toml`, then sync)
* Known reference S-boxes and the LLM system prompt template: `data/`
* Evaluation metric keys and semantics: return value of `evaluate_s_box()`
* Research target dimensions: `docs/architecture/README.md`

## Invariants and pitfalls

* `requires-python = ">=3.13"`
* `evaluate_s_box` flattens `list[list[str]]` row-major. Default symbol encoding is hex, then
  binary, then an arbitrary string-to-int map. Pass `symbol_encoding="binary"` for DES-style
  tokens like `"0010"` so they are not misread as hex `16`.
* XOR DDT and WHT run only when `domain_size == 2**num_input_length` (and WHT also needs range
  consistency). Research targets such as `5**3 == 125` skip those metrics (`None`) rather than
  inventing a non-XOR model.
* Reference TSVs are `data/rijndael-forward.tsv` and `data/rijndael-reverse.tsv` (resolved from
  repo root via `src/utils.py`).
* LLM output contract: Python that assigns `s_box: list[list[str]]` (see `data/system_prompt.txt`).
* Secrets live in `.env` (`OPEN_AI_API_KEY`). Never commit `.env`.

## Before simplifying surprising code

When existing code looks incomplete, inconsistent, or odd:

1. inspect callers, notebooks, and `docs/roadmap.sh` / `docs/alternative-approaches.md`
2. check `docs/architecture/README.md`
3. inspect relevant git history
4. look for path mismatches or metric limitations noted above

Do not change evaluation formulas merely for local neatness, and do not present undocumented
alternatives as current README capabilities.
