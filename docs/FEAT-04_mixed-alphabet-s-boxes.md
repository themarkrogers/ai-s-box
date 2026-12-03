# FEAT-04: Bonus Mixed-Alphabet S-Boxes

## Problem

The S-box producer (`ai-s-box`) lists bonus mixed product alphabets (`5x5x6`, `5x5x8`, `5x6x6`,
and similar) alongside the primary `n**3` family. That pipeline has no agreed mapping from those
products onto `input_length` / `output_length` / `num_unique_symbols`, table shape, or metric
parameters. Product-group scoring in `evaluate_s_box` covers equal-edge cubes `(Z/nZ)**3` only, so
mixed domains such as `5*5*6 == 150` currently get neither XOR nor product-group strength metrics.

Cubigma is the intended consumer of Cubigma-facing product-group scores. Its runtime cipher today
only builds equal-edge rotors (`LENGTH_OF_CUBE` in `5..11`, alphabet size `n**3`), so mixed products
are research/bonus outputs unless Cubigma later gains rectangular-cuboid support.

## Desired Behavior

At least one bonus mixed product alphabet can be generated and scored in `ai-s-box` through the same
pipeline used for primary research sizes: `list[list[str]]` candidates, `evaluate_s_box` as scoring
owner, and prompt / generation entry points that understand the chosen parameter mapping. No
parallel scoring stack. Parameter and metric conventions must stay compatible with Cubigma's 3D
coordinate / trio model so equal-edge results remain consumable and mixed results stay comparable.

## Current Behavior

### Producer (`ai-s-box`)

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
* Mixed products are documented as research targets in `ai-s-box` `docs/architecture/README.md` and
  `docs/PLAN-01_roadmap.md` only.

### Consumer (this repo, Cubigma)

* Runtime rotors are equal-edge Playfair cubes. Config validates a single `LENGTH_OF_CUBE` in
  `5..11`; `Cubigma._read_characters_file` and `prepare_machine` always pass the same value as
  `num_blocks`, `lines_per_block`, and `symbols_per_line` into `generate_cube_from_symbols`.
* The cipher unit is a **trio** (`LENGTH_OF_TRIO = 3`): three symbols, each located by `(x, y, z)`
  coordinates inside a rotor. Coordinate transforms (`_transpose_coordinates`,
  `_cyclically_permute_coordinates`, `_invert_coordinates`, `get_encrypted_coordinates`) and
  `rotate_slice_of_cube` assume one shared edge length. Slice rotation is undefined for unequal
  faces (see also `ToDo.md`).
* Lower-level helpers already hint at rectangular cuboids without wiring them into the machine
  path: `generate_cube_from_symbols(...)` accepts independent axis sizes, noise-trio sampling reads
  per-axis rotor extents, and `_get_flat_index(x, y, z, size_x, size_y)` packs coordinates with
  separate planar sizes. Config / CLI do not expose unequal factors.
* `cubigma/generate_s_box.py` is a **standalone experiment** (not on the cipher import path). It
  hard-codes a 125-symbol alphabet and builds a permutation over `125**3` **symbol trios** (artifact
  `cubigma/sbox.json` has length `1953125`). That domain is **not** the same as the producer
  Cubigma-facing model, which scores substitutions on domain size `n**3` (cube-cell /
  alphabet-index space embedded as `(Z/nZ)**3`). Prefer the producer's product-group model for
  Cubigma-facing ranking; do not treat `generate_s_box.py` as the integration contract.
* Cubigma does not yet load or apply producer S-box tables during encrypt/decrypt. Consumer work to
  ingest scored tables, or to run mixed-factor rotors, is out of scope for this ticket.

## Requirements

* Support bonus mixed alphabets listed in producer architecture notes (`5x5x6`, `5x5x8`, `5x6x6`,
  and similar products) through the same scoring and generation contracts once parameter mapping
  and metric applicability for unequal factors are decided.
* Reuse evaluator ownership and the `list[list[str]]` candidate contract; avoid a parallel
  scoring stack.
* Keep prompt / example loading in producer `data/` and `src/utils.py` (or deliberate DSPy
  replacements).
* Do not invent XOR DDT / WHT results for non-power-of-two mixed domains.
* Do not regress primary `n**3` coverage (`primary_targets` / `--primary-targets`) or power-of-two
  evaluation.
