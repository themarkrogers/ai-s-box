# FEAT-04: Bonus Mixed-Alphabet S-Boxes

## Problem

Architecture lists bonus mixed product alphabets (`5x5x6`, `5x5x8`, `5x6x6`, and similar) alongside
the primary `n**3` family. The pipeline has no agreed mapping from those products onto
`input_length` / `output_length` / `num_unique_symbols`, table shape, or metric parameters.
Product-group scoring in `evaluate_s_box` covers equal-edge cubes `(Z/nZ)**3` only, so mixed
domains such as `5*5*6 == 150` currently get neither XOR nor product-group strength metrics.

## Desired Behavior

At least one bonus mixed product alphabet can be generated and scored through the same pipeline
used for primary research sizes: `list[list[str]]` candidates, `evaluate_s_box` as scoring owner,
and prompt / generation entry points that understand the chosen parameter mapping. No parallel
scoring stack.

## Current Behavior

* `src/evaluate_s_box.py` scores XOR DDT / WHT on `2**k` domains and `(Z/nZ)**3` product-group
  metrics when `domain_size == n**3`, `num_unique_symbols == domain_size`, and outputs lie in
  `0 .. n**3 - 1`. Non-cube domains (e.g. flattened size `25` or a would-be `150`) leave both XOR
  and product-group strength keys as `None`.
* Prompts (`src/utils.py`) and DSPy parsing expose three scalars only (`input_length`,
  `output_length`, `num_unique_symbols`). Cube alphabets get modular / character-sum guidance when
  `num_unique_symbols` is a perfect cube that is not also a power of two; there is no mapping or
  guidance for factors such as `5x5x6`.
* `s_box_dspy_metric` uses product-group fitness when those keys are present; otherwise structural
  size matching when XOR is also absent -- the path a mixed product would take today.
* `src/primary_targets.py` and CLI `--primary-targets` cover primary cubes (`3,3,n**3` for `n` in
  `5..11`) with per-`n` reporting. That pattern is the extension surface for bonus products; mixed
  alphabets are not included.
* Mixed products are documented as research targets in `docs/architecture/README.md` and
  `docs/PLAN-01_roadmap.md` only.

## Requirements

* Support bonus mixed alphabets listed in architecture notes (`5x5x6`, `5x5x8`, `5x6x6`, and
  similar products) through the same scoring and generation contracts once parameter mapping and
  metric applicability for unequal factors are decided.
* Reuse evaluator ownership and the `list[list[str]]` candidate contract; avoid a parallel
  scoring stack.
* Keep prompt / example loading in `data/` and `src/utils.py` (or deliberate DSPy replacements).
* Do not invent XOR DDT / WHT results for non-power-of-two mixed domains.
* Do not regress primary `n**3` coverage (`primary_targets` / `--primary-targets`) or power-of-two
  evaluation.

## Non-Goals

* Replacing primary `n**3` coverage as the first success criterion, or expanding the primary sweep
  to mixed products before at least one bonus alphabet works end-to-end.
* Pulling external constructive / GA generators into required dependencies solely to unlock
  mixed alphabets.
* Changing power-of-two XOR semantics.
* Defining cryptographic acceptance thresholds that declare a mixed-alphabet candidate "strong"
  (reporting agreed strength metrics is enough for this ticket).

## Constraints

* Architecture ownership boundaries from `AGENTS.md` and `docs/architecture/README.md`.
* Packaging and import rules from `AGENTS.md` (`uv`, `PYTHONPATH=.`, `src.*`).
* Parameter mapping must be decided before implementation; do not silently overload the three
  prompt scalars with incompatible meanings.
* Prefer extending `evaluate_s_box`, prompt helpers, and `primary_targets`-style experiment drivers
  over inventing a second scoring or candidate type.

## Assumptions

* The existing cube product-group model may need a narrow evaluator extension for unequal factors
  (e.g. componentwise arithmetic on `(Z/aZ) x (Z/bZ) x (Z/cZ)`) while keeping scoring ownership in
  `evaluate_s_box`; alternatively, the ticket's Open Questions may conclude a different agreed
  model. Do not invent that model during implementation without resolving those questions.
* Primary cube pipeline patterns (`prompt_params_for_edge`, `evaluate_primary_targets`, CLI /
  notebook entry points) are the patterns to extend once mapping and metrics are decided.

## Open Questions

* How should `input_length` / `output_length` / `num_unique_symbols` map onto product alphabets
  (e.g., `5x5x6`) for prompting, table shape, and metric parameters?
* Which strength metrics should `evaluate_s_box` return for unequal mixed products (domain sizes
  that are not `n**3` and not `2**k`), and what parameters does that model need beyond the three
  prompt scalars?

## Dependencies

- **Cube product-group scoring and research-size fitness**: Satisfied in `evaluate_s_box`,
  `s_box_dspy_metric`, and prompt helpers for equal-edge cubes. This ticket needs either a narrow
  extension of that model for unequal factors or an explicit alternate agreed in Open Questions.
- **Primary `n**3` coverage and reporting**: Satisfied in `src/primary_targets.py` and CLI /
  notebook entry points. This ticket extends those patterns rather than redefining primary cubes.

## Proposed Implementation

### Design first (Open Questions)

Resolve parameter mapping for mixed products and which strength metrics apply when the domain is
not a perfect cube. Prefer extending the existing three-scalar contract or a thin explicit encoding
over a second candidate type. Prefer a narrow `evaluate_s_box` extension that reuses product-group
ownership over a parallel scorer.

### Scoring and generation reuse

Once the model is decided, wire at least one bonus product (`5x5x6`, `5x5x8`, or `5x6x6`) through
`evaluate_s_box` and an existing generation or evaluation entry point (CLI, DSPy, notebook, or a
thin helper alongside `primary_targets`). Update prompt helpers and fitness only as needed for the
chosen mapping. Callers must consume `evaluate_s_box` results.

### `docs/architecture/README.md`

Document the mixed-alphabet parameter convention, which metrics apply, and that scoring remains in
`evaluate_s_box`.

## Manual Verification

* At least one bonus product alphabet can be generated (or supplied) and scored through the same
  pipeline; agreed strength metrics appear and XOR fields remain `None` when appropriate.
* Primary `n**3` and power-of-two paths still behave as before.
* Architecture docs state the parameter mapping so a second mixed product can follow the same
  convention without a new scoring stack.
