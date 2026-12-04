# BUG-02: Single-target CLI cannot score mixed cuboids such as 5x5x7

## Observed Behavior

Running the documented ToDo recipe for a 5x5x7 cuboid:

```bash
PYTHONPATH=. uv run python src/agent-s-box.py \
  --input-length 3 --output-length 3 --num-unique-symbols 175 \
  --save-tsv logs/first-5x5x7.tsv
```

produced:

* `saved_tsv: logs/first-5x5x7.tsv`
* `error: S-box flattened size 9 does not match num_unique_symbols=175`
* non-zero exit

The saved TSV is a 3x3 table (nine hex tokens). The same class of recipe in
`docs/ToDo.md` is used for other unequal products (`245`, `275`, `385`, ...).

## Expected Behavior

For a "Make a 5x5x7 cuboid" acceptance step, the run should yield a rectangular
`list[list[str]]` with flattened size `175 = 5*5*7`, score it under product-group
metrics with explicit factors `(5, 5, 7)`, and exit successfully when the candidate
is scoreable (or reject with a product-group scoreability message when it is not).

Equal-edge cubes such as `125 = 5**3` can succeed on the single-target path because
factors are inferred. Unequal mixed products cannot.

## Evidence

- Reported command matches `docs/ToDo.md` ("Make a 5x5x7 cuboid") and failed with the
  flattened-size error above after `--save-tsv` wrote `logs/first-5x5x7.tsv`.
- Saved table content is three rows of three cells (flattened size `9`), so
  `require_requested_table_size` rejected after the intentional undersize-tolerant parse /
  save path in `_run_single_target` (`enforce_size=False`, then size check).
- `175` is not a perfect cube. Architecture and evaluator docs require explicit
  `product_group_factors` for unequal products; size alone does not imply `(5, 5, 7)`.
- Single-target mode (`_run_single_target`) never accepts or forwards
  `product_group_factors`. It calls `get_s_box_for(...)` and `evaluate_s_box(...)`
  without factors, and `_scoreability_rejection(...)` with default
  `product_group_factors=None`.
- Without factors, `create_user_prompt(3, 3, 175)` emits XOR / power-of-two metric
  guidance and omits a factors line. With `product_group_factors=(5, 5, 7)` the prompt
  correctly asks for modular / character-sum strength on `5x5x7`.
- `expects_product_group_metrics(175)` is `False`; with `(5, 5, 7)` it is `True`.
- Discriminating offline check: identity mixed table for `(5, 5, 7)` (flat size `175`)
  fed through the same single-target CLI via `--raw-response` still exits `1` with:
  `candidate is not scoreable for this power-of-two alphabet
  (domain_consistency false or max_ddt_entry missing)`.
- The same identity table scored with `product_group_factors=(5, 5, 7)` populates
  `max_modular_ddt_entry` / `max_character_sum_correlation`.
- `--bonus-mixed --mixed-factors 5x5x7` can pass factors, but `--save-tsv` is rejected
  outside single-target mode, so the ToDo "save TSV" workflow is not available there
  today.

## Established Root Cause

The ToDo single-target recipe for mixed cuboids only sets
`--num-unique-symbols` to `a*b*c`. Single-target CLI has no way to supply
`product_group_factors=(a, b, c)`.

For unequal alphabets such as `175`:

1. The LLM prompt does not name the product factors and uses XOR-oriented guidance.
2. Even a correctly sized table cannot activate product-group scoring.
3. Scoreability then treats the request as a failed power-of-two / XOR candidate.

The size-`9` failure on this particular live run is a separate undersized LLM
candidate that the size gate correctly rejected. It is not the defect that blocks a
correct-size `175`-entry table from completing the 5x5x7 acceptance goal.

## Proposed Resolution

Wire explicit mixed factors into the single-target generate / save / score path (the
path `docs/ToDo.md` already uses), reusing `parse_factors_arg` /
`prompt_params_for_factors` from `mixed_targets` rather than inventing a second
factor parser.

### `src/agent-s-box.py`

- Allow mixed factors on single-target runs (for example, accept `--mixed-factors`
  without requiring `--bonus-mixed`, or add an equivalent single-target flag).
- When factors are present: derive / validate `num_unique_symbols == a*b*c`, pass
  factors into `get_s_box_for`, `evaluate_s_box`, and `_scoreability_rejection`.
- Keep `--save-tsv` behavior (persist parseable tables, then enforce size and
  product-group scoreability).

### `src/utils.py`

- No formula changes. Callers must pass `product_group_factors` into
  `create_user_prompt` / `get_s_box_for` so mixed prompts get factor lines and
  modular guidance (already supported when the argument is supplied).

### `docs/ToDo.md`

- Update unequal-cuboid recipes to include explicit factors (e.g.,
  `--mixed-factors 5x5x7` with `--num-unique-symbols 175`), not size alone.

### Tests

- Cover single-target + factors: correct-size mixed table succeeds and populates
  product-group keys; size mismatch still saves then rejects; missing factors for a
  non-cube size still fails scoreability as today.

## Manual Verification

- Re-run the 5x5x7 recipe with explicit factors and confirm a scoreable candidate
  prints metrics with `product_group_factors == [5, 5, 7]` (or tuple equivalent) and
  non-`None` modular / character-sum keys, or a clear product-group scoreability error
  if the LLM table is wrong.
- Confirm `--save-tsv` still writes the parsed table when size matches, and still
  writes then rejects on undersize (existing contract).
- Confirm equal-edge single-target `125` / `5x5x5` behavior remains unchanged when
  factors are omitted (inference path).
- Confirm `--bonus-mixed` continues to work for its report-oriented flow.
