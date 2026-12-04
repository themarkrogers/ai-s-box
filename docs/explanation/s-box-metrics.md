# S-Box Metrics Mathematics

This page explains the cryptographic scores computed by `src/evaluate_s_box.py`. The evaluator is the source of truth
for formulas and result keys; this document is the human-oriented account of what those scores mean and when each path
applies.

An S-box here is a map `S` from a finite input alphabet to a finite output alphabet, represented as a 2D table of symbol
strings that flattens row-major into a list `sbox_list[x]`. Cell strings are parsed as hex, binary, or an ad hoc string
map (`symbol_encoding`).

Two independent mathematical models may run on the same table:

| Model                          | Ambient structure                                                       | Result keys                                                                    |
|--------------------------------|-------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| XOR / bit-oriented             | Vectors over `GF(2)` of widths `num_input_length` / `num_output_length` | `max_ddt_entry`, `max_linear_correlation`, `is_bent`                           |
| Product-group / Cubigma-facing | `(Z/aZ) x (Z/bZ) x (Z/cZ)`                                              | `max_modular_ddt_entry`, `max_character_sum_correlation`, plus factor metadata |

XOR keys stay `None` when the bit path does not apply. Product-group keys stay `None` when factors are unknown or the
table fails the product-group gate. The paths never overload each other's keys.

## When each path runs

**XOR DDT** runs only when `domain_size == 2**num_input_length` (`domain_consistency`).

**XOR WHT / bent** also need `max(sbox_list) < 2**num_output_length` (`range_consistency`).

**Product-group metrics** run when all of the following hold:

* factors `(a, b, c)` are known -- either passed as `product_group_factors`, or inferred as `(n, n, n)` when
  `domain_size == n**3` for an integer `n >= 2`
* `domain_size == a * b * c`
* `num_unique_symbols == domain_size` (avoids accidental cubes such as DES domain `64 = 4**3`)
* every parsed output lies in `0 .. domain_size - 1`

Unequal products such as `5 x 5 x 6` (domain `150`) cannot recover factors from size alone; callers must pass
`product_group_factors`. Equal-edge cubes such as `5**3 == 125` are inferred.

For Cubigma-style ranking, prefer product-group keys even when `n = 8` also populates XOR metrics (`512 = 2**9`),
because the cipher geometry is still an `8 x 8 x 8` coordinate cube.

## Product-group embedding

Flat integer index `v` embeds as little-endian product digits:

```text
(v % a, (v // a) % b, v // (a * b))  in  (Z/aZ) x (Z/bZ) x (Z/cZ)
```

Equal-edge cubes use `a = b = c = n`. The evaluator records this choice as `product_group_embedding =
"integer_index_base_n_le"` (historical id; mixed factors reuse the same formula). The inverse is `c0 + a*c1 + a*b*c2`.

`cube_edge` is `n` when `a = b = c = n`; otherwise `None` for unequal mixed products. `product_group_factors` holds the
`(a, b, c)` actually used for scoring.

Preferred table layouts for research helpers: equal-edge cubes default to `n` rows of `n**2` columns; mixed products
default to `a` rows of `b*c` columns. Flattening is always row-major; coordinates come from the embedding above, not
from row/column indices alone.

## XOR difference distribution (bit-oriented)

For each input difference `dx` and output difference `dy` over bitwise XOR:

```text
DDT[dx][dy] = |{ x : S(x) XOR S(x XOR dx) = dy }|
```

`max_ddt_entry` is the maximum of `DDT[dx][dy]` over `dx != 0` (all `dy`). Lower is stronger differential uniformity.
The AES / Rijndael S-box has `max_ddt_entry == 4` on domain `256`.

## XOR Walsh-Hadamard (bit-oriented)

With `GF(2)` inner products `<u, v>` equal to the parity of `u & v`:

```text
W(α, β) = sum_x  (-1)^{ <α, x> XOR <β, S(x)> }
```

`max_linear_correlation` is `max |W(α, β)| / 2**num_input_length` over all computed `(α, β)`. The current implementation
includes the trivial coefficient, so treat this as a raw WHT peak rather than a published nonlinearity score that
already excludes `(0, 0)`.

