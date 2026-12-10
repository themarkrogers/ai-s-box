# Architecture

AI S-Box is a research prototype: generate candidate substitution boxes with an LLM, then score them with classical
cryptographic metrics. The evaluator is the stable core; generation paths are experimental PoC surfaces.

![XKCD 538: Security](https://imgs.xkcd.com/comics/security.png)

<p>
  <a href="https://xkcd.com/538/">XKCD 538</a> ("Security") --
  <a href="https://xkcd.com/license.html">CC BY-NC 2.5</a>
</p>

## Components

```mermaid
flowchart LR
  researcher[Researcher]
  dataFiles["data/ TSV + system_prompt.txt"]
  gen["Generation<br/>agent-s-box / DSPy / notebooks"]
  llm["LLM backends<br/>Ollama / OpenAI"]
  eval["src/evaluate_s_box.py"]

  researcher --> gen
  dataFiles --> gen
  gen --> llm
  llm --> gen
  gen -->|"list[list[str]] candidate"| eval
  researcher --> eval
  dataFiles -.->|known examples for tests| eval
```

| Component                                              | Responsibility                                                                                                                                                                                                       |
|--------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `src/evaluate_s_box.py`                                | Flatten a 2D symbol table; score XOR DDT / WHT on `2**k` domains and product-group modular / character-sum metrics on `(Z/aZ) x (Z/bZ) x (Z/cZ)` (equal-edge cubes or explicit mixed factors); return a metrics dict |
| `src/acceptance.py`                                    | Shared cryptographic acceptance limits over an `evaluate_s_box` result dict (product-group and XOR branches); used by CLI, verify, generation retries, and DSPy pass/fail                                            |
| `src/utils.py` + `data/`                               | Build prompts from the system template and known S-boxes; parse LLM Python/`s_box` output; call Ollama                                                                                                               |
| `src/generation_notes.py`                              | Read / append the JSON Lines cross-run notes file (one generation attempt per line, filtered by target); no prompt text, scoring, or acceptance logic                                                               |
| `src/dspy_utils.py` + `notebooks/generate_s_box.ipynb` | DSPy module / BootstrapFewShot with a metric adapter over `evaluate_s_box`                                                                                                                                           |
| `src/primary_targets.py`                               | Primary `n**3` parameter mapping (`3,3,n**3` for `n` in `5..11`) and evaluation-only multi-target report helpers                                                                                                     |
| `src/mixed_targets.py`                                 | Bonus mixed product mapping (`3,3,a*b*c` plus explicit `(a,b,c)`) and evaluation-only helpers                                                                                                                        |
| `src/agent-s-box.py`                                   | CLI PoC entry (default `3,3,125`, `--primary-targets`, or `--bonus-mixed`): candidate + metrics, or a clear parse/LM error                                                                                           |

Dependency direction in practice:

`entry scripts / notebooks -> utils or dspy_utils -> LLM`, and independently `entry scripts / notebooks / tests ->
primary_targets or mixed_targets -> evaluate_s_box` (or directly to `evaluate_s_box`).

Scoring should not depend on DSPy, Ollama, or notebooks.

## Domain concepts

Formulas and worked comparisons live in [S-box metrics mathematics](../explanation/s-box-metrics.md). Ownership stays in
`src/evaluate_s_box.py`.

* **S-box table**: `list[list[str]]` of output symbols. Hex and binary strings are preferred; other tokens get an ad hoc
  integer mapping inside the evaluator. Use `symbol_encoding="binary"` for DES-style width-padded binary tokens.
* **Parameters**: `input_length`, `output_length`, `num_unique_symbols` describe the intended alphabet in prompts. The
  evaluator's XOR DDT/WHT path treats `num_input_length` / `num_output_length` as bit widths when checking `2**n`
  domains. Product-group scoring infers equal-edge cube `n` from `domain_size == n**3` (not from `num_input_length`), or
  uses explicit `product_group_factors=(a, b, c)` for mixed alphabets, and requires `num_unique_symbols == domain_size`.
* **Metrics (XOR / bit-oriented)**: `domain_consistency`, `range_consistency`, `max_ddt_entry`,
  `max_linear_correlation`, `is_bent`. See the function docstring in `evaluate_s_box.py`. `max_ddt_entry` /
  `max_linear_correlation` are `None` when XOR metrics do not apply; those keys are never overloaded with product-group
  meaning.
* **Metrics (product-group / Cubigma-facing)**: when `domain_size == a*b*c`, `num_unique_symbols == domain_size`, every
  parsed output lies in `0 .. domain_size - 1`, and factors are known (inferred equal-edge `n` or explicit `(a, b, c)`):
  * `product_group_factors`: `(a, b, c)` used for scoring (`None` when inactive)
  * `cube_edge`: `n` when `a = b = c = n`; otherwise `None` for unequal mixed products
  * `product_group_embedding`: `integer_index_base_n_le`: flat index `v` maps to `(v % a, (v // a) % b, v // (a * b))`
    in `(Z/aZ) x (Z/bZ) x (Z/cZ)` (equal-edge cubes use `a = b = c = n`; parsed cell integers use the same map)
  * `max_modular_ddt_entry`: max DDT count for nonzero input differences under componentwise modular
    addition/subtraction on the three factors
  * `max_character_sum_correlation`: max `|W(α, β)| / domain_size` over nontrivial additive characters of the product
    group (trivial `(0, 0)` excluded)

Otherwise those product-group fields are `None`. Unequal domains cannot infer factors from size alone (e.g., `150` does 
not imply `5x5x6`); callers must pass `product_group_factors`. For Cubigma ranking, prefer these keys even when `n = 8`
also populates XOR metrics (`512 = 2**9`). Cubigma's runtime cipher today is equal-edge only (`LENGTH_OF_CUBE`); mixed
tables are research outputs unless a consumer later adds rectangular-cuboid support.

## Research targets

The project goal is to produce cryptographically strong S-boxes for uncommon sizes, especially:

* `3 x 3` with `n**3` symbols for `n` in `5..11` (125 ... 1331)
* bonus mixed alphabets such as `5x5x6`, `5x5x8`, `5x6x6`, and similar products listed in the original project notes

Primary `n**3` alphabets use the prompt / CLI parameter triple `input_length=3`, `output_length=3`,
`num_unique_symbols=n**3` and are scored with the `(Z/nZ)**3` product-group metrics above. XOR DDT / WHT remain `None`
when the domain is not `2**k`; the evaluator does not invent bit-oriented scores for sizes such as `125`. Multi-`n`
coverage and per-target reporting live in `src/primary_targets.py` and the `--primary-targets` CLI path.

Bonus mixed products (e.g., `5x5x6`) keep `input_length=3`, `output_length=3`, set `num_unique_symbols=a*b*c`, and pass
explicit `product_group_factors=(a, b, c)` into `evaluate_s_box`. Preferred table layout is `a` rows of `b*c` columns
(row-major flatten equals the domain size); the embedding formula above is authoritative for flat index <-> coordinates.
Helpers and the `--bonus-mixed` CLI path live in `src/mixed_targets.py`. Broader backlog notes remain in
[ToDo.md](../ToDo.md). Non-LLM generators and external analyzers are summarized in
[alternative-approaches.md](../alternative-approaches.md).

## Sources of truth

* Reference tables and prompt template: `data/`
* Metric definitions: `src/evaluate_s_box.py`
* Cryptographic acceptance / strength policy: `src/acceptance.py`
* Metric mathematics (explanation): [s-box-metrics.md](../explanation/s-box-metrics.md)
* Dependencies: `pyproject.toml` / `uv.lock`

## External references

* [S-box](https://en.wikipedia.org/wiki/S-box)
* [Rijndael S-box](https://en.wikipedia.org/wiki/Rijndael_S-box)
* [DES supplementary material](https://en.wikipedia.org/wiki/DES_supplementary_material)
* DSPy tutorials: [video 1](https://www.youtube.com/watch?v=41EfOY0Ldkc),
  [video 2](https://www.youtube.com/watch?v=_ROckQHGHsU)
* [TextGrad tutorial](https://www.youtube.com/watch?v=Qks4UEsRwl0) (future optimizer idea; not a PoC runtime dependency)
