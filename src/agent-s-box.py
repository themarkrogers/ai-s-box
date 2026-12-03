"""One-shot LLM PoC entry: request a 3 x 3-style S-box, parse it, and score it."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.evaluate_s_box import evaluate_s_box
from src.utils import get_s_box_for, parse_s_box_from_llm_output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a candidate S-box via Ollama and evaluate it with evaluate_s_box."
    )
    parser.add_argument("--input-length", type=int, default=3, help="Prompt input-length parameter")
    parser.add_argument("--output-length", type=int, default=3, help="Prompt output-length parameter")
    parser.add_argument(
        "--num-unique-symbols",
        type=int,
        default=125,
        help="Requested alphabet size (default 5**3 == 125)",
    )
    parser.add_argument("--model", default="mistral", help="Ollama model id")
    parser.add_argument(
        "--raw-response",
        default=None,
        help="Skip the LLM call and parse this file as model output (offline / dry-run)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