`is_bent` is a simplified check: `num_input_length` even, `num_output_length == num_input_length/2`, and the
non-normalized peak equals `2**(num_input_length/2)`. Multi-bit bentness is richer in the literature; this flag follows
the evaluator's simplified criterion.

## Modular difference distribution (product group)

Differences use componentwise modular arithmetic on the embedded coordinates, not XOR on flat indices. For nonzero input
difference `δ` and output difference `Δ` in `(Z/aZ) x (Z/bZ) x (Z/cZ)`:

```text
|{ x : S(x ⊕ δ) ⊖ S(x) = Δ }|
```

where `⊕` / `⊖` are componentwise add / subtract mod each factor. `max_modular_ddt_entry` is the maximum of those counts
over all nonzero `δ` and all `Δ`.

An identity permutation on the whole domain yields the worst-case peak equal to `domain_size` (every nonzero `δ`
produces a single output difference with full multiplicity). Stronger tables drive this peak down.

## Acceptance policy (research PoC)

Shared cryptographic cutoffs live in `src/acceptance.py` (not in the evaluator). Callers treat a candidate as accepted
when scoreable metrics meet these limits. This is a research gate, not a Cubigma security proof.

**Product-group** (when `max_modular_ddt_entry` / `max_character_sum_correlation` are present), factors `(a, b, c)`,
`N = a * b * c`:

* `max_modular_ddt_entry <= max(4, max(a, b, c))`
* `max_character_sum_correlation <= 3.0 / sqrt(N)`

**XOR** (when product-group keys are absent and `max_ddt_entry` is present with `domain_consistency`):

* `max_ddt_entry <= 4`

Product-group wins whenever those keys are populated, including dual-path cubes such as `512 = 8**3 = 2**9`. DSPy
boolean pass/fail uses the same helpers; float fitness remains a continuous ranking signal.

## Character-sum correlation (product group)

Additive characters of the product group are

```text
χ_γ(z) = exp( 2πi * sum_i γ_i z_i / factor_i )
```

for `γ, z` in `(Z/aZ) x (Z/bZ) x (Z/cZ)`. The bilinear Walsh-style sums are

```text
W(α, β) = sum_x  χ_α(x) * conj( χ_β(S(x)) )
```

`max_character_sum_correlation` is `max |W(α, β)| / domain_size` over all pairs except the trivial `(α, β) = (0, 0)`.
The implementation evaluates each fixed `β` via a 3D DFT over the product group (naive length-`a`, `b`, `c` DFTs on
little-endian flat order).

Identity maps again peak at `1.0`. Lower peaks indicate weaker linear structure under this group.

## Worked comparisons

AES forward table (`8`, `8`, `256`): XOR path only -- `max_ddt_entry == 4`, product-group inactive (`256` is not a
perfect cube). Acceptance: **accept** (`max_ddt_entry <= 4`).

Identity on `n = 5` (`3`, `3`, `125`): XOR skipped; product-group active with `product_group_factors=(5,5,5)`,
`max_modular_ddt_entry == 125`, `max_character_sum_correlation == 1.0`. Limits are modular `<= 5` and character-sum
`<= 3/sqrt(125) ≈ 0.268`. Acceptance: **reject** (identity-class peaks).

Identity on mixed `5x5x6` with explicit factors: XOR skipped; `cube_edge is None`; `max_modular_ddt_entry == 150`,
`max_character_sum_correlation == 1.0`. Acceptance: **reject**.

Without `product_group_factors`, the same domain-`150` table leaves product-group keys `None`.

## Related material

* Metric ownership and research targets: [Architecture](../architecture/README.md)
* Metric formulas: `src/evaluate_s_box.py`
* Acceptance / strength policy: `src/acceptance.py`
* Primary / mixed helpers: `src/primary_targets.py`, `src/mixed_targets.py`
* Classical background: [S-box](https://en.wikipedia.org/wiki/S-box),
  [Rijndael S-box](https://en.wikipedia.org/wiki/Rijndael_S-box)
