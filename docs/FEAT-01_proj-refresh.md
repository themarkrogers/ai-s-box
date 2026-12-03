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
* An LLM / DSPy generation path can attempt a proof-of-concept `3 x 3` S-box (e.g., parameters
  `3,3,125`), produce a parseable `list[list[str]]` candidate (or a clear parse/LM error), feed
  successes to `evaluate_s_box`, and report whatever metrics that function returns today.
* Project layout, dependency groups, and agent/docs guidance match what actually works, including
  explicit documentation that XOR DDT / WHT skip on research-target (non-`2**k`) sizes for this PoC.
* Best-practice hygiene is in place: a single supported import convention, runtime vs exploratory
  dependency separation, assertion-based tests for known power-of-two S-boxes, and no tutorial
  scratchpads breaking project gates.
* Follow-on research is captured outside the PoC code path:
  * `docs/` includes an alternatives document describing one or more non-LLM/DSPy approaches
    (evolutionary / constructive / external tooling) with pointers such as Sage `SBox`,
    `sboxanalyzer`, and `dynSboxGA`.
  * `docs/roadmap.sh` records additional planned functionality beyond this PoC (richer metrics,
    larger alphabets, adopting external baselines, etc.).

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
  `notebooks/dspy_tutorial.ipynb` is the same class of exploratory scratchpad.
* `tool.uv.package = false` and there is no `src/__init__.py`; imports rely on `PYTHONPATH=.`.
* Runtime dependencies include heavy or unused packages for the core path (`torch`, `fuzzywuzzy`,
  `python-Levenshtein`, Jupyter stack). `mypy` is pinned but aborts with an internal error and is
  not a green gate.

Modern context relative to the stated goals:

* Literature and available tooling treat evolutionary / constructive search plus dedicated
  analyzers (e.g., Sage `SBox`, `sboxanalyzer`, GA-based generators such as `dynSboxGA`) as the
  mature path for strong bit-oriented S-boxes. This repo's near-term PoC stays on LLM / DSPy for
  uncommon alphabets; alternatives belong in docs for this ticket, not as the primary generator.
* Current DSPy still offers `BootstrapFewShot` and related optimizers, but expects a real metric
  adapter and LM configuration (`dspy.LM` / settings), not a direct pass of `evaluate_s_box` and
  unused retrieval.

## Requirements

* Refresh install, lint, evaluation, and the LLM / DSPy generation path so a `3 x 3` PoC attempt
  runs without path or import failures and reports `evaluate_s_box` metrics (including documented
  skips on non-`2**k` domains).
* Keep power-of-two evaluation solid with assertion-based tests for known reference S-boxes.
* Apply best practices that clearly support that PoC: dependency hygiene, reliable imports/paths,
  and gates that fail only on the supported project surface.
* Remove `src/*_tutorial.py`; before removal, preserve any project-valuable patterns or notes into
  supported files (repaired DSPy helpers, architecture / alternatives docs, or `docs/roadmap.sh`)
  so knowledge is not lost with the scratchpads.
* Add a `docs/` alternatives document that details one or more approaches other than LLM / DSPy,
  including consideration of external resources such as Sage `SBox`, `sboxanalyzer`, and
  `dynSboxGA` (value, fit for non-`2**k` targets, and adoption cost -- not mandatory wiring into
  the PoC runtime).
* Add `docs/roadmap.sh` for planned functionality beyond this PoC (metric models for non-`2**k`
  domains, scaling past the first 3D attempt, optional adoption of external baselines, etc.).
* Align `README.md`, `AGENTS.md`, and `docs/architecture/README.md` with the repaired commands,
  LLM / DSPy ownership, metric limits, and pointers to the alternatives doc and roadmap.

## Non-Goals

* Redesigning cryptographic formulas inside `evaluate_s_box` solely for neatness.
* Implementing a new non-`2**k` differential / linear metric model, or otherwise increasing
  scoring-algorithm complexity beyond documenting current skip behavior.
