"""LLM PoC entry: request a 3 x 3-style S-box, parse it, and score it.

Single-target mode (default) generates or parses one candidate. ``--primary-targets``
runs an evaluation sweep across ``n**3`` for each ``n`` in ``5..11`` and prints a
per-``n`` metric report (identity tables by default; optional LLM generation per edge).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.evaluate_s_box import evaluate_s_box
from src.primary_targets import (
    PRIMARY_CUBE_EDGES,
    evaluate_primary_targets,
    prompt_params_for_edge,
)
from src.utils import get_s_box_for, parse_s_box_from_llm_output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a candidate S-box via Ollama and evaluate it with evaluate_s_box, "
            "or sweep primary n**3 research targets."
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
        "--primary-targets",
        action="store_true",
        help=(
            "Evaluate each primary cube edge n in 5..11 (domains n**3) and print a "
            "per-n metric report. Default tables are identity permutations; use "
            "--generate to request an LLM candidate per edge instead."
        ),
    )
    parser.add_argument(
        "--generate",
        action="store_true",
        help="With --primary-targets, call the LLM for each n instead of identity tables",
    )
    return parser


def _print_metric_notes(metrics: dict) -> None:
    if metrics["max_modular_ddt_entry"] is not None:
        print(
            "note: product-group strength metrics present "
            f"(cube_edge={metrics['cube_edge']}, "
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


def _run_single_target(args: argparse.Namespace) -> int:
    try:
        if args.raw_response is not None:
            text = Path(args.raw_response).read_text(encoding="utf-8")
            candidate = parse_s_box_from_llm_output(text)
        else:
            candidate = get_s_box_for(
                args.input_length,
                args.output_length,
                args.num_unique_symbols,
                model_id=args.model,
                parse=True,
            )
    except Exception as exc:  # noqa: BLE001 -- CLI must surface LM/parse failures clearly
        print(f"error: {exc}", file=sys.stderr)
        return 1

    assert isinstance(candidate, list)
    metrics = evaluate_s_box(
        s_box=candidate,
        num_input_length=args.input_length,
        num_output_length=args.output_length,
        num_unique_symbols=args.num_unique_symbols,
    )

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
            "omit it when using --primary-targets",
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


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.primary_targets:
        return _run_primary_targets(args)
    if args.generate:
        print("error: --generate requires --primary-targets", file=sys.stderr)
        return 2
    return _run_single_target(args)


if __name__ == "__main__":
    raise SystemExit(main())
