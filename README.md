# AI S-Box

Experimental tooling that asks an LLM to propose cryptographic S-boxes, then scores candidates with classical XOR
metrics on power-of-two domains and product-group modular / character-sum metrics on `(Z/aZ) x (Z/bZ) x (Z/cZ)`
alphabets (including Cubigma-facing `n**3` cubes).

You are in the right place if you want to:

* score a candidate S-box table with difference-distribution and linear / character-sum metrics
* run a proof-of-concept LLM / DSPy path aimed at uncommon alphabet sizes (for example `3,3,125`)
* sweep primary cube edges `n` in `5..11` or bonus mixed products such as `5x5x6`

## Example

Pass a known S-box as a 2D table of hex strings into `evaluate_s_box`. For the Rijndael / AES S-box (`8`-bit in, `8`-bit
out), evaluation reports domain consistency and differential uniformity via the maximum nonzero DDT entry:

```text
domain_size: 256
expected_domain_size: 256
domain_consistency: True
range_consistency: True
max_ddt_entry: 4
max_linear_correlation: 1.0
is_bent: False
max_modular_ddt_entry: None
```

`max_ddt_entry: 4` matches the well-known differential uniformity of the AES S-box. The returned
`max_linear_correlation` currently includes the trivial Walsh coefficient, so treat that field as a raw WHT peak rather
than a published nonlinearity score.

For a research cube such as identity on domain `125` (`n = 5`), XOR metrics stay `None` and product-group scores
populate instead:

```text
domain_size: 125
domain_consistency: False
max_ddt_entry: None
cube_edge: 5
product_group_factors: (5, 5, 5)
max_modular_ddt_entry: 125
max_character_sum_correlation: 1.0
```

Identity is a worst-case fixture (modular DDT peak equals the domain size). Stronger candidates drive those
product-group peaks down. See [S-box metrics mathematics](docs/explanation/s-box-metrics.md).

## Run it

Requires Python 3.13 (at least). Install [uv](https://docs.astral.sh/uv/), then:

```bash
make install
make lint
make test
```

`make test` runs pytest for Rijndael / AES (`max_ddt_entry == 4`), DES with explicit binary symbol encoding,
product-group cubes / mixed factors, and related helpers (`PYTHONPATH=.` is set by the Makefile / pytest config).

### LLM PoC entry

With Ollama available (default single target `3,3,125`):

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 125
```

Generate the first `5x5x5` cube candidate and save the parsed table as TSV (reloadable with
`load_s_box_tsv`). `--save-tsv` writes as soon as a `list[list[str]]` parses, even if a later
size or scoreability check fails:

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 \
  --num-unique-symbols 125 --save-tsv logs/first-5x5x5.tsv
```

Every failed attempt (LLM call error, parse / exec error, wrong size, weak metrics) consumes one of `--attempts` and
feeds a bounded attempt history into the next prompt. The CLI prints an `llm_attempt_summary` line. For repeated runs,
add `--notes` so each attempt is appended to a JSON Lines file and later runs for the same target start from that
history:

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 \
  --num-unique-symbols 125 --save-tsv logs/5x5x5.tsv --notes logs/5x5x5-notes.jsonl
```

Offline dry-run against a saved model response (optional `--save-tsv` uses the same write path):

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --raw-response path/to/response.txt \
  --save-tsv logs/first-5x5x5.tsv
```

Re-score a saved TSV offline (factors from an `AxBxC` filename token, or `--factors`):

```bash
PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/first-5x5x5.tsv
PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/first-5x5x7.tsv --factors 5x5x7
```

Evaluation-only sweeps (identity tables by default; add `--generate` to call the LLM):

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --primary-targets
PYTHONPATH=. uv run python src/agent-s-box.py --bonus-mixed --mixed-factors 5x5x6
```

Notebook experiments: `make install-notebook`, then `notebooks/generate_s_box.ipynb`. DSPy helpers live in
`src/dspy_utils.py`.

LLM paths need a configured backend (Ollama and/or `OPEN_AI_API_KEY` in `.env`). Never commit `.env`.

## How it works

Evaluation lives in `src/evaluate_s_box.py`. Generation scripts and notebooks build prompts from
`data/system_prompt.txt` and known tables under `data/`, call an LLM, parse a `list[list[str]]` (Python that assigns
`s_box`), and feed candidates into evaluation. Primary / mixed research-target helpers live in `src/primary_targets.py`
and `src/mixed_targets.py`. See [Architecture](docs/architecture/README.md) and
[S-box metrics mathematics](docs/explanation/s-box-metrics.md).

## Documentation

* [Architecture](docs/architecture/README.md) -- components, data flow, research targets
* [S-box metrics mathematics](docs/explanation/s-box-metrics.md) -- XOR and product-group scores
* [AGENTS.md](AGENTS.md) -- commands and constraints for coding agents
* [Alternative approaches](docs/alternative-approaches.md) -- non-LLM / external tooling notes
* [ToDo](docs/ToDo.md) -- planned work beyond this PoC

## License

[GNU Affero General Public License v3.0](LICENSE)
