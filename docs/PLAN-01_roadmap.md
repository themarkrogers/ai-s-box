# PLAN-01: Roadmap to Research-Target S-Boxes

## Problem

The project goal is to produce cryptographically strong S-boxes for uncommon alphabet
sizes (especially `3 x 3` with `n**3` symbols for `n` in `5..11`, plus bonus mixed products).
Today the working PoC can generate candidates and score power-of-two tables with XOR DDT /
WHT, but it cannot objectively score or optimize the primary research sizes, so those goals
remain unsatisfied.

## Desired Behavior

When this plan is complete:

* `evaluate_s_box` returns meaningful differential and/or linear (or other agreed) strength
  metrics for the research-target alphabets, without inventing XOR scores for non-`2**k`
  domains.
* Generation paths (LLM / DSPy and any later generators) can optimize or select candidates
  using those metrics rather than structural size checks alone.
* The project can produce and report scored candidates across the primary target set
  (`n**3` for `n` in `5..11`), and can extend the same pipeline to bonus mixed alphabets
  such as `5x5x6`, `5x5x8`, and `5x6x6`.
* Power-of-two evaluation (AES / DES-style) remains correct and available as a baseline and
  regression surface.

## Current Behavior

* `src/evaluate_s_box.py` owns scoring. XOR DDT / WHT run only when
  `domain_size == 2**num_input_length` (WHT also needs range consistency). For domains such
  as `125`, `max_ddt_entry` and `max_linear_correlation` are `None`.
* `src/agent-s-box.py` is a one-shot LLM PoC (default `3,3,125`): parse `s_box`, print metrics,
  and note the expected XOR skip for research sizes.
* `src/dspy_utils.py` adapts `evaluate_s_box` for BootstrapFewShot. When XOR metrics are
  absent, fitness is structural only (`flat_size == num_unique_symbols`).
* `data/` plus `src/utils.py` own prompts and known examples; tests cover Rijndael / DES and
  the non-`2**k` skip contract.
* Non-LLM generators, Sage / `sboxanalyzer` baselines, GA search, and TextGrad-style
  optimization are documented in `docs/alternative-approaches.md` and `docs/roadmap.sh` but
  are not wired into the runtime.
* Research targets and the open non-`2**k` metric design problem are stated in
  `docs/architecture/README.md`.

## Requirements

* Keep cryptographic scoring ownership in `src/evaluate_s_box.py`; callers consume its result
  dict rather than reimplementing metrics.
* Do not invent XOR DDT / WHT results for non-power-of-two domains.
* Support primary research sizes: `3 x 3` tables with `n**3` symbols for each `n` in
  `5..11` (domains `125` ... `1331`).
* Support bonus mixed alphabets listed in architecture notes (`5x5x6`, `5x5x8`, `5x6x6`, and
  similar products) through the same scoring and generation contracts once primary sizes work.
* Preserve the candidate contract: `list[list[str]]` (Python assigning `s_box`), with
  prompt / example loading remaining in `data/` and `src/utils.py` (or deliberate DSPy
  replacements).
* Preserve working power-of-two evaluation and existing assertion tests for Rijndael / DES /
  skip behavior unless intentionally extended.
* Prefer documenting optional external approaches until a focused follow-on adopts them
  (`docs/alternative-approaches.md`).

## Non-Goals

* Replacing the LLM / DSPy PoC as the only allowed generator before non-`2**k` metrics exist.
* Pulling Sage, GA frameworks, or analyzer packages into required runtime dependencies solely
  for the PoC.
* Adding mypy / typed checking or CI hosting as prerequisites for research success (optional
  tooling only).
* Claiming cryptographic strength for research-target candidates without an agreed non-`2**k`
  metric model and acceptance criteria.

## Constraints

* `requires-python = ">=3.13"`; packaging uses `uv` with `tool.uv.package = false` and
  `PYTHONPATH=.` for `src.*` imports.
* Architecture ownership: scoring in `evaluate_s_box`; prompts / examples in `data/` +
  `utils`; non-LLM / evolutionary approaches stay documented until adopted by ticket.
* XOR metrics remain bit-oriented; bridging product alphabets to (or around) that model is an
  open design problem, not an implementation detail to invent in code.
* Secrets stay in `.env` (`OPEN_AI_API_KEY`); never commit `.env`.

## Assumptions

* "Cryptographically strong" for power-of-two tables continues to mean classical differential /
  linear behavior as measured by the existing evaluator (with known caveats such as the raw
  WHT peak including the trivial coefficient).
