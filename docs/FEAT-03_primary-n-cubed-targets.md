# FEAT-03: Primary n**3 Target Coverage and Reporting

## Problem

The PoC exercises a single default research size (`3,3,125`). The project goal requires producing
and reporting scored candidates across the full primary set (`n**3` for each `n` in `5..11`), but
parameters and experiment entry points are oriented around one alphabet rather than systematic
coverage.

## Desired Behavior

Researchers can generate and evaluate candidates for each primary target `n` in `5..11` (domains
`125` ... `1331`) through the existing scoring and generation contracts. Per-`n` metrics are
recorded or reported so progress toward "strong" under the agreed FEAT-01 criteria is observable.
Library code does not hard-code a single research alphabet as the only supported size.

## Current Behavior

* `src/agent-s-box.py` defaults to `--input-length 3`, `--output-length 3`,
  `--num-unique-symbols 125`, with CLI overrides for the three scalars.
* DSPy question parsing (`_parse_question_params`) expects a comma triple
  `n_in,n_out,n_sym`; few-shot demos are Rijndael `8,8,256`.
* Architecture states primary targets as `3 x 3` with `n**3` symbols for `n` in `5..11`
  (`docs/architecture/README.md`).
* No first-class sweep, report, or batch entry point covers the full `n` range.

## Requirements

* Support primary research sizes: `3 x 3` tables with `n**3` symbols for each `n` in `5..11`.
* Ensure parameters, parsing expectations, and experiment entry points support those domain sizes
  without hard-coding one alphabet in library code.
* Record or report per-target metrics so success against the primary goal set is observable.
* Reuse `evaluate_s_box` as the scoring owner and preserve `list[list[str]]` / prompt contracts
  from `data/` + `src/utils.py` (or deliberate DSPy replacements).
* Keep power-of-two evaluation available as a baseline; do not regress Rijndael / DES tests.

## Non-Goals

* Bonus mixed alphabets such as `5x5x6` (FEAT-04).
* Defining the non-`2**k` metric model (FEAT-01) or DSPy fitness wiring (FEAT-02).
* Adopting external generators (Sage / GA / etc.) as required runtime dependencies.

## Constraints

* Packaging and import rules from `AGENTS.md` (`uv`, `PYTHONPATH=.`, `src.*`).
* Prefer extending CLI / notebook / thin experiment drivers over inventing a second scoring stack.

## Assumptions

* Primary parameter convention remains compatible with the PoC triple
  (`input_length=3`, `output_length=3`, `num_unique_symbols=n**3`) unless FEAT-01 documents a
  required change to how those scalars feed the new metrics.
* LLM / DSPy remains a valid generation path for producing candidates per `n`.

## Dependencies

- **FEAT-01: Non-Power-of-Two S-Box Strength Metrics**: Hard dependency. Per-`n` reports need
  meaningful strength metrics, not XOR skips alone.
- **FEAT-02: Research-Size Generation Fitness and Prompts**: Ordering preference. Implementing
  fitness/prompt alignment first makes generation sweeps optimize on real metrics; evaluation-only
  reporting could proceed after FEAT-01 alone.

## Proposed Implementation

### Experiment entry points (`src/agent-s-box.py`, `notebooks/generate_s_box.ipynb`, and/or a
thin driver under `src/`)

Add a way to run generation and/or evaluation across each `n` in `5..11` (loop, CLI multi-target
mode, or notebook cells) that sets `num_unique_symbols = n**3` with the established `3,3,*`
prompt convention. Avoid burying a single hardcoded research size inside shared library helpers
used for arbitrary parameters.

### Reporting

Emit per-`n` metric summaries (stdout, JSON, or notebook tables) from `evaluate_s_box` results so
operators can compare candidates and track strength under FEAT-01 acceptance criteria.

### `docs/architecture/README.md`

Confirm primary-target coverage and how parameters map for the `n**3` family once the sweep
exists.

## Manual Verification

* Running the multi-target path covers each `n` in `5..11` and reports per-`n` metrics from
  `evaluate_s_box` (including FEAT-01 strength keys).
* A single-`n` run (e.g., `125`) still works via existing CLI flags or equivalent.
* `make test` power-of-two assertions remain meaningful.
