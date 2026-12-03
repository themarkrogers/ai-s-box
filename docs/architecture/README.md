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
| `src/evaluate_s_box.py` | Flatten a 2D symbol table, compute DDT / WHT when domains are bit-sized, return a metrics dict |
| `src/utils.py` + `data/` | Build prompts from the system template and known S-boxes; parse LLM Python/`s_box` output; call Ollama |
| `src/dspy_utils.py` + `notebooks/generate_s_box.ipynb` | DSPy module / BootstrapFewShot with a metric adapter over `evaluate_s_box` |
| `src/agent-s-box.py` | CLI PoC entry (default parameters `3,3,125`): candidate + metrics, or a clear parse/LM error |

Dependency direction in practice:

`entry scripts / notebooks -> utils or dspy_utils -> LLM`, and independently
`entry scripts / notebooks / tests -> evaluate_s_box`.

Scoring should not depend on DSPy, Ollama, or notebooks.

## Domain concepts

* **S-box table** -- `list[list[str]]` of output symbols. Hex and binary strings are preferred;
  other tokens get an ad hoc integer mapping inside the evaluator. Use `symbol_encoding="binary"`
  for DES-style width-padded binary tokens.
* **Parameters** -- `input_length`, `output_length`, `num_unique_symbols` describe the intended
  alphabet in prompts. The evaluator's DDT/WHT path treats `num_input_length` / `num_output_length`
  as bit widths when checking `2**n` domains.
* **Metrics** -- `domain_consistency`, `range_consistency`, `max_ddt_entry`,
  `max_linear_correlation`, `is_bent`. See the function docstring in `evaluate_s_box.py`.
  `max_ddt_entry` / `max_linear_correlation` are `None` when XOR metrics do not apply.

## Research targets

The project goal is to produce cryptographically strong S-boxes for uncommon sizes, especially:

* `3 x 3` with `n**3` symbols for `n` in `5..11` (125 ... 1331)
* bonus mixed alphabets such as `5x5x6`, `5x5x8`, `5x6x6`, and similar products listed in the
  original project notes

Those sizes often are not `2**k` domains. Bridging non-power-of-two alphabets to (or around) the
current XOR DDT / WHT evaluator is an open design problem. The PoC documents skips; it does not
invent XOR scores for domains such as `125`. Follow-on metric work is listed in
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
