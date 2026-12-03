# AI S-Box

Experimental tooling that asks an LLM to propose cryptographic S-boxes, then scores candidates with
classical differential and linear metrics.

You are in the right place if you want to:

* score a candidate S-box table with difference-distribution and Walsh-Hadamard metrics
* run a proof-of-concept LLM / DSPy path aimed at uncommon alphabet sizes (for example `3,3,125`)
* understand that XOR DDT / WHT apply only to power-of-two domains today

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

For research-target sizes that are not `2**k` (for example domain `125`), `max_ddt_entry` and
`max_linear_correlation` are `None` -- the evaluator skips XOR metrics rather than inventing scores.

## Run it

Requires Python 3.13 (at least). Install [uv](https://docs.astral.sh/uv/), then:

```bash
make install
make lint
make test
```

`make test` runs pytest assertions for Rijndael / AES (`max_ddt_entry == 4`) and DES with explicit
binary symbol encoding (`PYTHONPATH=.` is set by the Makefile / pytest config).

### LLM PoC entry

With Ollama available:

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 125
```

Offline dry-run against a saved model response:

```bash
PYTHONPATH=. uv run python src/agent-s-box.py --raw-response path/to/response.txt
```

Notebook experiments: `make install-notebook`, then `notebooks/generate_s_box.ipynb` (driver over
library code). DSPy helpers live in `src/dspy_utils.py`.

LLM paths need a configured backend (Ollama and/or `OPEN_AI_API_KEY` in `.env`). Never commit `.env`.

## How it works

Evaluation lives in `src/evaluate_s_box.py`. Generation scripts and notebooks build prompts from
`data/system_prompt.txt` and known tables under `data/`, call an LLM, parse a `list[list[str]]`
(Python that assigns `s_box`), and feed candidates into evaluation. See
[Architecture](docs/architecture/README.md).

## Documentation

* [Architecture](docs/architecture/README.md) -- components, data flow, research targets
* [AGENTS.md](AGENTS.md) -- commands and constraints for coding agents
* [Alternative approaches](docs/alternative-approaches.md) -- non-LLM / external tooling notes
* [Roadmap](docs/roadmap.sh) -- planned work beyond this PoC
* [ToDo](docs/ToDo.md) -- pointers to the above

## License

[GNU Affero General Public License v3.0](LICENSE)
