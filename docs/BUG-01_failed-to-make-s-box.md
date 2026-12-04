# BUG-01: Failed to make S-box (unbound `number_of_possible_symbols`)

## Observed Behavior

Single-target generation fails before any TSV is written:

```text
PYTHONPATH=. uv run python src/agent-s-box.py \
  --input-length 3 --output-length 3 --num-unique-symbols 125 \
  --save-tsv logs/first-5x5x5.tsv
error: Could not parse or execute LLM S-box output: name 'number_of_possible_symbols' is not defined
```

## Expected Behavior

The CLI should parse a `list[list[str]]` candidate, write the TSV when `--save-tsv` is set, and print evaluation metrics
(or retry / fail with a clearer contract violation if the model output is unusable).

## Evidence

- The CLI message is produced by `src/agent-s-box.py` catching a `ValueError` from `get_s_box_for` /
  `parse_s_box_from_llm_output`.
- The exact wrapper text is raised only from the `exec` fallback in `src/utils.py` (`Could not parse or execute LLM
  S-box output: {exc}`).
- That `exec` runs generated code in an empty locals namespace; prompt parameters are not injected.
- AST literal extraction only accepts a literal `s_box = [[...], ...]`. Procedural builders fall through to `exec`.
- `data/system_prompt.txt` and `create_user_prompt()` present `number_of_possible_symbols` as a named parameter and
  refer to it in backticks in the output contract (e.g., "exactly `number_of_possible_symbols` entries").
- Reproducing with synthetic model output that uses that name unbound yields the identical error string.

## Established Root Cause

The model emitted Python that referenced `number_of_possible_symbols` without defining it. Parsing could not take the
literal-AST path, so `parse_s_box_from_llm_output` executed the code in a namespace that does not bind prompt
parameters, producing `NameError`.

Prompt wording makes that failure mode likely: dimensions are labeled with those names, and the system prompt treats
`number_of_possible_symbols` like a code identifier, while the executor never provides it.

## Proposed Resolution

Prefer a maintainable fix that closes the prompt/executor gap rather than only papering over one NameError.

### `data/system_prompt.txt` and `src/utils.py` (`create_user_prompt`)

State explicitly that generated code must use concrete numeric literals (or locally assigned constants) for sizes, and
must not assume prompt labels such as `number_of_possible_symbols` are predefined Python names.

### `src/utils.py` (`parse_s_box_from_llm_output` / `get_s_box_for`)

Either:

1. inject the known prompt bindings (`number_of_possible_symbols`, and optionally the input/output length names) into
   the `exec` namespace when those values are known; or
2. keep the empty namespace and reject unbound prompt-label names with a clearer error after tightening the prompt.

Prefer (1) if procedural generation for large alphabets (e.g., 125) remains in scope, since literal tables are unlikely.

## Manual Verification

- Re-run the original single-target command for `3,3,125` with `--save-tsv` and confirm a TSV is written and metrics
  print.
- Offline: `--raw-response` with code that uses `number_of_possible_symbols` unbound should either succeed (if bindings
  are injected) or fail with an explicit contract message (if prompts forbid that pattern).
- Offline: literal `s_box = [["00", "01"], ...]` parsing must keep working.
