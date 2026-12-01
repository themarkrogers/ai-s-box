# FEAT-01: Project Refresh

## Problem

The repository's research goal is to generate cryptographically strong S-boxes for uncommon
alphabet sizes (especially `3 x 3` with `n**3` symbols for `n` in `5..11`, plus mixed products),
then score candidates with classical metrics. After months without application-code work, that
loop does not run end to end: generation helpers point at missing files, the DSPy path is an
incomplete sketch against outdated APIs, and the evaluator skips DDT / WHT for the non-power-of-two
domains the project targets. Tooling has been partially modernized (`uv`, `ruff`, docs), but the
working surface a researcher can rely on is still mostly the AES smoke printout.

## Desired Behavior

After this refresh:

* A new contributor can install, lint, and run a meaningful evaluation gate with documented
  commands and green expected outcomes.
* At least one generation entry path produces a parseable `list[list[str]]` candidate, feeds it to
  `evaluate_s_box`, and reports metrics without path or import failures.
* Project layout, dependency groups, and agent/docs guidance match what actually works today,
  including explicit limits of XOR DDT / WHT on research-target sizes.
* Best-practice hygiene that unblocks research is in place: installable imports or a single
  supported `PYTHONPATH` convention, runtime vs exploratory dependency separation, assertion-based
  tests for known S-boxes, and tutorial scratchpads that do not break project gates.
* The refresh plan accounts for modern S-box search practice (evolutionary / constructive baselines
  and current DSPy metric/optimizer usage) without pretending those are already implemented.

## Current Behavior

Stable core and partial tooling:

* `src/evaluate_s_box.py` scores flattened `list[list[str]]` tables. AES / Rijndael (`8,8`) yields
  expected `max_ddt_entry: 4`. XOR DDT and WHT run only when `domain_size == 2**num_input_length`
  (and WHT also needs range consistency). Research targets such as `5**3 == 125` skip those
  metrics.
* `make install` / `lint` / `format` / `test` use `uv` and `ruff`. `make test` prints AES metrics
  via `tests/test_evaluate_s_box.py`; it is not a pytest assertion suite. DES fixture parsing is
  broken (hex-before-binary turns `"0010"` into `16`) and is intentionally not in `make test`.
* Docs (`README.md`, `AGENTS.md`, `docs/architecture/README.md`) correctly describe ownership and
  known pitfalls. `docs/ToDo.md` still asks about Rijndael-style constructions and existing
  generator packages.

Broken or incomplete generation path:

* `src/utils.py::create_system_prompt` opens `../data/rijndael-8-forward.tsv` and
  `../data/rijndael-8-reverse.tsv`; on-disk names are `data/rijndael-forward.tsv` and
  `data/rijndael-reverse.tsv`. Calling it raises `FileNotFoundError`.
* `src/agent-s-box.py` hard-codes `3,3,125` and Ollama `mistral`, but depends on the broken prompt
  path and does not parse or evaluate the model response.
* `src/dspy_utils.py` wires `BootstrapFewShot(metric=evaluate_s_box)`, but `evaluate_s_box` is not
  a DSPy `(example, pred, trace?)` metric; `CryptographicSBoxModule` still uses `dspy.Retrieve`
  without a configured retriever; signature / ChainOfThought strings disagree on output shape.
* `notebooks/generate_s_box.ipynb` imports those helpers, leaves known-good examples empty, and
  uses legacy `dspy.OpenAI` configuration. `src/dspy_tutorial.py` and `src/textgrad_tutorial.py`
  are unfinished tutorial scratchpads; `make lint` fails on them (`F821` and related issues).
* `tool.uv.package = false` and there is no `src/__init__.py`; imports rely on `PYTHONPATH=.`.
* Runtime dependencies include heavy or unused packages for the core path (`torch`, `fuzzywuzzy`,
  `python-Levenshtein`, Jupyter stack). `mypy` is pinned but aborts with an internal error and is
  not a green gate.

Modern context relative to the stated goals:

* Literature and available tooling treat evolutionary / constructive search plus dedicated
  analyzers (e.g., Sage `SBox`, `sboxanalyzer`, GA-based generators) as the mature path for strong
  bit-oriented S-boxes. This repo's differentiator is uncommon, often non-`2**k`, alphabets plus
  LLM-assisted proposal -- which the current evaluator and generation loop do not yet support
  together.
