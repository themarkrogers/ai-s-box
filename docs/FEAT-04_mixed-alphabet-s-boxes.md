# FEAT-04: Bonus Mixed-Alphabet S-Boxes

## Problem

Architecture lists bonus mixed product alphabets (`5x5x6`, `5x5x8`, `5x6x6`, and similar) alongside
the primary `n**3` family. The pipeline has no agreed mapping from those products onto
`input_length` / `output_length` / `num_unique_symbols`, table shape, or metric parameters, so
mixed targets cannot share the scoring and generation contracts yet.

## Desired Behavior

At least one bonus mixed product alphabet can be generated and scored through the same pipeline
used for primary research sizes: `list[list[str]]` candidates, `evaluate_s_box` as scoring owner,
and prompt / generation entry points that understand the chosen parameter mapping. No parallel
scoring stack.

## Current Behavior

* Prompts and DSPy parsing expose three scalars only (`input_length`, `output_length`,
  `num_unique_symbols`); there is no code mapping for factors such as `5x5x6`.
* Evaluator XOR gates treat `num_input_length` / `num_output_length` as bit widths for `2**n`
  checks; `num_unique_symbols` is unused by the XOR path.
* Mixed products are documented in `docs/architecture/README.md` and `docs/PLAN-01_roadmap.md`
  only.

## Requirements

* Support bonus mixed alphabets listed in architecture notes (`5x5x6`, `5x5x8`, `5x6x6`, and
  similar products) through the same scoring and generation contracts once primary sizes work.
* Reuse evaluator ownership and the `list[list[str]]` candidate contract; avoid a parallel
  scoring stack.
* Keep prompt / example loading in `data/` and `src/utils.py` (or deliberate DSPy replacements).
* Do not invent XOR DDT / WHT results for non-power-of-two mixed domains.

## Non-Goals

* Replacing primary `n**3` coverage (FEAT-03) as the first success criterion.
* Pulling external constructive / GA generators into required dependencies solely to unlock
  mixed alphabets.
* Changing power-of-two XOR semantics.

## Constraints

* Architecture ownership boundaries from `AGENTS.md` and `docs/architecture/README.md`.
* Parameter mapping must be decided before implementation; do not silently overload the three
  prompt scalars with incompatible meanings.

## Assumptions

* FEAT-01 non-`2**k` metrics apply to mixed products once domain / parameter mapping is defined,
  or the ticket records an explicit, narrow extension if the model needs product-specific
  parameters without forking scoring ownership.
* Primary `n**3` pipeline (FEAT-03) provides the generation / reporting patterns to extend.

## Open Questions

* How should `input_length` / `output_length` / `num_unique_symbols` map onto product alphabets
  (e.g., `5x5x6`) for prompting, table shape, and metric parameters?

## Dependencies

- **FEAT-01: Non-Power-of-Two S-Box Strength Metrics**: Hard dependency. Mixed alphabets need
  non-XOR strength scores under the shared evaluator.
- **FEAT-02: Research-Size Generation Fitness and Prompts**: Ordering preference. Prompt and
  fitness alignment should exist before teaching mixed-alphabet generation.
- **FEAT-03: Primary n**3 Target Coverage and Reporting**: Ordering preference. Extend the
  multi-target pipeline after primary sizes work, per PLAN-01.

## Proposed Implementation

### Parameter mapping (design first)

Resolve the Open Question: define how mixed products are expressed to prompts, table shape
expectations, and `evaluate_s_box` arguments. Prefer extending the existing three-scalar contract
or a thin explicit encoding over a second candidate type.

### Scoring and generation reuse

Wire at least one bonus product (`5x5x6`, `5x5x8`, or `5x6x6`) through `evaluate_s_box` and an
existing generation entry point (CLI, DSPy, or notebook), consuming FEAT-01 metrics. Update
prompt helpers only as needed for the chosen mapping.

### `docs/architecture/README.md`

Document the mixed-alphabet parameter convention and that scoring remains in `evaluate_s_box`.

## Manual Verification

* At least one bonus product alphabet can be generated (or supplied) and scored through the same
  pipeline; FEAT-01 strength metrics appear and XOR fields remain `None` when appropriate.
* Primary `n**3` and power-of-two paths still behave as before.
* Architecture docs state the parameter mapping so a second mixed product can follow the same
  convention without a new scoring stack.
