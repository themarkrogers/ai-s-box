# FEAT-01: Recommendations for Secure 3D S-Boxes via LLMs

## Problem

The repository can score Cubigma-facing three-dimensional S-boxes and can ask an LLM for candidates,
but the current generation strategies are unlikely to produce even a few tables that pass product-group
acceptance on primary cubes (`n**3` for `n` in `5..11`) or mixed products. Blind single-shot table
emission, AES-oriented few-shots, and retries without metric feedback do not match the combinatorial
difficulty of strong maps on alphabets of size `125` ... `1331`.

## Desired Behavior

Operators can reliably obtain a small set of accepted three-dimensional S-boxes (starting with at least
one accepted `5x5x5` cube, then a short ladder of larger equal-edge or mixed targets) by using LLMs as
part of a generation loop that is guided by `evaluate_s_box` and `acceptance` cutoffs. Accepted
candidates are persisted as TSV, re-verifiable offline, and ranked by product-group peaks
(`max_modular_ddt_entry`, `max_character_sum_correlation`).

## Current Behavior

Stable core (keep):

* `src/evaluate_s_box.py` scores XOR DDT / WHT on `2**k` domains and product-group modular DDT plus
  character-sum correlation on `(Z/aZ) x (Z/bZ) x (Z/cZ)`.
* `src/acceptance.py` owns research strength limits (product-group:
  `max_modular_ddt_entry <= max(4, max(a,b,c))` and
  `max_character_sum_correlation <= 3/sqrt(N)`; XOR: `max_ddt_entry <= 4`).
* `src/primary_targets.py` / `src/mixed_targets.py` map research sizes and evaluation-only reports.
* `scripts/verify_s_box_tsv.py` re-scores saved tables.

Generation strategies present today:

| Strategy | Where | What it does now | Fit for strong 3D boxes |
|----------|-------|------------------|-------------------------|
| Direct LLM emit | `get_s_box_for` / `agent-s-box.py` | Prompt -> Python `s_box` -> parse/exec -> score; up to 3 blind retries on parse / size / scoreability / strength failure | Weak: model must invent a strong table (or closed form) in one shot; retries do not feed metrics back |
| Prompt guidance | `data/system_prompt.txt`, `create_user_prompt` | States product-group targets and numeric acceptance caps; forbids expensive in-generator search loops | Necessary but insufficient alone |
| DSPy BootstrapFewShot | `src/dspy_utils.py`, notebook | Optimizes a CoT module with metric adapter over `evaluate_s_box` | Misaligned demos: trainset is only Rijndael `8,8,256`, not cube / mixed product tables |
| Identity sweeps | `--primary-targets` / `--bonus-mixed` without `--generate` | Scores worst-case fixtures for plumbing | Baseline only; always rejects on strength |
| Documented non-LLM | `docs/alternative-approaches.md`, `docs/ToDo.md` | Algebraic / GA / Sage / TextGrad noted, not wired | Strong search tools unused by the PoC path |

Observed structural mismatch: few-shots and classical intuition are bit-oriented AES, while Cubigma
ranking requires product-group peaks. Dual-path `512 = 8**3 = 2**9` still prefers product-group keys.
Acceptance is a research gate, not a Cubigma security proof (`docs/explanation/s-box-metrics.md`).

## Requirements

* Keep cryptographic scoring in `evaluate_s_box` and strength cutoffs in `acceptance`; do not invent
  parallel metric formulas or optimizer-only pass/fail bounds.
* Continue to treat LLMs as part of the generation story (not abandon them for a pure non-LLM pipeline).
* Produce a practical path to a few accepted three-dimensional candidates, prioritized toward equal-edge
  cubes used by Cubigma (`LENGTH_OF_CUBE`), with mixed products as bonus.
* Persist accepted (and useful near-miss) tables as TSV compatible with existing load / verify tooling.
* Prefer product-group metrics for ranking and acceptance on cube / mixed alphabets.

## Non-Goals

* Proving Cubigma cipher security from S-box metrics alone.
* Reworking XOR DDT / WHT formulas or replacing the evaluator ownership model.
* Pulling Sage, TextGrad, or a full GA framework into required runtime dependencies in the first cut.
* Building rectangular-cuboid consumer support in Cubigma (mixed tables remain research outputs unless a
  later consumer ticket adopts them).

