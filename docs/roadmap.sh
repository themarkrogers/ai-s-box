#!/usr/bin/env bash
# Roadmap beyond FEAT-01 PoC (LLM / DSPy + working gates + honest metric skips).
# This file is documentation, not an installer. Lines are planned work items.

set -euo pipefail

cat <<'EOF'
AI S-Box -- planned work beyond the LLM / DSPy PoC
=================================================

1. Non-2**k metric model
   - Design differential / linear (or other) scores for alphabets such as 5**3..11**3
   - Keep evaluate_s_box as the scoring owner; do not invent XOR results for domain 125 today

2. Scale the 3D attempt
   - Move from a single 3,3,125 PoC toward the full n in 5..11 and mixed products
     (5x5x6, 5x5x8, 5x6x6, ...) listed in docs/architecture/README.md

3. Optional external baselines (see docs/alternative-approaches.md)
   - Sage SBox adapter for power-of-two cross-checks
   - sboxanalyzer comparison harness
   - dynSboxGA / evolutionary search once a non-2**k fitness exists
   - Explore adapting Rijndael-style inversion+affine constructions to project alphabets

4. Optimizer follow-ons
   - TextGrad-style prompt optimization (tutorial pattern preserved as a future idea)
   - Richer DSPy teleprompters / Suggest constraints once structural metrics are stable

5. Tooling
   - Optional typed checking once a working mypy (or alternative) is chosen
   - CI hosting only if the supported make lint / make test surface stays green
EOF