* Implementing evolutionary / constructive / GA generators or wrapping external analyzers as
  runtime dependencies in this ticket (document and roadmap only).
* Claiming cryptographically "secure" S-boxes for non-`2**k` alphabets without a defined metric
  model.
* Adding CI hosting, packaging to PyPI, or a UI unless required to satisfy the refresh behaviors
  above.

## Constraints

* Keep cryptographic scoring ownership in `src/evaluate_s_box.py`; callers consume its result dict.
* Keep prompt templates and reference tables in `data/` (plus helpers in `src/utils.py` or the
  DSPy path that deliberately uses them).
* Primary generation strategy for this ticket is LLM / DSPy (Ollama and/or OpenAI-compatible).
* `requires-python = ">=3.13"`; prefer `uv` / Makefile workflows already established.
* Do not commit `.env` or secrets (`OPEN_AI_API_KEY`).
* XOR DDT / WHT remain valid only for power-of-two domains; do not invent XOR scores for PoC
  sizes such as `125`.

## Assumptions

* The research targets in `docs/architecture/README.md` remain the north star; this ticket is a
  PoC slice (LLM / DSPy + working gates + honest metric limits), not full target coverage.
* Partial tooling refresh already on the revive branch (`uv`, `ruff`, bootstrap docs) is kept and
  extended rather than reverted.
* Existing `data/system_prompt.txt` guidance (emit Python that builds the S-box) is an acceptable
  default output contract unless repair work finds a clearer parseable-table contract.
* Valuable content in `src/dspy_tutorial.py` / `src/textgrad_tutorial.py` is mostly learning-pattern
  and reference-link material (BootstrapFewShot metric shape, `dspy.Suggest`, TextGrad loop);
  S-box-specific intent already lives mainly in `src/dspy_utils.py` and architecture docs.

## Proposed Implementation

### Evaluation core (`src/evaluate_s_box.py`, `tests/`)

* Keep `evaluate_s_box` as the metric source of truth for in-repo scoring.
* Add assertion-based tests for Rijndael / AES known values (`max_ddt_entry == 4`, domain/range
  consistency). Load reference tables from `data/rijndael-forward.tsv` rather than duplicating
  giant literals when practical.
* Fix or clearly parameterize symbol parsing so DES-style binary tokens in `data/des-forward.tsv`
  are usable (binary-before-hex mode, width-aware parsing, or explicit encoding argument). Wire a
  DES test only after parsing is correct.
* Document non-`2**k` skip behavior in the evaluator docstring and architecture notes; do not add
  fake XOR results for domains such as `125`.
* Switch `make test` to `pytest` (or `uv run pytest`) once assertions exist; keep a thin smoke
  target only if still useful.

### Prompting and one-shot generation (`src/utils.py`, `src/agent-s-box.py`, `data/`)

* Resolve data paths from the repo or package root (e.g., `pathlib` relative to file location),
  using the real `rijndael-forward.tsv` / `rijndael-reverse.tsv` names.
* Make `create_system_prompt` / `get_s_box_for` return structured enough output that a caller can
  attempt to parse a `list[list[str]]` (or execute/extract from Python that builds one), then call
  `evaluate_s_box`.
* Update `agent-s-box.py` into a minimal CLI-style PoC entry aimed at `3 x 3` parameters (defaults
  may remain `3,3,125`): parameters in, candidate + metrics out, with clear errors when the model
  or parse fails.
* Align `data/system_prompt.txt` examples with actual table dimensions and the chosen output
  contract.

### DSPy path (`src/dspy_utils.py`, `notebooks/generate_s_box.ipynb`)

* Replace direct `metric=evaluate_s_box` with an adapter that maps DSPy example/prediction into a
  score or boolean suitable for `BootstrapFewShot` (parse table, call evaluator, reduce available
  metrics to a fitness -- including honest handling when DDT / WHT are `None`).