* Keep Cubigma-facing metric keys meaningful for ranking: prefer product-group strength fields over
  inventing bit-oriented scores when the domain is not `2**k`.

## Non-Goals

* Replacing primary `n**3` coverage as the first success criterion, or expanding the primary sweep
  to mixed products before at least one bonus alphabet works end-to-end.
* Pulling external constructive / GA generators into required dependencies solely to unlock
  mixed alphabets.
* Changing power-of-two XOR semantics.
* Defining cryptographic acceptance thresholds that declare a mixed-alphabet candidate "strong"
  (reporting agreed strength metrics is enough for this ticket).
* Teaching Cubigma's cipher path to accept rectangular cuboids, unequal rotor edges, or producer
  table ingestion (separate Cubigma work if/when consumption is required).
* Replacing or promoting `cubigma/generate_s_box.py` into the main cipher path.

## Constraints

* Producer architecture ownership boundaries from `ai-s-box` `AGENTS.md` and
  `docs/architecture/README.md` (packaging: `uv`, `PYTHONPATH=.`, `src.*`).
* Cubigma architecture ownership from this repo's `AGENTS.md` and `docs/architecture/README.md`:
  keep `generate_s_box.py` standalone; do not casually wire S-box generation into
  `Cubigma` / `utils.py` / `core.py`.
* Parameter mapping must be decided before implementation; do not silently overload the three
  prompt scalars with incompatible meanings.
* Prefer extending `evaluate_s_box`, prompt helpers, and `primary_targets`-style experiment drivers
  over inventing a second scoring or candidate type.
* Mixed-factor metrics must stay aligned with Cubigma's three-axis coordinate model (componentwise
  arithmetic on a three-factor abelian product), not a flattened 1D or bit-string reinterpretation.

## Assumptions

* Cubigma-facing S-boxes substitute among **alphabet indices** (cube-cell coordinates), domain size
  `a*b*c`, embedded in `(Z/aZ) x (Z/bZ) x (Z/cZ)`. This matches producer product-group scoring for
  equal edges (`a = b = c = n`) and is the model to extend for mixed products.
* Cubigma's experimental trio-domain S-box (`(n**3)**3`) remains a separate experiment and is not
  the target of this ticket's scoring contract.
* Primary cube pipeline patterns (`prompt_params_for_edge`, `evaluate_primary_targets`, CLI /
  notebook entry points) are the patterns to extend once mapping and metrics are decided.
* Equal-edge Cubigma machines remain the only runtime consumers today; mixed alphabets are scored
  for research comparability first.

## Resolved Questions (from Cubigma consumer context)

### Parameter mapping

For a mixed product `a x b x c` (e.g. `5x5x6`):

* Keep **`input_length = 3`** and **`output_length = 3`**. Cubigma's cipher unit is always a trio
  and rotors are always addressed with three coordinates; those scalars stay "3D width" markers for
  prompts, not bit widths and not a place to smuggle unequal factors.
* Set **`num_unique_symbols = a * b * c`** (the alphabet / domain size), matching how primary cubes
  use `num_unique_symbols = n**3`.
* Pass **explicit factors `(a, b, c)`** into scoring (and any mixed-alphabet experiment helper). The
  three prompt scalars alone cannot recover unequal factors (e.g. `150` does not imply `5x5x6`).
  Do not overload `input_length` / `output_length` to mean axis sizes.
* **Table shape:** prefer a layout that mirrors Cubigma cuboid construction
  (`generate_cube_from_symbols`): `a` major blocks/rows of `b * c` columns (row-major flatten =
  domain size `a*b*c`), analogous to primary tables that default to `n` rows of `n**2` columns.
  Other rectangular layouts are fine if flatten order and the product-group embedding stay
  documented together.
* **Embedding:** generalize the equal-edge little-endian product map. For factors `(a, b, c)`, flat
  index `v` maps to coordinates with the same significance order used for cubes today
  (`PRODUCT_GROUP_EMBEDDING = integer_index_base_n_le` when `a = b = c = n`). Cubigma's
  `_get_flat_index` packing is the consumer-side analogue for coordinate <-> index conversion;
  producer docs should state the exact `(a, b, c)` formula so tables round-trip.

### Strength metrics for unequal products

