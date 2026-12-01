# AI S-Box

Experimental tooling that asks an LLM to propose cryptographic S-boxes, then scores candidates with
classical differential and linear metrics.

You are in the right place if you want to:

* score a candidate S-box table with difference-distribution and Walsh-Hadamard metrics
* experiment with LLM / DSPy / TextGrad prompts that emit `list[list[str]]` S-box tables
* explore non-power-of-two alphabet sizes (for example 5^3 ... 11^3) that classical bit-oriented
  generators rarely target

## Example

Pass a known S-box as a 2D table of hex strings into `evaluate_s_box`. For the Rijndael / AES S-box
(`8`-bit in, `8`-bit out), evaluation reports domain consistency, differential uniformity via the
maximum nonzero DDT entry, and a linear-correlation summary:

```text
domain_size: 256
expected_domain_size: 256
domain_consistency: True
range_consistency: True
max_ddt_entry: 4
max_linear_correlation: 1.0
is_bent: False
```

`max_ddt_entry: 4` matches the well-known differential uniformity of the AES S-box. The returned
`max_linear_correlation` currently includes the trivial Walsh coefficient, so treat that field as a
raw WHT peak rather than a published nonlinearity score.

## Run it

Requires Python 3.13 (at least). Install [uv](https://docs.astral.sh/uv/), then:

```bash
make install
make test
```

`make test` runs the AES sample in `tests/test_evaluate_s_box.py` with `PYTHONPATH=.` and prints
the same style of metrics.

LLM generation paths (`src/agent-s-box.py`, `notebooks/generate_s_box.ipynb`) need a configured
model backend (Ollama and/or `OPEN_AI_API_KEY` in `.env`) and are still exploratory.

## How it works

Evaluation lives in `src/evaluate_s_box.py`. Generation scripts and notebooks build prompts from
`data/system_prompt.txt` and known tables under `data/`, call an LLM, and are intended to feed
candidate tables back into evaluation. See [Architecture](docs/architecture/README.md).

## Documentation

* [Architecture](docs/architecture/README.md) -- components, data flow, research targets
* [AGENTS.md](AGENTS.md) -- commands and constraints for coding agents
* [ToDo](docs/ToDo.md) -- open research notes

## License

[GNU Affero General Public License v3.0](LICENSE)
