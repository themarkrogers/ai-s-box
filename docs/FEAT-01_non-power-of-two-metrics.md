# FEAT-01: Non-Power-of-Two S-Box Strength Metrics

## Problem

Research-target alphabets such as `5**3..11**3` are not `2**k` domains. The evaluator
honestly skips XOR DDT / WHT for those sizes (`max_ddt_entry` / `max_linear_correlation` are
`None`), so the project cannot objectively score or compare cryptographically strong candidates
for its primary goal sizes.

Cubigma plans to consume three-dimensional S-boxes produced by that evaluator's repository. Without
a non-`2**k` strength model aligned to Cubigma's cube geometry, scored candidates cannot be ranked
for the alphabet sizes Cubigma actually runs (`LENGTH_OF_CUBE` in `5..11`).

## Desired Behavior

`evaluate_s_box` returns meaningful differential and/or linear (or other agreed) strength
metrics for non-`2**k` research alphabets. XOR fields stay `None` when the bit-oriented path does
not apply; new semantics use distinct result keys. Power-of-two evaluation (Rijndael / DES-style)
remains unchanged. Tests assertion-back research-size scoring and regress the existing XOR path.

Metrics intended for Cubigma consumption prefer the product-group model over `(Z/nZ)**3` (see Open
Questions), not flat XOR on a `0..n**3-1` index, so scored tables remain meaningful under Cubigma's
coordinate arithmetic.

## Current Behavior

### Producer evaluator (source of this ticket)

* `src/evaluate_s_box.py` owns scoring. XOR DDT runs only when
  `domain_size == 2**num_input_length`; WHT also requires range consistency with
  `2**num_output_length`.
* Result keys today: `domain_size`, `expected_domain_size`, `domain_consistency`,
  `range_consistency`, `max_ddt_entry`, `max_linear_correlation`, `is_bent`.
* `num_unique_symbols` is accepted for API compatibility and unused by the XOR path.
* `tests/test_evaluate_s_box.py` covers Rijndael DDT, DES binary encoding, and the non-`2**k`
  skip contract.
* Architecture notes the open non-`2**k` metric design problem in that repo's
  `docs/architecture/README.md`.

Those `src/` / producer-doc paths are **not** present in the Cubigma tree. This ticket is staged
here for consumer constraints; implement the evaluator changes in the producer repository.

### Cubigma consumer (this repository)

* Cipher rotors are `n x n x n` Playfair cubes with `n = LENGTH_OF_CUBE` in `5..11`
  (`utils._read_and_validate_config`, `Cubigma._read_characters_file`). Alphabet sizes are therefore
  `n**3` in `{125, 216, 343, 512, 729, 1000, 1331}`. Sample config uses `n = 5`.
* The cipher unit is a **trio** (`LENGTH_OF_TRIO = 3`): three alphabet symbols, located as
  coordinates in the cube, then transformed by modular coordinate ops
  (`_transpose_coordinates`, `_invert_coordinates`, `_cyclically_permute_coordinates`).
* Among `5..11`, only `n = 8` yields a power-of-two alphabet (`512 = 2**9`). Cubigma still treats
  that size as an `8 x 8 x 8` coordinate cube, not as an `F_2**9` bitstring space.
* `cubigma/generate_s_box.py` is a **standalone experiment**, not imported by the cipher path
  (`AGENTS.md`, `docs/architecture/README.md`). It:
  * hard-codes a 125-symbol alphabet (`n = 5` only),
  * builds a random permutation over the **trio** domain `125**3` (about `1.95e6` entries; see
    `cubigma/sbox.json`),
  * demonstrates XOR DDT / toy WHT, with comments that full-size XOR DDT is infeasible and that
    WHT assumes a `2**n` domain.
* `cubigma/sbox.json` is a generated artifact only; it is not required runtime input for `Cubigma`.
* This tree has no `evaluate_s_box`, no `docs/PLAN-01_roadmap.md`, and no `docs/roadmap.sh`. Root
  `ToDo.md` is an informal backlog and does not define S-box metric acceptance criteria.

## Requirements

