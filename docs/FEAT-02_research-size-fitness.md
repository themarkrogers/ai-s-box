# FEAT-02: Research-Size Generation Fitness and Prompts

## Problem

Even after non-`2**k` strength metrics exist in the evaluator, generation paths still cannot
optimize or select research-size candidates on cryptographic fitness. DSPy scoring falls back to
structural size match alone, and prompts emphasize power-of-two DDT / WHT guidance that does not
apply to primary research alphabets.

## Desired Behavior

LLM / DSPy (and CLI / notebook consumers of `evaluate_s_box`) use the new non-`2**k` strength
metrics when scoring research-size candidates. Structural size checks remain necessary but are no
longer the only fitness signal. Prompt text matches the metrics that actually apply for product
alphabets. Power-of-two fitness behavior stays intact.

## Current Behavior

* `s_box_dspy_metric` in `src/dspy_utils.py` scores `1/(1+max_ddt_entry)` (plus consistency
  bonuses) when XOR DDT is present; when `max_ddt_entry is None`, fitness is
  `flat_size == num_unique_symbols` only.
* `data/system_prompt.txt` and `src/utils.py` prompt helpers describe classical DDT / WHT
  preference for power-of-two / bit-oriented cases; examples are Rijndael `8,8,256`.
* `src/agent-s-box.py` prints the full `evaluate_s_box` result dict and notes XOR skip on
  stderr when DDT is absent (default parameters `3,3,125`).
* `tests/test_dspy_metric.py` covers Rijndael XOR scoring, structural pass for non-`2**k`, and
  parse failure.

## Requirements

* Update `s_box_dspy_metric` so non-`2**k` fitness uses the FEAT-01 strength metrics instead of
  structural size alone (structure may still gate or contribute, but must not be the only signal
  once strength keys exist).
* Align `data/system_prompt.txt` / prompt helpers in `src/utils.py` with guidance that matches
  the metrics that apply for research-target product alphabets, without inventing XOR advice for
  those sizes.
* Keep `src/agent-s-box.py` and notebook drivers consuming `evaluate_s_box` results so CLI /
  experiment output reflects real research-size scores (update skip messaging if obsolete once
  non-XOR metrics appear).
* Preserve the candidate contract: Python assigning `s_box: list[list[str]]`, with prompt /
  example loading remaining in `data/` and `src/utils.py` (or deliberate DSPy replacements).
* Preserve working power-of-two DSPy fitness and related tests unless intentionally extended.

## Non-Goals

* Implementing the non-`2**k` metric model itself (FEAT-01).
* Systematic multi-`n` experiment sweeps or mixed-alphabet parameter mapping (FEAT-03 / FEAT-04).
* Pulling Sage, GA, TextGrad, or richer teleprompters into required runtime dependencies.

## Constraints

* Callers consume `evaluate_s_box` results; do not reimplement scoring inside the DSPy metric.
* Architecture ownership: prompts / examples in `data/` + `utils`; scoring stays in
  `evaluate_s_box`.
* Secrets stay in `.env` (`OPEN_AI_API_KEY`); never commit `.env`.

## Assumptions

* FEAT-01 result keys and acceptance thresholds are available for fitness to consume.
* LLM / DSPy remains a valid generation path after metrics land.

## Dependencies

- **FEAT-01: Non-Power-of-Two S-Box Strength Metrics**: Hard dependency. Fitness and prompts must
  consume agreed non-`2**k` strength keys rather than inventing parallel scores.

## Proposed Implementation

### `src/dspy_utils.py`

Extend `s_box_dspy_metric` so the `max_ddt_entry is None` branch uses FEAT-01 strength metrics
for float fitness and bootstrap pass/fail, still failing closed on parse errors. Keep the XOR
branch behavior for power-of-two examples. Update `tests/test_dspy_metric.py` accordingly.

### `data/system_prompt.txt` and `src/utils.py`

Adjust system / user prompt guidance so research-size requests prefer the metrics that FEAT-01
defines, without claiming XOR DDT / WHT apply. Keep Rijndael few-shot examples valid for
power-of-two demos.

### `src/agent-s-box.py` and `notebooks/generate_s_box.ipynb`

Ensure printed or logged metrics surface the new keys for default research-size runs. Soften or
replace the "XOR skipped only" note so operators see that strength metrics are present when they
are.

## Manual Verification

* A DSPy / metric evaluation on a research-size candidate yields a fitness signal derived from
  FEAT-01 strength keys, not solely `flat_size == num_unique_symbols`.
* A power-of-two example (e.g., Rijndael `8,8,256`) still receives XOR-based fitness consistent
  with existing tests.
* An `agent-s-box` (or notebook) run for parameters such as `3,3,125` prints the new strength
  metrics from `evaluate_s_box` in a form that can be compared across candidates.
* Prompt text no longer instructs the model to optimize XOR DDT / WHT for non-`2**k` alphabets.
