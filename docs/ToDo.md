# ToDo

Planned work beyond the LLM / DSPy PoC (XOR + product-group metrics, primary / mixed targets).

Related docs:

* [alternative-approaches.md](alternative-approaches.md) -- non-LLM generators and external tools
* [explanation/s-box-metrics.md](explanation/s-box-metrics.md) -- mathematics of evaluator scores
* [architecture/README.md](architecture/README.md) -- components and research targets

Historical notes folded here include Rijndael-style constructions for project alphabets and existing S-box generator /
analyzer packages.

## 1. Acceptance thresholds for product-group sizes

* Cryptographic cutoffs for `max_modular_ddt_entry` / `max_character_sum_correlation` (and XOR `max_ddt_entry`) are
  defined in `src/acceptance.py` and documented in [s-box-metrics.md](explanation/s-box-metrics.md). Keep generation,
  verify, and DSPy pass/fail on those helpers; do not reintroduce optimizer-only bounds as acceptance.
* Operator generation checklist (still useful after the policy exists):
  * [ ] Make a 5x5x5 cube:
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 125 --save-tsv logs/5x5x5.tsv --notes logs/5x5x5-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/5x5x5.tsv`
  * [ ] Make a 5x5x7 cuboid
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 175 --mixed-factors 5x5x7 --save-tsv logs/5x5x7.tsv --notes logs/5x5x7-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/5x5x7.tsv`
  * [ ] Make a 5x7x7 cuboid
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 245 --mixed-factors 5x7x7 --save-tsv logs/5x7x7.tsv --notes logs/5x7x7-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/5x7x7.tsv`
  * [ ] Make a 5x5x11 cuboid
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 275 --mixed-factors 5x5x11 --save-tsv logs/5x5x11.tsv --notes logs/5x5x11-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/5x5x11.tsv`
  * [ ] Make a 7x7x7 cube
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 343 --save-tsv logs/7x7x7.tsv --notes logs/7x7x7-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/7x7x7.tsv`
  * [ ] Make a 5x7x11 cuboid
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 385 --mixed-factors 5x7x11 --save-tsv logs/5x7x11.tsv --notes logs/5x7x11-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/5x7x11.tsv`
  * [ ] Make a 5x11x11 cuboid
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 605 --mixed-factors 5x11x11 --save-tsv logs/5x11x11.tsv --notes logs/5x11x11-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/5x11x11.tsv`
  * [ ] Make a 7x11x11 cuboid
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 847 --mixed-factors 7x11x11 --save-tsv logs/7x11x11.tsv --notes logs/7x11x11-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/7x11x11.tsv`
  * [ ] Make an 11x11x11 cube
    * `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3 --num-unique-symbols 1331 --save-tsv logs/11x11x11.tsv --notes logs/11x11x11-notes.jsonl`
    * `PYTHONPATH=. uv run python scripts/verify_s_box_tsv.py logs/11x11x11.tsv`
* Keep `evaluate_s_box` as the scoring owner; do not invent XOR results for non-`2**k` domains

## 2. Broader experiment coverage

* Richer multi-target generation / tracking beyond identity sweeps and single LLM calls
* Optional rectangular-cuboid consumer support if Cubigma (or others) adopt mixed tables

## 3. Optional external baselines

See [alternative-approaches.md](alternative-approaches.md).

* Sage `SBox` adapter for power-of-two cross-checks
* `sboxanalyzer` comparison harness
* `dynSboxGA` / evolutionary search using product-group fitness keys
* Explore adapting Rijndael-style inversion+affine constructions to project alphabets

## 4. Optimizer follow-ons

* TextGrad-style prompt optimization (tutorial pattern preserved as a future idea)
* Richer DSPy teleprompters / `Suggest` constraints once structural metrics are stable

## 5. Tooling

* Optional typed checking once a working mypy (or alternative) is chosen
* CI hosting only if the supported `make lint` / `make test` surface stays green