## Constraints

* Architecture ownership in `docs/architecture/README.md` and `AGENTS.md`: generation may change;
  scoring and acceptance policy stay centralized.
* System prompt currently steers models away from nested metric search inside emitted builder code
  (`data/system_prompt.txt`); any search loop belongs in repository Python around the LLM, not inside
  untrusted `exec` of model output.
* Product-group character-sum scoring is DFT-based and grows with `a*b*c`; large edges (`11**3 == 1331`)
  make naive high-iteration search expensive.
* `requires-python >= 3.13`; imports use `PYTHONPATH=.` / `uv run`.

## Assumptions

* "Cryptographically secure" for this ticket means meeting the shared `acceptance` product-group limits
  on scoreable candidates, plus ordinary structural validity (requested flattened size, in-range symbols,
  product-group keys populated).
* "A few" means a short accepted set (order of magnitude: several tables), not exhaustive coverage of
  every primary / mixed target on day one.
* Equal-edge `5x5x5` is the right first success target (smallest primary cube; cheapest to score and
  search). Larger cubes follow once a recipe works.
* Hybrid designs that use an LLM to propose constructions or repairs, then optimize with deterministic
  code, still satisfy "using LLMs."

## Open Questions

* Must accepted Cubigma-facing S-boxes be bijective (permutations)? The evaluator and acceptance helpers
  do not currently require injectivity; many cipher S-boxes do. If yes, bijectivity becomes a hard gate
  and generators should search in the symmetric group (or algebraic families that are invertible).
* Which target set is the minimum success bar beyond one `5x5x5`: only equal-edge primaries, a specific
  subset of `n` in `5..11`, or also one mixed product?
* How strong must the LLM role remain for the research narrative: construction proposer only, iterative
  repair agent, or DSPy/teleprompter-optimized prompts? This changes implementation shape but not the
  evaluator contract.

## Proposed Implementation

### Analysis summary (strategy verdict)

Pure "ask the LLM for a finished strong table" is the wrong primary bet for uncommon 3D alphabets.
LLMs are comparatively good at proposing short construction programs, affine / coordinate formulas,
seed permutations, and repair edits; they are poor at sampling cryptographically rare tables in spaces
of size `N!` (or even unstructured `[0, N)` fillings) without an outer search that can see
`evaluate_s_box` scores.

Recommended priority for accomplishing the goal:

1. **Hybrid generate-and-search (primary)**: LLM proposes a construction or seed; repository code
   optimizes under product-group fitness; acceptance decides done.
2. **Metric-informed LLM repair (supporting)**: retries include observed peaks vs limits and ask for a
   diff / regeneration, instead of blind re-rolls in `get_s_box_for`.
3. **Domain-matched demos / DSPy (supporting)**: replace or supplement Rijndael-only few-shots with
   product-group examples once any non-identity improving tables exist.
4. **Algebraic / GA baselines (optional comparison)**: as in `docs/alternative-approaches.md`, for
   calibration -- not required before the first accepted LLM-assisted cube.
5. **TextGrad-style prompt-only optimization (defer)**: useful later; weaker than search-with-metrics for
   discrete S-box quality.

### Generation philosophy (`src/utils.py`, `src/agent-s-box.py`, prompts)

Shift the LLM contract from "emit a finished strong `s_box`" toward one or both of:

* **Construction mode**: emit short Python that builds a parametric family (for example coordinate-wise
  affine maps on `(Z/nZ)**3`, Latin-style recipes, or seeded shuffles) and assigns `s_box`.
* **Seed / repair mode**: emit a permutation (or near-permutation) seed, then let local search improve it.

Keep parse / `exec` hardening (`_LLM_EXEC_TIMEOUT_S`, size checks, forgiving NumPy helpers). Do not move
metric evaluation into model-generated nested loops; call `evaluate_s_box` from trusted code.

Update `data/system_prompt.txt` and `create_user_prompt` so product-group requests emphasize bijective
or closed-form constructions when the bijectivity open question is resolved, and so repair turns can
include last metrics and limits from `product_group_acceptance_limits`.