* Keep cryptographic scoring ownership in `src/evaluate_s_box.py` (producer repo); callers consume
  the result dict rather than reimplementing metrics.
* Do not invent XOR DDT / WHT values for non-power-of-two domains; leave existing XOR keys as
  `None` when that path does not apply.
* Add new or extended result keys that express the agreed non-`2**k` strength model for primary
  research sizes (`n**3` for `n` in `5..11`, domains `125` ... `1331`).
* Extend `tests/test_evaluate_s_box.py` (and related metric tests) so research-size scoring is
  assertion-backed, including regression that power-of-two behavior stays intact.
* Update the producer `docs/architecture/README.md` metric semantics once the model lands.
* When publishing metrics for Cubigma use, document how symbol indices map onto `(Z/nZ)**3` so
  Cubigma and the evaluator share one group embedding.
* Do not wire producer evaluation or `generate_s_box.py` into Cubigma's encrypt/decrypt path as
  part of this ticket.

## Non-Goals

* Changing LLM / DSPy fitness, prompts, or multi-target experiment drivers (owned by later
  tickets that consume these metrics).
* Adopting Sage, GA frameworks, analyzers, TextGrad, mypy, or CI as required dependencies of the
  producer evaluator.
* Claiming cryptographic strength for research-target candidates without agreed acceptance
  criteria for the new model.
* Overloading `max_ddt_entry` / `max_linear_correlation` with a different mathematical meaning
  on non-`2**k` domains.
* Exhaustive differential/linear scoring of **trio-domain** tables of size `(n**3)**3` (as in
  Cubigma's `generate_s_box.py` experiment). Full DDT there is computationally infeasible even for
  `n = 5` (`~1.95e6` domain => on the order of `10**12` pair ops).
* Implementing Cubigma cipher integration that substitutes or replaces Playfair cube passes with
  scored S-boxes.

## Constraints

* Producer packaging: `requires-python = ">=3.13"`; `PYTHONPATH=.` / `src.*` imports; `uv`
  packaging with `tool.uv.package = false`.
* Cubigma packaging (consumer): `requires-python = ">=3.13"`; package imports use `cubigma.*`;
  line length 120; `make test` / `make lint` via `uv`.
* XOR metrics remain bit-oriented; bridging product alphabets to (or around) that model is a
  design decision for this ticket, not an ad hoc invent-in-code shortcut.
* Preserve the candidate input shape `list[list[str]]` consumed by `evaluate_s_box`.
* Cubigma alphabet construction loads exactly `n**3` unique symbols for the configured cube edge;
  research sizes outside `5..11` are not Cubigma runtime targets today.
* Feasibility: alphabet-domain DDT over a group of order `n**3` is cheap for all Cubigma sizes
  (about `(n**3)**2` ops; ~`1.8e6` at `n = 11`). Trio-domain exhaustive DDT is not.

## Assumptions

* "Cryptographically strong" for power-of-two tables continues to mean classical differential /
  linear behavior as measured by the existing evaluator (including known caveats such as the raw
  WHT peak including the trivial coefficient).
* Primary research sizes are the first consumers of the new keys; mixed products should be able
  to reuse the same scoring ownership once parameter mapping is decided elsewhere.
* Cubigma's near-term consumer need is strength over the **alphabet** domain `n**3` (cube cells /
  symbols), matching this ticket's `125..1331` range -- not the experimental trio-domain
  permutation in `generate_s_box.py`.
* A fixed, documented bijection between candidate symbols (or row/column order in
  `list[list[str]]`) and `(Z/nZ)**3` coordinates is enough for Cubigma and the evaluator to share
  differential/linear semantics.

## Open Questions

