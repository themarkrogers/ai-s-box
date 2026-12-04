"""LLM PoC entry: request a 3 x 3-style S-box, parse it, and score it.

Single-target mode (default) generates or parses one candidate. ``--primary-targets``
runs an evaluation sweep across ``n**3`` for each ``n`` in ``5..11``.
``--bonus-mixed`` scores a bonus mixed product (default ``5x5x6``) with explicit factors.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.evaluate_s_box import evaluate_s_box
from src.mixed_targets import (
    DEFAULT_BONUS_FACTORS,
    evaluate_mixed_targets,
    format_factors,
    parse_factors_arg,
    prompt_params_for_factors,
)
from src.primary_targets import (
    PRIMARY_CUBE_EDGES,
    evaluate_primary_targets,
    prompt_params_for_edge,
)
from src.utils import (
    expects_product_group_metrics,
    get_s_box_for,
    parse_s_box_from_llm_output,
    require_requested_table_size,
    save_s_box_tsv,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a candidate S-box via Ollama and evaluate it with evaluate_s_box, "
            "sweep primary n**3 research targets, or score a bonus mixed product alphabet."
        )
    )
    parser.add_argument("--input-length", type=int, default=3, help="Prompt input-length parameter")
    parser.add_argument("--output-length", type=int, default=3, help="Prompt output-length parameter")
    parser.add_argument(
        "--num-unique-symbols",
        type=int,
        default=125,
        help="Requested alphabet size for single-target mode (default 5**3 == 125)",
    )
    parser.add_argument("--model", default="mistral", help="Ollama model id")
    parser.add_argument(
        "--raw-response",
        default=None,
        help="Skip the LLM call and parse this file as model output (offline / dry-run)",
    )
    parser.add_argument(
        "--save-tsv",
        default=None,
        metavar="PATH",
        help=(
            "After a single-target candidate parses as list[list[str]], write the table "
            "as TSV to PATH even if size or scoreability checks later fail "
            "(round-trips with load_s_box_tsv)"
        ),
    )
    parser.add_argument(
        "--primary-targets",
        action="store_true",
        help=(
            "Evaluate each primary cube edge n in 5..11 (domains n**3) and print a "
            "per-n metric report. Default tables are identity permutations; use "
            "--generate to request an LLM candidate per edge instead."
        ),
    )
    parser.add_argument(
        "--bonus-mixed",
        action="store_true",
        help=(
            "Evaluate a bonus mixed product alphabet with explicit (a,b,c) factors "
            "(default 5x5x6). Default table is the identity permutation; use "
            "--generate to request an LLM candidate instead."
        ),
    )
    parser.add_argument(
        "--mixed-factors",
        default=None,
        help="With --bonus-mixed, factors as '5,5,6' or '5x5x6' (default 5x5x6)",
    )
    parser.add_argument(
        "--generate",
        action="store_true",
        help="With --primary-targets or --bonus-mixed, call the LLM instead of identity tables",
    )
    return parser


def _print_metric_notes(metrics: dict) -> None:
    if metrics["max_modular_ddt_entry"] is not None:
        factors = metrics.get("product_group_factors")
        factors_note = f", product_group_factors={factors}" if factors is not None else ""
        print(
            "note: product-group strength metrics present "
            f"(cube_edge={metrics['cube_edge']}{factors_note}, "
            f"max_modular_ddt_entry={metrics['max_modular_ddt_entry']}, "
            f"max_character_sum_correlation={metrics['max_character_sum_correlation']}); "
            "XOR DDT / WHT remain None when the domain is not 2**input_length.",
            file=sys.stderr,
        )
    elif metrics["max_ddt_entry"] is None:
        print(
            "note: XOR DDT / WHT skipped (domain is not 2**input_length) and "
            "product-group metrics were not populated for this table.",
            file=sys.stderr,
        )


def _scoreability_rejection(
    metrics: dict,
    *,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None = None,
) -> str | None:
    """Return an error message when the candidate is not scoreable for this request."""
    if expects_product_group_metrics(
        num_unique_symbols,
        product_group_factors=product_group_factors,
    ):
        if (
            metrics["max_modular_ddt_entry"] is None
            or metrics["max_character_sum_correlation"] is None
        ):
            return (
                "candidate is not scoreable for this product-group alphabet "
                "(max_modular_ddt_entry / max_character_sum_correlation missing)"
            )
        return None
    if not metrics["domain_consistency"] or metrics["max_ddt_entry"] is None:
        return (
            "candidate is not scoreable for this power-of-two alphabet "
            "(domain_consistency false or max_ddt_entry missing)"
        )
    return None


def _maybe_save_tsv(path: str, candidate: list[list[str]]) -> str | None:
    """Write ``candidate`` to ``path``; return an error message on failure."""
    try:
        save_s_box_tsv(path, candidate)
    except Exception as exc:  # noqa: BLE001 -- surface write failures clearly
        return str(exc)
    return None


def _run_single_target(args: argparse.Namespace) -> int:
    # Parse without size enforcement so --save-tsv can persist a table that is the
    # wrong flattened length; size / scoreability still reject after the write.
    try:
        if args.raw_response is not None:
            text = Path(args.raw_response).read_text(encoding="utf-8")
            candidate = parse_s_box_from_llm_output(
                text,
                input_length=args.input_length,
                output_length=args.output_length,
                num_unique_symbols=args.num_unique_symbols,
                enforce_size=False,
            )
        else:
            candidate = get_s_box_for(
                args.input_length,
                args.output_length,
                args.num_unique_symbols,
                model_id=args.model,
                parse=True,
                enforce_size=False,
            )
    except Exception as exc:  # noqa: BLE001 -- CLI must surface LM/parse failures clearly
        print(f"error: {exc}", file=sys.stderr)
        return 1

    assert isinstance(candidate, list)

    if args.save_tsv is not None:
        save_error = _maybe_save_tsv(args.save_tsv, candidate)
        if save_error is not None:
            print(f"error: {save_error}", file=sys.stderr)
            return 1
        print(f"saved_tsv: {args.save_tsv}")

    try:
        require_requested_table_size(candidate, args.num_unique_symbols)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    metrics = evaluate_s_box(
        s_box=candidate,
        num_input_length=args.input_length,
        num_output_length=args.output_length,
        num_unique_symbols=args.num_unique_symbols,
    )
    rejection = _scoreability_rejection(
        metrics,
        num_unique_symbols=args.num_unique_symbols,
    )
    if rejection is not None:
        print(f"error: {rejection}", file=sys.stderr)
        return 1

    print("candidate_rows:", len(candidate))
    print("candidate_cols:", len(candidate[0]) if candidate else 0)
    print("metrics:")
    print(json.dumps(metrics, indent=2))
    _print_metric_notes(metrics)
    return 0


def _llm_table_factory(model_id: str):
    def factory(cube_edge: int) -> list[list[str]]:
        input_length, output_length, num_unique_symbols = prompt_params_for_edge(cube_edge)
        candidate = get_s_box_for(
            input_length,
            output_length,
            num_unique_symbols,
            model_id=model_id,
            parse=True,
        )
        assert isinstance(candidate, list)
        return candidate

    return factory


def _run_primary_targets(args: argparse.Namespace) -> int:
    if args.raw_response is not None:
        print(
            "error: --raw-response applies to single-target mode only; "
            "omit it when using --primary-targets or --bonus-mixed",
            file=sys.stderr,
        )
        return 2

    table_factory = _llm_table_factory(args.model) if args.generate else None
    try:
        report = evaluate_primary_targets(
            edges=PRIMARY_CUBE_EDGES,
            table_factory=table_factory,
        )
    except Exception as exc:  # noqa: BLE001 -- surface LM/parse failures clearly
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print("primary_targets_report:")
    print(json.dumps(report, indent=2))
    populated = sum(1 for row in report if row["max_modular_ddt_entry"] is not None)
    print(
        f"note: scored {len(report)} primary edges "
        f"({PRIMARY_CUBE_EDGES[0]}..{PRIMARY_CUBE_EDGES[-1]}); "
        f"product-group metrics populated for {populated}/{len(report)}.",
        file=sys.stderr,
    )
    return 0


def _llm_mixed_table_factory(model_id: str):
    def factory(factors: tuple[int, int, int]) -> list[list[str]]:
        input_length, output_length, num_unique_symbols = prompt_params_for_factors(factors)
        candidate = get_s_box_for(
            input_length,
            output_length,
            num_unique_symbols,
            model_id=model_id,
            parse=True,
            product_group_factors=factors,
        )
        assert isinstance(candidate, list)
        return candidate

    return factory


def _run_bonus_mixed(args: argparse.Namespace) -> int:
    if args.raw_response is not None:
        print(
            "error: --raw-response applies to single-target mode only; "
            "omit it when using --primary-targets or --bonus-mixed",
            file=sys.stderr,
        )
        return 2

    try:
        factors = parse_factors_arg(args.mixed_factors) if args.mixed_factors else DEFAULT_BONUS_FACTORS
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    table_factory = _llm_mixed_table_factory(args.model) if args.generate else None
    try:
        report = evaluate_mixed_targets(
            factor_list=(factors,),
            table_factory=table_factory,
        )
    except Exception as exc:  # noqa: BLE001 -- surface LM/parse failures clearly
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print("bonus_mixed_report:")
    print(json.dumps(report, indent=2))
    row = report[0]
    print(
        f"note: scored mixed product {format_factors(factors)} "
        f"(domain={row['num_unique_symbols']}); "
        f"product-group metrics "
        f"{'populated' if row['max_modular_ddt_entry'] is not None else 'missing'}; "
        f"cube_edge={row['cube_edge']}.",
        file=sys.stderr,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.primary_targets and args.bonus_mixed:
        print("error: use only one of --primary-targets or --bonus-mixed", file=sys.stderr)
        return 2
    if args.mixed_factors and not args.bonus_mixed:
        print("error: --mixed-factors requires --bonus-mixed", file=sys.stderr)
        return 2
    if args.save_tsv is not None and (args.primary_targets or args.bonus_mixed):
        print(
            "error: --save-tsv applies to single-target mode only; "
            "omit it when using --primary-targets or --bonus-mixed",
            file=sys.stderr,
        )
        return 2
    if args.primary_targets:
        return _run_primary_targets(args)
    if args.bonus_mixed:
        return _run_bonus_mixed(args)
    if args.generate:
        print("error: --generate requires --primary-targets or --bonus-mixed", file=sys.stderr)
        return 2
    return _run_single_target(args)


if __name__ == "__main__":
    raise SystemExit(main())