### Metric-feedback retry loop (`get_s_box_for`)

Replace blind retries with a feedback loop:

* On parse / size failure: retry with a short structural correction hint (current behavior is enough).
* On scoreability or strength rejection: append observed `max_modular_ddt_entry` /
  `max_character_sum_correlation`, the active limits, and ask for a revised builder or table.
* Persist best-so-far by fitness even when acceptance fails (for later search seeds and few-shots).
* Expose attempt count and optional `--save-tsv` of best-so-far from the CLI.

Reuse `strength_rejection` / `scoreability_rejection`; do not duplicate cutoff arithmetic.

### Local search companion (new small module beside generation)

Add a focused optimizer that consumes `list[list[str]]` (or flat `0 .. N-1` values), calls
`evaluate_s_box`, and ranks with the same product-group keys DSPy already uses in
`_product_group_fitness` / `s_box_dspy_metric`.

First maintainable shape:

* Start from LLM seed or random / structured permutation.
* Mutate with domain-appropriate moves (swap two outputs; compose with coordinate permutation; tweak
  affine coefficients when the seed is parametric).
* Accept improving moves (hill-climb) or a thin evolutionary loop; stop on `acceptance` success or
  budget exhaustion.
* Keep fitness continuous for ranking; boolean done = `strength_rejection(...) is None` (and bijectivity
  if required).

Wire through `agent-s-box.py` / notebook as an explicit mode (for example generate seed then optimize),
not as a silent change to evaluation-only sweeps. Prefer implementing this in-repo over adopting
`dynSboxGA` until a comparison ticket needs an external baseline
(`docs/alternative-approaches.md`).

### Experiment ladder and artifacts

Run and track in increasing cost order:

1. `5x5x5` (`N=125`) until at least one accepted table exists and verifies via
   `scripts/verify_s_box_tsv.py`.
2. Nearby equal-edge sizes (`7x7x7`, then higher) using the same construction + search recipe.
3. Optional mixed products (`5x5x6`, `5x5x7`, ...) with explicit `product_group_factors`.

Record per run: factors / edge, model id, seed source (LLM vs identity vs random), search budget,
final metrics, `acceptance_summary`, and TSV path under `logs/` (or a dedicated candidates directory).
`--primary-targets --generate` should become multi-candidate / best-of reporting rather than one shot
per edge with no archive of near-misses (`docs/ToDo.md` "broader experiment coverage").

### DSPy / few-shot alignment (`src/dspy_utils.py`)

Once any improving product-group tables exist:

* Extend `load_few_shot_trainset` (or a parallel loader) with cube / mixed examples whose answers are
  construction code or accepted tables, labeled with `product_group_factors` when mixed.
* Keep `s_box_dspy_metric` on shared acceptance for boolean trace mode; float fitness remains ranking
  only.
* Treat BootstrapFewShot as a prompt/demo optimizer around the hybrid loop, not as a substitute for
  local search.

Until those demos exist, do not expect DSPy compiled from Rijndael alone to unlock `3,3,125`.

### Optional baselines (follow-on, not blockers)

* Thin algebraic experiments (Rijndael-like inversion+affine adapted to product alphabets) for
  comparison tables -- documented in `docs/alternative-approaches.md` / `docs/ToDo.md`.
* Optional Sage / `sboxanalyzer` checks only for overlapping power-of-two cases; they do not replace
  product-group scoring for primary cubes.

## Manual Verification

* Identity `5x5x5` still rejects under acceptance (plumbing unchanged).
* Hybrid or feedback-assisted run on `3,3,125` either accepts or reports best-so-far metrics that beat
  identity peaks (`max_modular_ddt_entry < 125` and character-sum `< 1.0`) with an archived TSV.
* An accepted candidate reloads with `load_s_box_tsv` / `verify_s_box_tsv.py` and still reports
  `accepted=true` under product-group limits.
* XOR-only Rijndael evaluation path remains unchanged (`max_ddt_entry == 4` tests green).
* Mixed-factor scoring still requires explicit factors; unequal products do not invent `(a,b,c)` from
  size alone.
* Larger-cube runs respect exec timeouts and do not hang the CLI on runaway model builders.
)
