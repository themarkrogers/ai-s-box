# AGENTS.md

AI S-Box is a small research codebase for LLM-assisted generation of cryptographic S-boxes, with a working evaluator for
classical XOR metrics on `2**k` domains and product-group modular / character-sum metrics on `(Z/aZ) x (Z/bZ) x (Z/cZ)`.

## Layout

| Path                                | Role                                                                     |
|-------------------------------------|--------------------------------------------------------------------------|
| `src/evaluate_s_box.py`             | Authoritative S-box scoring (XOR DDT / WHT, modular DDT, character sums) |
| `src/acceptance.py`                 | Shared cryptographic acceptance limits over evaluator metrics            |
| `src/utils.py`                      | Prompts, TSV loading, Ollama helper, LLM output parse                    |
| `src/generation_notes.py`           | Read / append JSONL cross-run generation notes (CLI `--notes`)           |
| `src/dspy_utils.py`                 | DSPy signature/module, metric adapter, BootstrapFewShot                  |
| `src/primary_targets.py`            | Primary `n**3` params (`n` in `5..11`) and evaluation-only reports       |
| `src/mixed_targets.py`              | Bonus mixed `(a,b,c)` params and evaluation-only reports                 |
| `src/agent-s-box.py`                | CLI PoC: single target, `--primary-targets`, or `--bonus-mixed`          |
| `notebooks/generate_s_box.ipynb`    | Experiment driver over library code                                      |
| `data/`                             | Known S-box TSV examples and `system_prompt.txt`                         |
| `tests/`                            | Rijndael / DES / product-group / primary / mixed / DSPy metric tests     |
| `docs/explanation/s-box-metrics.md` | Human-oriented math for evaluator scores                                 |
| `docs/alternative-approaches.md`    | Non-LLM generators and external analyzers                                |
| `docs/ToDo.md`                      | Planned work beyond the LLM / DSPy PoC                                   |

This project sets `tool.uv.package = false`. Imports use the `src.*` package path and need `PYTHONPATH=.` (Makefile
`test` and `[tool.pytest.ini_options] pythonpath` set this).

## Commands

| Task                      | Command                                                           |
|---------------------------|-------------------------------------------------------------------|
| Install (runtime + dev)   | `make install`                                                    |
| Install + notebook extras | `make install-notebook`                                           |
| Lint                      | `make lint`                                                       |
| Format                    | `make format`                                                     |
| Run evaluation tests      | `make test`                                                       |
| LLM PoC CLI               | `PYTHONPATH=. uv run python src/agent-s-box.py`                   |
| Primary cube sweep        | `PYTHONPATH=. uv run python src/agent-s-box.py --primary-targets` |
| Bonus mixed product       | `PYTHONPATH=. uv run python src/agent-s-box.py --bonus-mixed`     |

`make install` runs `uv sync --group dev`. Prefer `uv run ...` or the `.venv` created by that sync. Runtime deps are the
evaluator + LLM / DSPy stack. Jupyter / pandas live in the optional `notebook` group. There is no mypy gate. There is no
`make diagrams` target (architecture uses inline Mermaid).

## Architecture rules

Domain ownership and data flow are described in `docs/architecture/README.md`; read it before wiring new generation code
to scoring. Metric mathematics are explained in `docs/explanation/s-box-metrics.md`; formulas and result keys still
belong in `evaluate_s_box`.

* Keep cryptographic scoring in `src/evaluate_s_box.py`. Callers should consume its result dict rather than
  reimplementing DDT / WHT / modular DDT / character sums.
* Keep cryptographic acceptance / strength cutoffs in `src/acceptance.py`. Callers should use those helpers rather than
  inventing parallel pass/fail bounds.
* Keep research-target parameter mapping and multi-target report shape in `primary_targets` / `mixed_targets`. Do not
  move scoring formulas into those helpers.
* Keep LLM prompt text and known-example loading in `data/` plus `src/utils.py` (or DSPy modules that deliberately
  replace that path). Do not hard-code large S-box tables inside random scripts when `data/` already holds the examples.
* Non-LLM / evolutionary / Sage-style approaches belong in docs until a follow-on ticket adopts them; see
  `docs/alternative-approaches.md` and `docs/ToDo.md`.

## Sources of truth

* Locked dependencies: `uv.lock` (edit `pyproject.toml`, then sync)
* Known reference S-boxes and the LLM system prompt template: `data/`
* Evaluation metric keys and semantics: return value of `evaluate_s_box()`
* Cryptographic acceptance / strength policy: `src/acceptance.py`
* Research target dimensions and component ownership: `docs/architecture/README.md`
* Human-oriented metric math: `docs/explanation/s-box-metrics.md`

## Invariants and pitfalls

* `requires-python = ">=3.13"`
* `evaluate_s_box` flattens `list[list[str]]` row-major. Default symbol encoding is hex, then binary, then an arbitrary
  string-to-int map. Pass `symbol_encoding="binary"` for DES-style tokens like `"0010"` so they are not misread as hex
  `16`.
* XOR DDT and WHT run only when `domain_size == 2**num_input_length` (and WHT also needs range consistency). Those XOR
  keys stay `None` when the bit path does not apply; never overload them with product-group meaning.
* Product-group metrics use `(Z/aZ) x (Z/bZ) x (Z/cZ)` with embedding `integer_index_base_n_le`. Equal-edge cubes may be
  inferred from `domain_size == n**3`; unequal mixed products require explicit `product_group_factors`. Activation also
  needs `num_unique_symbols == domain_size` and outputs in range.
* For Cubigma-facing ranking and acceptance, prefer `max_modular_ddt_entry` /
  `max_character_sum_correlation` even when `n = 8` also fills XOR keys (`512 = 2**9`).
* Strength cutoffs are owned by `src/acceptance.py` (not by `evaluate_s_box`). Generation, verify, and DSPy
  boolean pass/fail must share those helpers.
* Reference TSVs are under `data/` (resolved from repo root via `src/utils.py`).
* LLM output contract: Python that assigns `s_box: list[list[str]]` (see `data/system_prompt.txt`).
* Secrets live in `.env` (`OPEN_AI_API_KEY`). Never commit `.env`.

## Before simplifying surprising code

When existing code looks incomplete, inconsistent, or odd:

1. inspect callers, notebooks, and `docs/ToDo.md` / `docs/alternative-approaches.md`
2. check `docs/architecture/README.md` and `docs/explanation/s-box-metrics.md`
3. inspect relevant git history
4. look for path mismatches or metric limitations noted above

Do not change evaluation formulas merely for local neatness, and do not present undocumented alternatives as current
README capabilities.
