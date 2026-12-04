# FEAT-05: Offline verify of logged S-box TSV files

## Problem

Candidate tables written under `logs/` (via `agent-s-box.py --save-tsv`) cannot be
re-scored offline without re-running generation. Operators have no dedicated way to
check whether an individual logged TSV is a rectangular, correctly sized, scoreable
S-box for its claimed product alphabet.

## Desired Behavior

A script under `scripts/` loads one TSV path at a time from `logs/` (or any path the
operator passes), evaluates it with `evaluate_s_box`, and reports whether that file is
scoreable for the intended product factors. Exit status and printed output make pass /
fail obvious for a single file.

## Current Behavior

* `scripts/` exists but is empty; nothing verifies logged candidates.
* `src/utils.load_s_box_tsv` / `save_s_box_tsv` round-trip TSV tables used by
  `data/` examples and by `--save-tsv`.
* `src/evaluate_s_box.evaluate_s_box` owns scoring. Equal-edge cubes infer factors from
  `domain_size == n**3`; unequal mixed products need explicit
  `product_group_factors=(a, b, c)`.
* Single-target CLI (`src/agent-s-box.py` `_run_single_target`) generates or parses,
  optionally saves, then scores. It has no "load this TSV and score" mode.
  Scoreability rejection lives in `_scoreability_rejection` (uses
  `expects_product_group_metrics`).
* `docs/ToDo.md` names logged artifacts as `logs/first-AxBxC.tsv` (e.g.,
  `first-5x5x5.tsv`, `first-5x5x7.tsv`). Existing `logs/first-5x5x5.tsv` is already a
  useful negative case (flattened size `240`, not `125`).
* Mixed unequal sizes remain blocked on the generate path without factors (`docs/BUG-02`);
  offline verify still needs explicit factors for those alphabets.

## Requirements

* Add a new runnable script under `scripts/` that verifies individual S-box TSV files
  (operator passes file path(s); focus is one file at a time, suitable for `logs/`).
* Load tables with `load_s_box_tsv`; score with `evaluate_s_box` (do not reimplement
  DDT / WHT / modular / character-sum formulas).
* For each file, determine intended `(a, b, c)` / `num_unique_symbols`, enforce table
  size with `require_requested_table_size`, run product-group scoring when factors are
  known, and apply the same scoreability notion as the CLI
  (`expects_product_group_metrics` + presence of the relevant metric keys).
* Reuse existing helpers from `src/` (and patterns already covered in `tests/` where
  useful) rather than copying large table fixtures or scoring logic.
* Print a clear per-file result (path, inferred/requested factors, domain size, key
  metrics or a specific failure reason) and use a non-zero exit when any verified file
  fails.

## Non-Goals

* Cryptographic acceptance thresholds / ranking cutoffs (still open in `docs/ToDo.md`).
* Extending `agent-s-box.py` with a `--load-tsv` mode (this feature is a `scripts/`
  tool).
* Fixing LLM generation or single-target mixed-factor prompting (`docs/BUG-02`).
* Batch directory scanning as the primary interface, CI gates, or Makefile targets
  unless needed for a thin discoverability note.

## Constraints

* Scoring ownership stays in `src/evaluate_s_box.py` (`AGENTS.md` /
  `docs/architecture/README.md`).
* Unequal products cannot infer factors from size alone; callers must pass
  `product_group_factors`.
* Prefer Cubigma-facing keys `max_modular_ddt_entry` /
  `max_character_sum_correlation` for product alphabets.
* Runtime remains `PYTHONPATH=.` / `uv run` with `requires-python >= 3.13`.
* Do not hard-code large S-box tables; load from the given TSV path.

## Assumptions

* Log naming `*AxBxC*.tsv` (as in `docs/ToDo.md`) is enough to recover factors when the
  operator does not pass them explicitly; `mixed_targets.parse_factors_arg` can parse
  the `AxBxC` token.
* Default prompt widths remain `input_length=3`, `output_length=3` (primary / mixed
  research targets).
* "Verified" means structurally valid and scoreable for the claimed alphabet, not
  "cryptographically strong."

## Open Questions

* None that block implementation: filename factor parse plus an explicit CLI override
  covers current `logs/` artifacts and odd paths; threshold policy is intentionally out
  of scope.

## Proposed Implementation

### `scripts/verify_s_box_tsv.py` (new)

Offline entry point. Suggested invocation shape:

```bash
PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/first-5x5x5.tsv
PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/first-5x5x7.tsv --factors 5x5x7
```

Per path:

1. Resolve factors: prefer `--factors` / `--mixed-factors` when given; otherwise parse an
   `AxBxC` token from the file stem (reuse `parse_factors_arg`). Fail clearly if factors
   cannot be determined for a non-cube-looking artifact.
2. `load_s_box_tsv(path)`.
3. Set `num_unique_symbols = a*b*c` via `domain_size_for_factors` /
   `prompt_params_for_factors`.
4. `require_requested_table_size(table, num_unique_symbols)`.
5. `evaluate_s_box(..., product_group_factors=(a, b, c))` (always pass explicit factors
   from the resolved triple so equal-edge and mixed paths share one code path).
6. Apply scoreability (shared helper; see below). Print metrics JSON or a compact summary
   plus stderr notes similar to `_print_metric_notes` when useful.
7. Aggregate exit codes across multiple positional paths (all must pass).

Keep the script thin: argparse + orchestration only. No LLM imports.

### Shared scoreability helper

`_scoreability_rejection` in `src/agent-s-box.py` is the behavior to preserve. Lift that
small function next to `expects_product_group_metrics` in `src/utils.py` (or an equally
small shared import surface) and call it from both the CLI and the verify script so the
two tools cannot drift. Do not change the rejection rules while moving them.

### Reuse map

| Need | Prefer |
|------|--------|
| Load / size gate | `load_s_box_tsv`, `require_requested_table_size` (`src/utils.py`) |
| Factor parse / domain size | `parse_factors_arg`, `format_factors`, `prompt_params_for_factors`, `domain_size_for_factors` (`src/mixed_targets.py`) |
| Score | `evaluate_s_box` (`src/evaluate_s_box.py`) |
| Scoreability | shared helper extracted from `_scoreability_rejection` |
| Fixture ideas for manual / optional tests | `identity_cube_table` / `identity_mixed_table` patterns already used in `tests/` |

Avoid importing the hyphenated `agent-s-box.py` module from the script; reuse `src.*`
packages instead. Optional focused tests may follow `tests/test_agent_s_box_cli.py`
offline style (temp TSV + identity table) if useful; they are not required to invent a
new test package layout.

### Docs touch (minimal)

Only if needed for discoverability: one README or ToDo line pointing at the verify
command. Do not expand architecture docs for this tooling script.

## Manual Verification

* Run the script on `logs/first-5x5x5.tsv` and confirm it fails with a clear size /
  scoreability reason (current file is flat size `240`, not `125`).
* Save a correct identity `5x5x5` table (e.g., via existing CLI `--raw-response` +
  `--save-tsv`, or `identity_cube_table(5)` written with `save_s_box_tsv`) and confirm
  the script exits `0` with non-`None` `max_modular_ddt_entry` /
  `max_character_sum_correlation` and `product_group_factors == (5, 5, 5)`.
* Verify a mixed file with `--factors 5x5x7` (or a correctly named
  `logs/first-5x5x7.tsv`) using an identity mixed table of size `175`; confirm factors
  are forwarded and product-group keys populate.
* Confirm a missing file or unparsable factors path exits non-zero with a readable
  error.
* Confirm `make test` still passes after any shared scoreability move (CLI behavior
  unchanged).