* Remove unused `dspy.Retrieve` unless a retriever over known S-boxes is intentionally configured.
* Update LM configuration to current DSPy practices; load few-shot demos from `data/` rather than
  empty notebook placeholders.
* Keep `notebooks/generate_s_box.ipynb` as an experiment driver over library code, not a second
  divergent implementation.
* When deleting tutorials, fold any still-useful DSPy patterns (metric `(example, pred, trace)`
  shape, assertion/`Suggest` ideas, TextGrad-as-future-optimizer notes) into this module's docs,
  the alternatives document, or `docs/roadmap.sh` as appropriate.

### Tutorial removal (`src/*_tutorial.py`, related scratchpads)

* Delete `src/dspy_tutorial.py` and `src/textgrad_tutorial.py` after preserving valuable notes as
  above.
* Ensure `make lint` no longer fails because of those files. If `notebooks/dspy_tutorial.ipynb`
  (or checkpoints) still break the supported gate, remove or exclude them the same way -- they are
  not a product surface.
* Update `AGENTS.md` / architecture layout tables so they no longer list the deleted tutorials as
  live modules.

### Dependency and packaging hygiene (`pyproject.toml`, Makefile, import layout)

* Split dependencies: core runtime (evaluator + LLM / DSPy stack needed for the PoC) vs optional
  notebook group vs dev (ruff, pytest, coverage). Drop or demote unused heavy deps (`torch`,
  `fuzzywuzzy`, etc.) unless the PoC path still needs them.
* Keep a single documented import convention: either enable packaging so `src` imports work via
  `uv sync`, or retain `package = false` with `PYTHONPATH=.` / `uv run` standardized in Makefile
  and docs (existing AGENTS convention is acceptable).
* Drop or replace the broken `mypy` pin until a working checker is chosen; do not leave a fake
  gate.

### Docs: refresh, alternatives, and roadmap

* Refresh `README.md`, `AGENTS.md`, and `docs/architecture/README.md` for repaired commands, the
  LLM / DSPy PoC entry points, and explicit XOR DDT / WHT limits on research-target sizes.
* Add an alternatives document under `docs/` (e.g., `docs/alternative-approaches.md`) that
  describes at least one non-LLM/DSPy generation or analysis approach in enough detail to guide a
  later ticket: problem fit, how it would plug into `evaluate_s_box`, and tradeoffs. Include
  concrete external resources such as Sage `SBox`, `sboxanalyzer`, and `dynSboxGA` (what each is
  good for, power-of-two bias, and why they are not the PoC runtime yet).
* Add `docs/roadmap.sh` listing planned work beyond this PoC (non-`2**k` metric design, scaling
  the 3D attempt, optional external-tool adoption, TextGrad or other optimizers, etc.). Fold
  useful leftovers from `docs/ToDo.md` into the alternatives doc and/or roadmap, then leave
  `ToDo.md` as a short pointer or retire redundant bullets so sources of truth stay clear.
* Do not present unimplemented alternatives as current README capabilities.

## Manual Verification

* `make install` completes; `make lint` passes on the supported surface (no failures from deleted
  tutorials).
* `make test` (or documented pytest command) asserts AES / Rijndael differential uniformity `4`
  and related consistency flags; exits non-zero on failure.
* `create_system_prompt()` succeeds using on-disk `data/*.tsv` names.
* Running the LLM / DSPy PoC entry (`agent-s-box` and/or repaired notebook/module) for `3 x 3`
  (e.g., `3,3,125`) returns a candidate table or a clear parse/LM error; on success, printed
  metrics come from `evaluate_s_box`, with DDT / WHT skipped or `None` rather than invented XOR
  scores.
* `docs/` contains the alternatives document (with external-resource notes) and `docs/roadmap.sh`
  for post-PoC planned work; README / AGENTS / architecture commands and layout match what runs.
* `src/dspy_tutorial.py` and `src/textgrad_tutorial.py` are gone; any preserved patterns live in
  supported project files.
* Secrets remain uncommitted; `.env` is still gitignored.