* Primary success is producing and scoring strong candidates for the `n**3` family; mixed
  products are in scope as the architecture's bonus targets once the shared metric and
  generation pipeline exist.
* LLM / DSPy remains a valid generation path after metrics land; constructive or evolutionary
  generators may be added later as alternatives that call the same evaluator.

## Open Questions

* Which differential / linear (or other) mathematical model should score non-`2**k` alphabets
  such as `5**3..11**3`, and what acceptance thresholds define "strong" for those sizes?
* How should `input_length` / `output_length` / `num_unique_symbols` map onto product
  alphabets (e.g., `5x5x6`) for prompting, table shape, and metric parameters?
* After non-`2**k` metrics exist, is LLM / DSPy optimization sufficient for project success, or
  must at least one constructive or evolutionary baseline also produce competitive candidates?

## Proposed Implementation

Major remaining steps, in dependency order. Later decomposition should turn each step into
one or more feature tickets without inventing answers to the open questions above.

### 1. Non-`2**k` scoring model in `evaluate_s_box`

* Resolve the metric model and acceptance criteria (see Open Questions), then implement them
  in `src/evaluate_s_box.py` as new or extended result keys.
* Keep the existing XOR path for `2**k` domains; continue returning `None` for XOR fields when
  that path does not apply, rather than overloading them with a different meaning.
* Extend `tests/test_evaluate_s_box.py` (and related metric tests) so research-size scoring is
  assertion-backed, including regression that power-of-two behavior stays intact.

### 2. Fitness and generation feedback for research sizes

* Update `s_box_dspy_metric` in `src/dspy_utils.py` so non-`2**k` fitness uses the new
  strength metrics instead of structural size alone.
* Align `data/system_prompt.txt` / prompt helpers with guidance that matches the metrics that
  actually apply for product alphabets.
* Keep `src/agent-s-box.py` (and notebook drivers) consuming `evaluate_s_box` results so CLI /
  experiment output reflects real research-size scores.

### 3. Scale across primary `n**3` targets

* Move from a single default `3,3,125` PoC exercise to systematic generation and evaluation for
  each `n` in `5..11`.
* Ensure parameters, parsing expectations, and experiment entry points support those domain
  sizes without hard-coding one alphabet in library code.
* Record or report per-target metrics so success against the primary goal set is observable.

### 4. Bonus mixed alphabets

* Extend the same scoring + generation pipeline to mixed products (`5x5x6`, `5x5x8`,
  `5x6x6`, and similar) once parameter mapping is decided.
* Reuse evaluator ownership and candidate contracts; avoid a parallel scoring stack.

### 5. Optional baselines and optimizers (supporting, not blocking metrics)

* When useful for confidence or search quality, adopt items from
  `docs/alternative-approaches.md` / `docs/roadmap.sh` via focused tickets: Sage `SBox`
  adapter for power-of-two cross-checks, `sboxanalyzer` comparison harness, dynSboxGA /
  evolutionary search wired to the non-`2**k` fitness, or Rijndael-style constructive
  explorations for project alphabets.
* Optional follow-ons: richer DSPy teleprompters / `Suggest` constraints, TextGrad-style
  prompt optimization, typed checking, and CI -- only if they keep the supported
  `make lint` / `make test` surface green and do not expand core dependencies without need.

### 6. Documentation sources of truth

* Keep `docs/architecture/README.md` aligned with the chosen non-`2**k` metric semantics and
  target coverage as they land.
* Retire or rewrite overlapping checklist material in `docs/roadmap.sh` / `docs/ToDo.md` so
  this plan (and its feature tickets) remain the initiative definition.

## Manual Verification

* For a known power-of-two table (Rijndael / DES), evaluation still matches existing
  expectations (`make test` assertions remain meaningful).
* For a research-size candidate (e.g., domain `125`), evaluation returns the new non-XOR
  strength metrics (not only structural fields), and does not fabricate XOR DDT / WHT values.
* An LLM / DSPy (or other) generation run for at least one `n` in `5..11` produces a parseable
  `s_box` whose score reflects the new metrics and can be compared across candidates.
* Repeating generation / scoring across the primary `n**3` set yields per-`n` reported metrics
  sufficient to judge progress toward "strong" under the agreed criteria.
* After mixed-alphabet support lands, at least one bonus product alphabet can be generated and
  scored through the same pipeline.
* Optional baselines, if implemented, compare or search without breaking the evaluator's role
  as the scoring owner.
