# FEAT-01: Non-Power-of-Two S-Box Strength Metrics

## Problem

Research-target alphabets such as `5**3..11**3` are not `2**k` domains. The evaluator
honestly skips XOR DDT / WHT for those sizes (`max_ddt_entry` / `max_linear_correlation` are
`None`), so the project cannot objectively score or compare cryptographically strong candidates
for its primary goal sizes.

## Desired Behavior

`evaluate_s_box` returns meaningful differential and/or linear (or other agreed) strength
metrics for non-`2**k` research alphabets. XOR fields stay `None` when the bit-oriented path does
not apply; new semantics use distinct result keys. Power-of-two evaluation (Rijndael / DES-style)
remains unchanged. Tests assertion-back research-size scoring and regress the existing XOR path.

## Current Behavior

* `src/evaluate_s_box.py` owns scoring. XOR DDT runs only when
  `domain_size == 2**num_input_length`; WHT also requires range consistency with
  `2**num_output_length`.
* Result keys today: `domain_size`, `expected_domain_size`, `domain_consistency`,
  `range_consistency`, `max_ddt_entry`, `max_linear_correlation`, `is_bent`.
* `num_unique_symbols` is accepted for API compatibility and unused by the XOR path.
* `tests/test_evaluate_s_box.py` covers Rijndael DDT, DES binary encoding, and the non-`2**k`
  skip contract.
* Architecture notes the open non-`2**k` metric design problem in
  `docs/architecture/README.md`.

## Requirements

* Keep cryptographic scoring ownership in `src/evaluate_s_box.py`; callers consume the result
  dict rather than reimplementing metrics.
* Do not invent XOR DDT / WHT values for non-power-of-two domains; leave existing XOR keys as
  `None` when that path does not apply.
* Add new or extended result keys that express the agreed non-`2**k` strength model for primary
  research sizes (`n**3` for `n` in `5..11`, domains `125` ... `1331`).
* Extend `tests/test_evaluate_s_box.py` (and related metric tests) so research-size scoring is
  assertion-backed, including regression that power-of-two behavior stays intact.
* Update `docs/architecture/README.md` metric semantics once the model lands; point
  `docs/roadmap.sh` / `docs/ToDo.md` at `docs/PLAN-01_roadmap.md` and the FEAT tickets instead of
  duplicating the non-`2**k` checklist.

## Non-Goals

* Changing LLM / DSPy fitness, prompts, or multi-target experiment drivers (owned by later
  tickets that consume these metrics).
* Adopting Sage, GA frameworks, analyzers, TextGrad, mypy, or CI as required dependencies.
* Claiming cryptographic strength for research-target candidates without agreed acceptance
  criteria for the new model.
* Overloading `max_ddt_entry` / `max_linear_correlation` with a different mathematical meaning
  on non-`2**k` domains.

## Constraints

* `requires-python = ">=3.13"`; `PYTHONPATH=.` / `src.*` imports; `uv` packaging with
  `tool.uv.package = false`.
* XOR metrics remain bit-oriented; bridging product alphabets to (or around) that model is a
  design decision for this ticket, not an ad hoc invent-in-code shortcut.
* Preserve the candidate input shape `list[list[str]]` consumed by `evaluate_s_box`.

## Assumptions

* "Cryptographically strong" for power-of-two tables continues to mean classical differential /
  linear behavior as measured by the existing evaluator (including known caveats such as the raw
  WHT peak including the trivial coefficient).
* Primary research sizes are the first consumers of the new keys; mixed products should be able
  to reuse the same scoring ownership once parameter mapping is decided elsewhere.

## Open Questions

* Which differential / linear (or other) mathematical model should score non-`2**k` alphabets
  such as `5**3..11**3`, and what acceptance thresholds define "strong" for those sizes?

## Proposed Implementation

### `src/evaluate_s_box.py`

Resolve the metric model and acceptance criteria (Open Questions), then implement them as new or
extended result-dict keys alongside the existing XOR path. Gate XOR computation as today; when
XOR does not apply, compute and return the non-`2**k` metrics instead of only structural fields
plus `None` XOR values. Prefer clear key names that do not collide with XOR semantics.

### `tests/test_evaluate_s_box.py`

Add assertion-backed coverage for at least one research-size table (e.g., domain `125` or a
smaller fixture consistent with the chosen model). Keep Rijndael / DES / skip-regression tests
meaningful for the XOR keys.

### `docs/architecture/README.md`, `docs/roadmap.sh`, `docs/ToDo.md`

Document the chosen non-`2**k` metric keys and semantics as a source of truth. Replace overlapping
checklist wording in `roadmap.sh` / `ToDo.md` with pointers to PLAN-01 and the FEAT set.

## Manual Verification

* Rijndael / DES evaluation still matches existing `make test` expectations for XOR metrics.
* For a research-size candidate (e.g., domain `125`), evaluation returns the new non-XOR strength
  metrics (not only structural fields) and does not fabricate XOR DDT / WHT values.
* Architecture docs describe the new keys consistently with the evaluator result dict.
