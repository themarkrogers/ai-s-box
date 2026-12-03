# Alternative Approaches (Non-LLM / Non-DSPy)

This repository's near-term PoC generates uncommon-alphabet S-box candidates with an LLM / DSPy
path and scores them with `evaluate_s_box`. Literature and existing tooling more often use
constructive algebraic methods or evolutionary search, plus dedicated analyzers. Those approaches
are documented here for later tickets -- they are not wired into the PoC runtime.

## How an alternative would plug in

Any generator that can emit `list[list[str]]` (or a flat list that is reshaped) can call
`evaluate_s_box` the same way the LLM path does. For power-of-two domains, XOR DDT / WHT metrics
apply. For research targets such as `5**3 == 125` and mixed products with explicit factors,
product-group modular DDT and character-sum correlation apply (see
[s-box-metrics.md](explanation/s-box-metrics.md)). XOR keys remain `None` when the bit path does
not apply.

## Constructive / algebraic baselines

Classical AES-style S-boxes are built from finite-field inversion plus affine transforms (the
Rijndael construction). Adapting that pattern to product alphabets (`n**3` for `n` in `5..11`) is
an open research question captured historically in `docs/ToDo.md`. Value: reproducible, analyzable
structure. Cost: requires a clear algebraic model for the target alphabet; may not map cleanly to
non-bit domains.

## External resources to consider

### Sage `SBox`

SageMath's cryptography utilities include an `SBox` abstraction aimed at bit-oriented boxes, with
built-in differential and linear properties. Good for verifying known `2**k` designs and comparing
against this repo's evaluator on AES / DES-style tables. Fit for non-`2**k` targets is limited
unless you redefine the ambient group. Adoption cost: Sage dependency and a thin adapter that
converts Sage objects into `list[list[str]]` for `evaluate_s_box`.

### `sboxanalyzer`

Analyzer-focused tooling for studying S-box cryptographic properties. Useful as an external check
on candidates this project generates, especially once power-of-two metrics are trusted. Less useful
as a generator for uncommon alphabets. Adoption cost: integrate as an optional comparison harness,
not as a required runtime dependency.

### `dynSboxGA` and other GA / evolutionary generators

Genetic-algorithm style search is a mature practical path for optimizing differential and linear
criteria on bit-oriented S-boxes. Strong fit when fitness can be DDT / LAT based. For this project's
`n**3` and mixed product targets, a GA can already use `max_modular_ddt_entry` /
`max_character_sum_correlation` as fitness once wired; acceptance thresholds for "strong" remain
experiment-owned rather than hard-coded cryptographic criteria. Adoption cost: new generator
package, fitness wiring into (or beside) `evaluate_s_box`, and experiment tracking.

## Why they are not the PoC runtime yet

* The stated PoC strategy is LLM / DSPy for uncommon alphabets.
* Pulling Sage, GA frameworks, or analyzers into core dependencies would expand scope without
  changing the evaluator ownership model.
* Absolute cryptographic acceptance thresholds for product-group sizes are still unresolved; DSPy
  uses loose optimization bounds only.

Prefer documenting and roadmapping these options, then opening a focused follow-on ticket when a
baseline comparison or constructive generator is ready.
