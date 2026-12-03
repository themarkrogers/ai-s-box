#!/usr/bin/env bash
# Roadmap beyond the LLM / DSPy PoC (XOR + product-group metrics, primary / mixed targets).
# This file is documentation, not an installer. Lines are planned work items.

set -euo pipefail

cat <<'EOF'
AI S-Box -- planned work beyond the LLM / DSPy PoC
=================================================

1. Acceptance thresholds for product-group sizes
   - Choose cryptographic (not just optimizer) cutoffs for max_modular_ddt_entry /
     max_character_sum_correlation across n in 5..11 and mixed products
   - Keep evaluate_s_box as the scoring owner; do not invent XOR results for non-2**k domains

2. Broader experiment coverage
   - Richer multi-target generation / tracking beyond identity sweeps and single LLM calls
   - Optional rectangular-cuboid consumer support if Cubigma (or others) adopt mixed tables

3. Optional external baselines (see docs/alternative-approaches.md)
   - Sage SBox adapter for power-of-two cross-checks
   - sboxanalyzer comparison harness
   - dynSboxGA / evolutionary search using product-group fitness keys
   - Explore adapting Rijndael-style inversion+affine constructions to project alphabets

4. Optimizer follow-ons
   - TextGrad-style prompt optimization (tutorial pattern preserved as a future idea)
   - Richer DSPy teleprompters / Suggest constraints once structural metrics are stable

5. Tooling
   - Optional typed checking once a working mypy (or alternative) is chosen
   - CI hosting only if the supported make lint / make test surface stays green
EOF
