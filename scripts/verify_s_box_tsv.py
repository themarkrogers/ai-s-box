"""Offline verify of logged (or other) S-box TSV files via evaluate_s_box."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from src.acceptance import acceptance_summary, strength_rejection
from src.evaluate_s_box import ProductGroupFactors, evaluate_s_box
from src.mixed_targets import format_factors, parse_factors_arg, prompt_params_for_factors
from src.utils import load_s_box_tsv, require_requested_table_size, scoreability_rejection

# Matches an AxBxC token inside log-style stems such as ``first-5x5x5``.
_FACTORS_IN_NAME = re.compile(r"(?<!\d)(\d+[xX]\d+[xX]\d+)(?!\d)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Load one or more S-box TSV files, score them with evaluate_s_box for "
            "resolved product factors, and exit non-zero if any file fails."
        )
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="TSV path(s) to verify (typically under logs/)",
    )
    parser.add_argument(
        "--factors",
        "--mixed-factors",
        dest="factors",
        default=None,
        help="Explicit product factors as AxBxC or A,B,C (overrides filename parse)",
    )
    parser.add_argument(
        "--scoreability-only",
        action="store_true",
        help=(
            "Skip cryptographic strength acceptance; PASS when the table is scoreable "
            "for the resolved product factors (useful for weak baseline / debug checks)"
        ),
    )
    return parser


def factors_from_path(path: Path) -> ProductGroupFactors | None:
    """Recover ``(a, b, c)`` from an ``AxBxC`` token in the file stem, if present."""
    match = _FACTORS_IN_NAME.search(path.stem)
    if match is None:
        return None
    return parse_factors_arg(match.group(1))


def resolve_factors(
    path: Path,
    *,
    factors_arg: str | None,
) -> ProductGroupFactors:
    if factors_arg is not None:
        return parse_factors_arg(factors_arg)
    from_name = factors_from_path(path)
    if from_name is not None:
        return from_name
    raise ValueError(
        f"cannot determine product factors for {path}: pass --factors AxBxC "
        "(or name the file with an AxBxC token such as first-5x5x5.tsv)"
    )


def verify_tsv(path: Path, *, factors_arg: str | None, scoreability_only: bool) -> int:
    """Verify one TSV; return 0 on success, 1 on failure."""
    try:
        factors = resolve_factors(path, factors_arg=factors_arg)
        table = load_s_box_tsv(path)
        input_length, output_length, num_unique_symbols = prompt_params_for_factors(factors)
        require_requested_table_size(table, num_unique_symbols)
        metrics = evaluate_s_box(
            s_box=table,
            num_input_length=input_length,
            num_output_length=output_length,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=factors,
        )
        rejection = scoreability_rejection(
            metrics,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=factors,
        )
        if rejection is not None:
            raise ValueError(rejection)
        if not scoreability_only:
            strength = strength_rejection(
                metrics,
                num_unique_symbols=num_unique_symbols,
                product_group_factors=factors,
            )
            if strength is not None:
                raise ValueError(strength)
    except Exception as exc:  # noqa: BLE001 -- operator-facing verify errors
        print(f"FAIL {path}: {exc}", file=sys.stderr)
        return 1

    summary = acceptance_summary(
        metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=factors,
    )
    print(f"PASS {path}")
    print(f"factors: {format_factors(factors)}")
    print(f"domain_size: {num_unique_symbols}")
    print("candidate_rows:", len(table))
    print("candidate_cols:", len(table[0]) if table else 0)
    print(f"accepted: {summary['accepted']}")
    print(f"acceptance_limits: {json.dumps(summary['limits'])}")
    print("metrics:")
    print(json.dumps(metrics, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    exit_code = 0
    for path in args.paths:
        if (
            verify_tsv(
                path,
                factors_arg=args.factors,
                scoreability_only=args.scoreability_only,
            )
            != 0
        ):
            exit_code = 1
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
