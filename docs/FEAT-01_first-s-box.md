# FEAT-01: First 5x5x5 S-box generate-and-save

## Problem

The PoC can request and score a primary cube candidate for edge `n = 5` (domain `125`), but it
never writes the resulting table to disk. There is no durable "first" `5x5x5` S-box artifact that
can be reloaded, re-scored, or shared without re-running generation and copying stdout by hand.

## Desired Behavior

An operator can produce a three-dimensional equal-edge cube S-box for size `5x5x5` (prompt
parameters `3,3,125`, product group `(Z/5Z)**3`) and save the parsed `list[list[str]]` table to a
file. That file reloads via the existing TSV loader and scores with product-group metrics through
`evaluate_s_box` (modular DDT / character sums populated; XOR DDT / WHT remain `None`).

## Current Behavior

* `src/agent-s-box.py` single-target mode defaults to `--input-length 3 --output-length 3
  --num-unique-symbols 125`, calls `get_s_box_for` (or `--raw-response` parse), runs
  `evaluate_s_box`, and prints metrics JSON. The candidate table is not written anywhere.
* `src/primary_targets.py` maps edge `5` via `prompt_params_for_edge(5) -> (3, 3, 125)` and can
  build an identity hex table with `identity_cube_table(5)` (`5` rows of `25` columns). That path
  is evaluation-only and also does not persist tables.
* `src/utils.py` provides `load_s_box_tsv` and LLM prompt / parse helpers. There is no matching
  write helper. `data/` holds Rijndael / DES reference TSVs and `system_prompt.txt` only.
* Empty `logs/` exists but is unused by the generation CLI.

## Requirements

* Support generating (or offline-parsing) a cube S-box for equal-edge size `5x5x5` / domain `125`
  using the existing `3,3,125` research-target mapping.
* Persist the resulting `list[list[str]]` table to a caller-chosen path in a format that
  round-trips with `load_s_box_tsv` (tab-separated rows, same convention as `data/*.tsv`).
* After save, the reloaded table must be scorable with `evaluate_s_box` for
  `num_input_length=3`, `num_output_length=3`, `num_unique_symbols=125`, yielding populated
  product-group keys when the table is a valid domain-sized symbol table with in-range outputs.
* Keep cryptographic scoring in `evaluate_s_box`; do not invent XOR scores for domain `125`.

## Non-Goals

* Cryptographic acceptance thresholds or refusing to save "weak" candidates (still open in
  `docs/ToDo.md`).
* Persisting every primary edge `n` in `5..11`, or bonus mixed products.
* Promoting a generated table into `data/` as a prompt / few-shot reference.
* New non-LLM generators, DSPy teleprompter changes, or metrics sidecars beyond what is needed to
  save the table.

## Constraints

* Table ownership and encoding follow AGENTS / architecture: prefer hex (or decimal) tokens in
  `0 .. 124`; preferred layout for edge `n` is `n` rows of `n**2` columns (`5 x 25`), flattened
  row-major to `125` entries.
* Product-group embedding remains `integer_index_base_n_le` inside `evaluate_s_box`.
* Prompt / parse contract stays Python assigning `s_box: list[list[str]]` (`data/system_prompt.txt`,
  `parse_s_box_from_llm_output`).
* Runtime stays on the existing Ollama / `--raw-response` PoC path; do not hard-code large tables
  into scripts when a TSV artifact can hold them.
* Repository scope: only files under this project; do not commit `.env`.

## Assumptions

* "Three-dimensional S-box of size `5x5x5`" means the project's equal-edge cube target
  (`n = 5`, alphabet size `125`), not a new nested 3D Python array type.
* A caller-specified output path is enough for the first artifact; operators can place the file
  under `logs/`, a working directory, or elsewhere without adding a committed reference under
  `data/`.
* Offline verification may use `--raw-response` or an identity table; live LLM quality is not a
  gate for the save path itself.

## Proposed Implementation

### `src/utils.py` (TSV write)

Add a small `save_s_box_tsv(path, table)` (name may match local style) that is the inverse of
`load_s_box_tsv`: write each row as tab-separated cells plus a trailing newline. Keep it next to
the loader so notebooks and the CLI share one persistence primitive. Do not change prompt or parse
behavior.

### `src/agent-s-box.py` (generate then save)

Extend single-target mode with an output-path flag (e.g., `--output` / `--save-tsv`). After a
successful parse into `list[list[str]]`, write the candidate via the new helper, then continue to
evaluate and print metrics as today. Default parameters already match the `5x5x5` target; document
the explicit `3,3,125` invocation. Fail clearly if parse fails before any write. Do not require
`--primary-targets` for this first artifact.

Optional convenience (only if it stays thin): allow saving when the table comes from
`--raw-response` so dry-runs exercise the same path without Ollama.

### Tests

* Round-trip: write a small or `identity_cube_table(5)` table, `load_s_box_tsv`, assert equality.
* CLI / helper path: offline parse (raw response or identity) with the new output flag creates a
  readable TSV whose flatten length is `125`.

### Docs touchpoint

Note the generate-and-save command for `3,3,125` in `README.md` next to the existing single-target
example so operators can find the first-cube workflow without reading the ticket.

## Manual Verification

1. Offline: run single-target mode with `--raw-response` (or an equivalent offline table source) and
   the new output path; confirm the TSV exists, has `125` flattened cells, and reloads with
   `load_s_box_tsv`.
2. Score the reloaded table with `evaluate_s_box(..., 3, 3, 125)` and confirm
   `product_group_factors == (5, 5, 5)` (or inferred `cube_edge == 5`),
   `max_modular_ddt_entry` / `max_character_sum_correlation` are not `None`, and XOR keys
   `max_ddt_entry` / `max_linear_correlation` are `None`.
3. Live (optional, needs Ollama):
   `PYTHONPATH=. uv run python src/agent-s-box.py --input-length 3 --output-length 3
   --num-unique-symbols 125 --output <path>`; confirm parse success writes the file and still prints
   metrics.
4. Error path: invalid LLM / raw output still exits non-zero and does not leave a partial "success"
   artifact presented as a valid S-box (no silent success on parse failure).