* ~~Which differential / linear (or other) mathematical model should score non-`2**k` alphabets
  such as `5**3..11**3`?~~ **Resolved for Cubigma-oriented scoring:** use the abelian product
  group `(Z/nZ)**3` that matches Cubigma cube coordinates.
  * **Differential:** for differences `δ, Δ` in `(Z/nZ)**3`, count solutions to
    `S(x ⊕ δ) ⊖ S(x) = Δ` where `⊕` / `⊖` are componentwise mod-`n` addition/subtraction on the
    coordinate embedding of each symbol (not bitwise XOR on a flat index).
  * **Linear:** score correlations via additive characters of `(Z/nZ)**3` (equivalently, Walsh
    analysis over that group), with distinct result keys from `max_linear_correlation` /
    `is_bent`.
  * **Why:** Cubigma never treats symbol identity as an `F_2**k` vector. Coordinate transforms
    already wrap with `cube_length` (`utils._transpose_coordinates`, `_invert_coordinates`). Only
    `n = 8` makes `|alphabet|` a power of two, and even then Cubigma geometry remains
    `(Z/8Z)**3`, so XOR DDT/WHT on flat `0..511` indices would measure a different structure than
    the cipher uses.
  * **XOR keys:** keep `max_ddt_entry` / `max_linear_correlation` / `is_bent` as today's
    bit-oriented path (`None` when `domain_size` is not `2**k`). Do not overload them with
    `(Z/nZ)**3` semantics. Optional: still compute XOR metrics when `n = 8` for comparison, while
    Cubigma-facing ranking uses the product-group keys.
* What acceptance thresholds define "strong" for those sizes?
  * **Still unresolved.** Cubigma has no coded thresholds, fitness cutoffs, or scored baselines --
    `generate_s_box.py` only builds a random permutation and does not assert DDT/WHT bounds.
    Choose thresholds in the producer experiment (for example, relative ranking vs random
    permutations of the same order, or bounds scaled by domain size) before claiming candidates
    are cryptographically strong.
* How should `list[list[str]]` candidates embed into `(Z/nZ)**3`?
  * **Still unresolved in detail**, but Cubigma implies any embedding must be a bijection onto
    the `n x n x n` coordinate lattice used by `generate_cube_from_symbols` / `_find_symbol`.
    Document the chosen row-major (or other) packing beside the new metric keys.

## Proposed Implementation

### Producer: `src/evaluate_s_box.py`

Implement the `(Z/nZ)**3` differential / character-sum linear metrics as new result-dict keys
alongside the existing XOR path. Gate XOR computation as today; when XOR does not apply (and,
for Cubigma ranking, additionally whenever product-group scores are requested), compute and
return the non-`2**k` metrics instead of only structural fields plus `None` XOR values. Prefer
clear key names that do not collide with XOR semantics (for example, names that mention
modular / product-group DDT or character-sum peaks rather than `max_ddt_entry`).

Record the symbol-to-coordinate embedding next to those keys so Cubigma can reuse the same map.

### Producer: `tests/test_evaluate_s_box.py`

Add assertion-backed coverage for at least one research-size table (domain `125` / `n = 5` is the
Cubigma default, or a smaller fixture consistent with the chosen model). Keep Rijndael / DES /
skip-regression tests meaningful for the XOR keys. Prefer fixtures small enough for exact
expected peaks, plus one `n` in `5..11` smoke case if runtime allows.

### Docs

* Producer: document the chosen non-`2**k` metric keys, `(Z/nZ)**3` embedding, and semantics as
  the evaluator source of truth; replace overlapping checklist wording there with pointers to the
  FEAT set.
* Cubigma: once keys exist, update `docs/architecture/README.md` (Related material /
  `generate_s_box.py` note) so consumer docs name the product-group metrics and state that XOR
  scores are not the Cubigma-facing ranking signal. Do not treat root `ToDo.md` as the checklist.

## Manual Verification

* Rijndael / DES evaluation still matches existing producer `make test` expectations for XOR
  metrics.
* For a research-size candidate (e.g., domain `125`), evaluation returns the new non-XOR strength
  metrics (not only structural fields) and does not fabricate XOR DDT / WHT values.
* For `n = 8` (`domain_size = 512`), XOR keys may be populated by the bit-oriented path, while
  product-group keys remain available and are the ones Cubigma should prefer for ranking.
* Architecture docs describe the new keys consistently with the evaluator result dict and the
  Cubigma coordinate embedding.
* Cubigma `make test` remains green without importing the producer evaluator or promoting
  `generate_s_box.py` into the cipher path.