* Current DSPy still offers `BootstrapFewShot` and related optimizers, but expects a real metric
  adapter and LM configuration (`dspy.LM` / settings), not a direct pass of `evaluate_s_box` and
  unused retrieval.

## Requirements

* Assess and document how the current setup does and does not achieve the project goals (captured
  in this ticket's Current Behavior; keep AGENTS / architecture docs aligned after code changes).
* Refresh project files so install, lint, evaluation, and one generation entry path work with
  current tooling and APIs.
* Apply best practices where they clearly support those goals: dependency hygiene, reliable
  imports/paths, assertion-based tests for known reference S-boxes, and gates that fail only on
  intentional project surface area.
* Explicitly consider modern alternatives (evolutionary / constructive baselines, external
  analyzers, current DSPy optimizer+metric patterns) in the implementation choices for generation
  and scoring integration -- without inventing a new product mission.

## Non-Goals

* Redesigning cryptographic formulas inside `evaluate_s_box` solely for neatness.
* Productionizing or silently deleting tutorial scratchpads as part of unrelated fixes; their fate
  is an open question below.
* Claiming cryptographically "secure" S-boxes for non-`2**k` alphabets without a defined metric
  model.
* Adding CI hosting, packaging to PyPI, or a UI unless required to satisfy the refresh behaviors
  above.

## Constraints

* Keep cryptographic scoring ownership in `src/evaluate_s_box.py`; callers consume its result dict.
* Keep prompt templates and reference tables in `data/` (plus helpers in `src/utils.py` or a
  deliberate DSPy replacement path).
* `requires-python = ">=3.13"`; prefer `uv` / Makefile workflows already established.
* Do not commit `.env` or secrets (`OPEN_AI_API_KEY`).
* XOR DDT / WHT remain valid only for power-of-two domains unless a separate, explicit metric
  design is chosen.

## Assumptions

* The research targets in `docs/architecture/README.md` remain the north star for "success," even
  if full metric support for those sizes is deferred.
* Partial tooling refresh already on the revive branch (`uv`, `ruff`, bootstrap docs) is kept and
  extended rather than reverted.
* Ollama and/or an OpenAI-compatible API remain acceptable LLM backends for exploratory generation.

## Open Questions

1. **Primary generation strategy for this refresh:** Repair the LLM / DSPy proposal path only, or
   introduce a non-LLM search baseline (evolutionary / constructive / random+filter) as the
   reliable generator with LLM assistance optional? This changes architecture, dependencies, and
   what "one working generation path" means.
2. **Non-power-of-two metrics:** Is defining and implementing scoring for domains such as `125`
   in scope here, or deferred to a follow-on ticket while this refresh only documents the gap and
   keeps power-of-two evaluation solid?
3. **Tutorial scratchpads** (`src/*_tutorial.py`, `notebooks/dspy_tutorial.ipynb`, checkpoints):
   exclude from lint/test gates, move under an `experiments/` (or similar) tree, or remove?
4. **External packages:** Stay self-contained for evaluation, or optionally compare / wrap
   analyzers such as Sage `SBox` / `sboxanalyzer` (and note GA generators such as dynSboxGA) as
   baselines? Adoption would change dependency weight and source-of-truth rules for metrics.

## Proposed Implementation

Resolve the open questions first; default implementation below assumes (unless decided otherwise)
LLM path repair plus solid evaluation/tooling, with modern alternatives documented and only adopted
where they directly unblock the chosen generation strategy.

### Evaluation core (`src/evaluate_s_box.py`, `tests/`)

* Keep `evaluate_s_box` as the metric source of truth for in-repo scoring.
* Add assertion-based tests for Rijndael / AES known values (`max_ddt_entry == 4`, domain/range
  consistency). Load reference tables from `data/rijndael-forward.tsv` rather than duplicating
  giant literals when practical.
* Fix or clearly parameterize symbol parsing so DES-style binary tokens in `data/des-forward.tsv`
  are usable (binary-before-hex mode, width-aware parsing, or explicit encoding argument). Wire a
  DES test only after parsing is correct.
* If non-`2**k` metrics are deferred (open question 2), document skip behavior in the docstring /
  architecture notes and avoid fake XOR results. If in scope, design the alphabet model explicitly
  before coding.
* Switch `make test` to `pytest` (or `uv run pytest`) once assertions exist; keep a thin smoke
  target only if still useful.

### Prompting and one-shot generation (`src/utils.py`, `src/agent-s-box.py`, `data/`)

* Resolve data paths from the repo or package root (e.g., `pathlib` relative to file location),
  using the real `rijndael-forward.tsv` / `rijndael-reverse.tsv` names.
* Make `create_system_prompt` / `get_s_box_for` return structured enough output that a caller can
  attempt to parse a `list[list[str]]` (or Python code that builds one), then call `evaluate_s_box`.
* Update `agent-s-box.py` into a minimal CLI-style entry: parameters in, candidate + metrics out,
  with clear errors when the model or parse fails.
* Align `data/system_prompt.txt` examples with actual table dimensions and the chosen output
  contract (table vs code-that-returns-table).

### DSPy path (`src/dspy_utils.py`, `notebooks/generate_s_box.ipynb`)

* Replace direct `metric=evaluate_s_box` with an adapter that maps DSPy example/prediction into a
  score or boolean suitable for `BootstrapFewShot` (parse table, call evaluator, reduce metrics to
  a fitness).
* Remove or replace unused `dspy.Retrieve` unless a retriever over known S-boxes is intentionally
  configured.
* Update LM configuration to current DSPy practices; load few-shot demos from `data/` rather than
  empty notebook placeholders.
* Keep notebook as an experiment driver over library code, not a second divergent implementation.

### Dependency and packaging hygiene (`pyproject.toml`, Makefile, import layout)

* Split dependencies: core runtime (evaluator + chosen generation stack) vs optional LLM/notebook
  groups vs dev (ruff, pytest, coverage). Drop or demote unused heavy deps (`torch`, `fuzzywuzzy`,
  etc.) unless a chosen path needs them.
* Decide install mode: either enable packaging so `src` imports work via `uv sync`, or keep
  `package = false` and standardize on `PYTHONPATH=.` / `uv run` everywhere (Makefile, docs,
  notebooks).
* Exclude exploratory tutorials from default lint, or relocate them per open question 3, so
  `make lint` is a trustworthy gate on the supported surface.
* Drop or replace broken `mypy` pin until a working checker is chosen; do not leave a fake gate.

### Docs and research notes (`README.md`, `AGENTS.md`, `docs/architecture/README.md`, `docs/ToDo.md`)

* Refresh commands, entry points, and pitfalls to match the repaired paths and test gate.
* Record the chosen generation strategy and any external-tool decision in architecture docs.
* Expand `docs/ToDo.md` (or architecture open notes) with concrete pointers: Rijndael/algebraic
  constructions for adaptation; evolutionary S-box search literature; optional analyzers /
  generators -- framed as follow-on research, not unimplemented claims in the main README.

### Modern alternatives (decision-driven, not speculative scaffolding)

* If open question 1 selects a search baseline: add a small in-repo generator (random bijections /
  heuristic search) scored by `evaluate_s_box` before investing in GA frameworks; only pull an
  external generator if it fits the target alphabet sizes.
* If open question 4 selects comparison mode: optional adapter that exports a candidate into an
  external analyzer for cross-checks on power-of-two boxes, without replacing in-repo metrics as
  source of truth unless explicitly decided.
* Prefer metric-in-the-loop optimization (DSPy with a real fitness, or non-LLM search) over
  one-shot unconstrained LLM emission as the long-term generation design.

## Manual Verification

* `make install` completes; `make lint` passes on the supported surface.
* `make test` (or documented pytest command) asserts AES / Rijndael differential uniformity `4`
  and related consistency flags; exits non-zero on failure.
* `create_system_prompt()` succeeds using on-disk `data/*.tsv` names.
* Running the chosen generation entry (`agent-s-box` and/or repaired notebook/module) returns a
  candidate table or a clear parse/LM error; on success, printed metrics come from `evaluate_s_box`.
* For a non-power-of-two request such as `3,3,125`, behavior matches the decided scope: either
  documented metric skips / explicit new metrics, not silent wrong XOR scores.
* README / AGENTS commands match what actually runs; tutorial scratchpads do not break the default
  gates.
* Secrets remain uncommitted; `.env` is still gitignored.