When `domain_size == a*b*c == num_unique_symbols` and outputs lie in `0 .. domain_size - 1`, but the
domain is **not** a perfect cube and **not** `2**k`:

* Return the same Cubigma-facing **product-group** family, extended to
  `(Z/aZ) x (Z/bZ) x (Z/cZ)`:
  * factor / shape metadata (e.g. `(a, b, c)` or equivalent; `cube_edge` stays `None` unless
    `a = b = c`)
  * `product_group_embedding` id for the mixed packing
  * `max_modular_ddt_entry` under **componentwise** modular addition/subtraction on the three
    factors
  * `max_character_sum_correlation` over nontrivial additive characters of the mixed product group
    (normalize by `domain_size`, not by a fake `n**3`)
* Keep XOR keys (`max_ddt_entry`, `max_linear_correlation`, ...) as **`None`**; do not invent
  bit-oriented scores for sizes such as `150`.
* Beyond the three prompt scalars, scoring needs the **factor triple `(a, b, c)`** (or a dedicated
  structured param). Inferring factors only from `num_unique_symbols` is insufficient.

## Open Questions

* Exact `evaluate_s_box` API shape for `(a, b, c)` (extra kwargs vs a small params object) --
  producer implementation choice, as long as factors are explicit and equal-edge calls keep working.
* Whether a first Cubigma consumption path (load a scored table, or rectangular rotors) is worth a
  separate Cubigma ticket after at least one mixed alphabet scores end-to-end in `ai-s-box`.

## Dependencies

- **Cube product-group scoring and research-size fitness** (producer): Satisfied in `evaluate_s_box`,
  `s_box_dspy_metric`, and prompt helpers for equal-edge cubes. This ticket needs a narrow
  extension of that model for unequal factors using the mapping above.
- **Primary `n**3` coverage and reporting** (producer): Satisfied in `src/primary_targets.py` and
  CLI / notebook entry points. This ticket extends those patterns rather than redefining primary
  cubes.
- **Cubigma equal-edge runtime** (consumer): Satisfied for `n` in `5..11`. Not a blocker for
  producer scoring of mixed alphabets; blocker only if this ticket were redefined to require live
  Cubigma encrypt/decrypt on mixed cuboids.

## Proposed Implementation

### Producer: wire mapping and metrics

In `ai-s-box`, implement the resolved mapping: keep `(input_length, output_length) = (3, 3)`,
`num_unique_symbols = a*b*c`, and pass explicit `(a, b, c)` into `evaluate_s_box`. Extend product-group
modular DDT / character-sum scoring to `(Z/aZ) x (Z/bZ) x (Z/cZ)` without a parallel scorer. Prefer
extending the existing three-scalar prompt contract plus a thin explicit factor encoding over a
second candidate type.

### Producer: one bonus path

Wire at least one bonus product (`5x5x6`, `5x5x8`, or `5x6x6`) through `evaluate_s_box` and an
existing generation or evaluation entry point (CLI, DSPy, notebook, or a thin helper alongside
`primary_targets`). Update prompt helpers and fitness only as needed for the chosen mapping.
Callers must consume `evaluate_s_box` results.

### Producer docs

Document the mixed-alphabet parameter convention, which metrics apply, the embedding formula, and
that scoring remains in `evaluate_s_box`. Note Cubigma's current equal-edge-only runtime so
consumers do not assume mixed tables drop into `LENGTH_OF_CUBE` machines unchanged.

### Cubigma (out of scope here)

No Cubigma cipher changes are required to complete this ticket. If consumption is desired later,
expect separate work: config for three axis sizes, coordinate / rotation math for unequal extents,
alphabet loading for `a*b*c` symbols, and a deliberate integration path that does not casually
promote `generate_s_box.py`.

## Manual Verification

* At least one bonus product alphabet can be generated (or supplied) and scored through the same
  producer pipeline; agreed product-group strength metrics appear and XOR fields remain `None`
  when appropriate.
* Primary `n**3` and power-of-two paths still behave as before.
* Producer architecture docs state the parameter mapping and `(a, b, c)` embedding so a second mixed
  product can follow the same convention without a new scoring stack.
* Documented convention remains consistent with Cubigma's trio / three-axis model
  (`input_length = output_length = 3`, domain size `a*b*c`).
