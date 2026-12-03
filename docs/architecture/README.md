# Architecture

AI S-Box is a research prototype: generate candidate substitution boxes with an LLM, then score
them with classical cryptographic metrics. The evaluator is the stable core; generation paths are
experimental PoC surfaces.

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

| Component | Responsibility |
| --- | --- |
| `src/evaluate_s_box.py` | Flatten a 2D symbol table; score XOR DDT / WHT on `2**k` domains and `(Z/nZ)**3` modular / character-sum metrics on cube domains; return a metrics dict |
| `src/utils.py` + `data/` | Build prompts from the system template and known S-boxes; parse LLM Python/`s_box` output; call Ollama |
| `src/dspy_utils.py` + `notebooks/generate_s_box.ipynb` | DSPy module / BootstrapFewShot with a metric adapter over `evaluate_s_box` |
| `src/primary_targets.py` | Primary `n**3` parameter mapping (`3,3,n**3` for `n` in `5..11`) and evaluation-only multi-target report helpers |
| `src/agent-s-box.py` | CLI PoC entry (default `3,3,125`, or `--primary-targets` sweep): candidate + metrics, or a clear parse/LM error |

Dependency direction in practice:

`entry scripts / notebooks -> utils or dspy_utils -> LLM`, and independently
`entry scripts / notebooks / tests -> primary_targets -> evaluate_s_box` (or directly to
`evaluate_s_box`).

Scoring should not depend on DSPy, Ollama, or notebooks.

## Domain concepts

* **S-box table** -- `list[list[str]]` of output symbols. Hex and binary strings are preferred;
  other tokens get an ad hoc integer mapping inside the evaluator. Use `symbol_encoding="binary"`
  for DES-style width-padded binary tokens.
* **Parameters** -- `input_length`, `output_length`, `num_unique_symbols` describe the intended
  alphabet in prompts. The evaluator's XOR DDT/WHT path treats `num_input_length` /
  `num_output_length` as bit widths when checking `2**n` domains. Product-group scoring infers
  cube edge `n` from `domain_size == n**3` (not from `num_input_length`) and requires
  `num_unique_symbols == domain_size`.
* **Metrics (XOR / bit-oriented)** -- `domain_consistency`, `range_consistency`, `max_ddt_entry`,
  `max_linear_correlation`, `is_bent`. See the function docstring in `evaluate_s_box.py`.
  `max_ddt_entry` / `max_linear_correlation` are `None` when XOR metrics do not apply; those keys
  are never overloaded with product-group meaning.
* **Metrics (product-group / Cubigma-facing)** -- when `domain_size` is a perfect cube `n**3`
  (`n >= 2`), `num_unique_symbols == domain_size`, and every parsed output lies in
  `0 .. n**3 - 1`:
  * `cube_edge` -- the integer `n`
  * `product_group_embedding` -- currently `integer_index_base_n_le`: flat index `v` maps to
    `(v % n, (v // n) % n, v // n**2)` in `(Z/nZ)**3` (parsed cell integers use the same map)
  * `max_modular_ddt_entry` -- max DDT count for nonzero input differences under componentwise
    mod-`n` addition/subtraction
  * `max_character_sum_correlation` -- max `|W(α, β)| / n**3` over nontrivial additive characters
    of `(Z/nZ)**3` (trivial `(0, 0)` excluded)
  Otherwise those product-group fields are `None`. For Cubigma ranking, prefer these keys even when
  `n = 8` also populates XOR metrics (`512 = 2**9`).

## Research targets

The project goal is to produce cryptographically strong S-boxes for uncommon sizes, especially:

* `3 x 3` with `n**3` symbols for `n` in `5..11` (125 ... 1331)
* bonus mixed alphabets such as `5x5x6`, `5x5x8`, `5x6x6`, and similar products listed in the
  original project notes

Primary `n**3` alphabets use the prompt / CLI parameter triple
`input_length=3`, `output_length=3`, `num_unique_symbols=n**3` and are scored with the
`(Z/nZ)**3` product-group metrics above. XOR DDT / WHT remain `None` when the domain is not
`2**k`; the evaluator does not invent bit-oriented scores for sizes such as `125`. Multi-`n`
coverage and per-target reporting live in `src/primary_targets.py` and the
`--primary-targets` CLI path ([FEAT-03](../FEAT-03_primary-n-cubed-targets.md)); mixed products
are [FEAT-04](../FEAT-04_mixed-alphabet-s-boxes.md). Broader backlog notes remain in
[roadmap.sh](../roadmap.sh). Non-LLM generators and external analyzers are summarized in
[alternative-approaches.md](../alternative-approaches.md).

## Sources of truth

* Reference tables and prompt template: `data/`
* Metric definitions: `src/evaluate_s_box.py`
* Dependencies: `pyproject.toml` / `uv.lock`

## External references

* [S-box](https://en.wikipedia.org/wiki/S-box)
* [Rijndael S-box](https://en.wikipedia.org/wiki/Rijndael_S-box)
* [DES supplementary material](https://en.wikipedia.org/wiki/DES_supplementary_material)
* DSPy tutorials: [video 1](https://www.youtube.com/watch?v=41EfOY0Ldkc),
  [video 2](https://www.youtube.com/watch?v=_ROckQHGHsU)
* [TextGrad tutorial](https://www.youtube.com/watch?v=Qks4UEsRwl0) (future optimizer idea; not a
  PoC runtime dependency)
