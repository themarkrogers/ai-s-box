"""LLM PoC entry: request a 3 x 3-style S-box, parse it, and score it.

Single-target mode (default) generates or parses one candidate; optional
``--mixed-factors`` supplies explicit product-group factors for unequal alphabets.
``--optimize`` runs in-repo local search from an LLM / random / identity seed.
``--primary-targets`` runs an evaluation sweep across ``n**3`` for each ``n`` in ``5..11``.
``--bonus-mixed`` scores a bonus mixed product (default ``5x5x6``) with explicit factors.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from src.acceptance import acceptance_summary, strength_rejection
from src.evaluate_s_box import evaluate_s_box
from src.generation_notes import append_attempt, load_attempts
from src.local_search import (
    SeedSource,
    hill_climb_s_box,
    random_permutation_values,
    run_record_from_result,
    table_from_values,
)
from src.mixed_targets import (
    DEFAULT_BONUS_FACTORS,
    evaluate_mixed_targets,
    format_factors,
    identity_mixed_table,
    parse_factors_arg,
    prompt_params_for_factors,
)
from src.primary_targets import (
    PRIMARY_CUBE_EDGES,
    evaluate_primary_targets,
    identity_cube_table,
    prompt_params_for_edge,
)
from src.ranking import fitness_from_metrics
from src.utils import (
    GenerationAttempt,
    GenerationTarget,
    generate_s_box_candidate,
    parse_s_box_from_llm_output,
    require_requested_table_size,
    save_s_box_tsv,
    scoreability_rejection,
    summarize_attempts,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a candidate S-box via Ollama and evaluate it with evaluate_s_box, "
            "optionally optimize with local search, sweep primary n**3 research targets, "
            "or score a bonus mixed product alphabet."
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
            "After a single-target candidate is available (LLM / seed / optimized best), "
            "write the table as TSV to PATH even if strength checks later fail "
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
        help=(
            "Product factors as '5,5,7' or '5x5x7' for single-target scoring/prompts, "
            "or with --bonus-mixed (bonus default 5x5x6)"
        ),
    )
    parser.add_argument(
        "--generate",
        action="store_true",
        help="With --primary-targets or --bonus-mixed, call the LLM instead of identity tables",
    )
    parser.add_argument(
        "--optimize",
        action="store_true",
        help=(
            "Run in-repo hill-climb local search from the seed table (LLM / raw / "
            "--seed-source). Explicit mode; does not change evaluation-only identity sweeps."
        ),
    )
    parser.add_argument(
        "--search-budget",
        type=int,
        default=200,
        help="Local-search mutation budget when --optimize is set (default 200)",
    )
    parser.add_argument(
        "--seed-source",
        choices=("llm", "random", "identity"),
        default=None,
        help=(
            "Seed for single-target or generate+optimize paths "
            "(default: llm when calling the model, else identity for --raw-response)"
        ),
    )
    parser.add_argument(
        "--attempts",
        type=int,
        default=3,
        help="LLM generation attempts with metric feedback (default 3)",
    )
    parser.add_argument(
        "--notes",
        default=None,
        metavar="PATH",
        help=(
            "Single-target LLM runs: append every attempt to this JSON Lines notes file and "
            "fold earlier notes for the same target into the retry prompt history"
        ),
    )
    parser.add_argument(
        "--candidates-dir",
        default=None,
        metavar="DIR",
        help=(
            "Archive best-so-far / accepted tables as TSV plus a JSON run record under DIR "
            "(single-target, or each edge/product when generating sweeps)"
        ),
    )
    parser.add_argument(
        "--rng-seed",
        type=int,
        default=None,
        help="Optional RNG seed for --seed-source random and local-search mutations",
    )
    return parser


def _print_metric_notes(metrics: dict, *, num_unique_symbols: int, factors=None) -> None:
    summary = acceptance_summary(
        metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=factors,
    )
    print(
        f"note: acceptance accepted={summary['accepted']} branch={summary['branch']} limits={summary['limits']}",
        file=sys.stderr,
    )
    if metrics["max_modular_ddt_entry"] is not None:
        pg_factors = metrics.get("product_group_factors")
        factors_note = f", product_group_factors={pg_factors}" if pg_factors is not None else ""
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


def _print_attempt_summary(attempts: Sequence[GenerationAttempt]) -> None:
    print(f"llm_attempt_summary: {json.dumps(summarize_attempts(attempts))}")


def _maybe_save_tsv(path: str, candidate: list[list[str]]) -> str | None:
    """Write ``candidate`` to ``path``; return an error message on failure."""
    try:
        save_s_box_tsv(path, candidate)
    except Exception as exc:  # noqa: BLE001 -- surface write failures clearly
        return str(exc)
    return None


def _archive_candidate(
    candidates_dir: str | Path,
    *,
    stem: str,
    table: list[list[str]],
    record: dict,
) -> tuple[Path, Path]:
    """Write ``stem.tsv`` and ``stem.json`` under ``candidates_dir``; return both paths."""
    directory = Path(candidates_dir)
    directory.mkdir(parents=True, exist_ok=True)
    tsv_path = directory / f"{stem}.tsv"
    json_path = directory / f"{stem}.json"
    save_s_box_tsv(tsv_path, table)
    record = dict(record)
    record["tsv_path"] = str(tsv_path)
    json_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return tsv_path, json_path


def _resolve_single_target_factors(
    args: argparse.Namespace,
) -> tuple[tuple[int, int, int] | None, int | None]:
    """Parse optional ``--mixed-factors`` and validate ``num_unique_symbols == a*b*c``.

    Returns ``(factors, error_exit_code)``. On success ``error_exit_code`` is ``None``.
    """
    if args.mixed_factors is None:
        return None, None
    try:
        factors = parse_factors_arg(args.mixed_factors)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return None, 2
    _, _, expected_symbols = prompt_params_for_factors(factors)
    if args.num_unique_symbols != expected_symbols:
        print(
            f"error: --num-unique-symbols {args.num_unique_symbols} does not match "
            f"--mixed-factors {format_factors(factors)} (product {expected_symbols})",
            file=sys.stderr,
        )
        return None, 2
    return factors, None


def _default_seed_source(args: argparse.Namespace) -> SeedSource:
    if args.seed_source is not None:
        return args.seed_source  # type: ignore[return-value]
    if args.raw_response is not None:
        return "llm"  # raw file stands in for an LLM seed
    if args.optimize and not args.generate and (args.primary_targets or args.bonus_mixed):
        return "identity"
    return "llm"


def _seed_table_for_params(
    *,
    seed_source: SeedSource,
    input_length: int,
    output_length: int,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None,
    model_id: str,
    attempts: int,
    raw_response: str | None,
    rng: random.Random,
    prior_attempts: Sequence[GenerationAttempt] = (),
    on_attempt: Callable[[GenerationAttempt], None] | None = None,
) -> tuple[list[list[str]], SeedSource, dict | None, int]:
    """Return ``(table, resolved_source, generation_metrics_or_none, llm_attempts_used)``.

    ``prior_attempts`` / ``on_attempt`` are forwarded to LLM generation only.
    """
    if raw_response is not None:
        text = Path(raw_response).read_text(encoding="utf-8")
        table = parse_s_box_from_llm_output(
            text,
            input_length=input_length,
            output_length=output_length,
            num_unique_symbols=num_unique_symbols,
            enforce_size=False,
        )
        return table, "llm", None, 0

    if seed_source == "identity":
        if product_group_factors is not None:
            return identity_mixed_table(product_group_factors), "identity", None, 0
        edge = round(num_unique_symbols ** (1.0 / 3.0))
        if edge >= 2 and edge**3 == num_unique_symbols:
            return identity_cube_table(edge), "identity", None, 0
        values = list(range(num_unique_symbols))
        # Prefer a square-ish layout when not a cube.
        columns = int(num_unique_symbols**0.5) or 1
        while num_unique_symbols % columns != 0 and columns > 1:
            columns -= 1
        return table_from_values(values, columns=columns), "identity", None, 0

    if seed_source == "random":
        values = random_permutation_values(num_unique_symbols, rng)
        if product_group_factors is not None:
            a, b, c = product_group_factors
            columns = b * c
        else:
            edge = round(num_unique_symbols ** (1.0 / 3.0))
            if edge >= 2 and edge**3 == num_unique_symbols:
                columns = edge * edge
            else:
                columns = max(1, int(num_unique_symbols**0.5))
        return table_from_values(values, columns=columns), "random", None, 0

    # llm
    result = generate_s_box_candidate(
        input_length,
        output_length,
        num_unique_symbols,
        model_id=model_id,
        enforce_size=False,
        product_group_factors=product_group_factors,
        attempts=attempts,
        prior_attempts=prior_attempts,
        on_attempt=on_attempt,
    )
    return result.table, "llm", result.metrics, result.attempts_used


def _run_single_target(args: argparse.Namespace) -> int:
    factors, factor_error = _resolve_single_target_factors(args)
    if factor_error is not None:
        return factor_error

    rng = random.Random(args.rng_seed)
    seed_source = _default_seed_source(args)
    uses_llm = args.raw_response is None and seed_source == "llm"
    if args.notes is not None and not uses_llm:
        print(
            "note: --notes not used (no LLM generation with --raw-response or a non-llm --seed-source)",
            file=sys.stderr,
        )

    run_attempts: list[GenerationAttempt] = []

    def record_attempt(attempt: GenerationAttempt) -> None:
        run_attempts.append(attempt)
        if args.notes is not None:
            append_attempt(args.notes, attempt)

    try:
        prior_attempts: list[GenerationAttempt] = []
        if uses_llm and args.notes is not None:
            target = GenerationTarget(args.input_length, args.output_length, args.num_unique_symbols, factors)
            prior_attempts, skipped = load_attempts(args.notes, target=target)
            skipped_note = f" (skipped {skipped} malformed line(s))" if skipped else ""
            print(
                f"note: loaded {len(prior_attempts)} prior attempt(s) for this target from {args.notes}{skipped_note}",
                file=sys.stderr,
            )
        candidate, resolved_source, gen_metrics, attempts_used = _seed_table_for_params(
            seed_source=seed_source,
            input_length=args.input_length,
            output_length=args.output_length,
            num_unique_symbols=args.num_unique_symbols,
            product_group_factors=factors,
            model_id=args.model,
            attempts=args.attempts,
            raw_response=args.raw_response,
            rng=rng,
            prior_attempts=prior_attempts,
            on_attempt=record_attempt,
        )
    except KeyboardInterrupt:
        _print_attempt_summary(run_attempts)
        print("error: interrupted; attempts so far are summarized above", file=sys.stderr)
        return 130
    except Exception as exc:  # noqa: BLE001 -- CLI must surface LM/parse failures clearly
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if uses_llm:
        _print_attempt_summary(run_attempts)

    search_record: dict | None = None
    if args.optimize:
        try:
            require_requested_table_size(candidate, args.num_unique_symbols)
            opt = hill_climb_s_box(
                candidate,
                num_input_length=args.input_length,
                num_output_length=args.output_length,
                num_unique_symbols=args.num_unique_symbols,
                product_group_factors=factors,
                max_steps=args.search_budget,
                seed_source=resolved_source,
                rng=rng,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"error: {exc}", file=sys.stderr)
            return 1
        candidate = opt.table
        metrics = opt.metrics
        search_record = run_record_from_result(
            opt,
            num_unique_symbols=args.num_unique_symbols,
            product_group_factors=factors,
            model_id=args.model,
            search_budget=args.search_budget,
        )
        search_record["llm_attempts_used"] = attempts_used
        print("local_search:")
        print(json.dumps(search_record, indent=2))
    else:
        if args.save_tsv is not None:
            # Preserve historical contract: persist even when size later fails.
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
        metrics = (
            gen_metrics
            if gen_metrics is not None
            else evaluate_s_box(
                s_box=candidate,
                num_input_length=args.input_length,
                num_output_length=args.output_length,
                num_unique_symbols=args.num_unique_symbols,
                product_group_factors=factors,
            )
        )

    if args.optimize and args.save_tsv is not None:
        save_error = _maybe_save_tsv(args.save_tsv, candidate)
        if save_error is not None:
            print(f"error: {save_error}", file=sys.stderr)
            return 1
        print(f"saved_tsv: {args.save_tsv}")

    fitness, _ = fitness_from_metrics(
        metrics,
        num_unique_symbols=args.num_unique_symbols,
        product_group_factors=factors,
    )
    print(f"seed_source: {resolved_source}")
    print(f"fitness: {fitness}")
    if attempts_used:
        print(f"llm_attempts_used: {attempts_used}")
    print("candidate_rows:", len(candidate))
    print("candidate_cols:", len(candidate[0]) if candidate else 0)
    print("metrics:")
    print(json.dumps(metrics, indent=2))
    _print_metric_notes(
        metrics,
        num_unique_symbols=args.num_unique_symbols,
        factors=factors,
    )

    if args.candidates_dir is not None:
        edge = metrics.get("cube_edge")
        if factors is not None:
            stem = f"{format_factors(factors)}-best"
        elif edge is not None:
            stem = f"{edge}x{edge}x{edge}-best"
        else:
            stem = f"n{args.num_unique_symbols}-best"
        record = search_record or {
            "product_group_factors": list(factors) if factors else metrics.get("product_group_factors"),
            "cube_edge": metrics.get("cube_edge"),
            "model_id": args.model,
            "seed_source": resolved_source,
            "search_budget": 0,
            "search_steps_used": 0,
            "fitness": fitness,
            "metrics": metrics,
            "acceptance_summary": acceptance_summary(
                metrics,
                num_unique_symbols=args.num_unique_symbols,
                product_group_factors=factors,
            ),
            "llm_attempts_used": attempts_used,
        }
        tsv_path, json_path = _archive_candidate(
            args.candidates_dir,
            stem=stem,
            table=candidate,
            record=record,
        )
        print(f"archived_tsv: {tsv_path}")
        print(f"archived_record: {json_path}")

    rejection = scoreability_rejection(
        metrics,
        num_unique_symbols=args.num_unique_symbols,
        product_group_factors=factors,
    ) or strength_rejection(
        metrics,
        num_unique_symbols=args.num_unique_symbols,
        product_group_factors=factors,
    )
    if rejection is not None:
        print(f"error: {rejection}", file=sys.stderr)
        return 1
    return 0


def _hybrid_cube_factory(args: argparse.Namespace, rng: random.Random):
    def factory(cube_edge: int) -> list[list[str]]:
        input_length, output_length, num_unique_symbols = prompt_params_for_edge(cube_edge)
        seed_source: SeedSource = args.seed_source or ("llm" if args.generate else "identity")
        if not args.generate and seed_source == "llm":
            seed_source = "identity"
        table, resolved, _, _ = _seed_table_for_params(
            seed_source=seed_source,
            input_length=input_length,
            output_length=output_length,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=None,
            model_id=args.model,
            attempts=args.attempts,
            raw_response=None,
            rng=rng,
        )
        if args.optimize:
            opt = hill_climb_s_box(
                table,
                num_input_length=input_length,
                num_output_length=output_length,
                num_unique_symbols=num_unique_symbols,
                product_group_factors=(cube_edge, cube_edge, cube_edge),
                max_steps=args.search_budget,
                seed_source=resolved,
                rng=rng,
            )
            table = opt.table
            if args.candidates_dir is not None:
                record = run_record_from_result(
                    opt,
                    num_unique_symbols=num_unique_symbols,
                    product_group_factors=(cube_edge, cube_edge, cube_edge),
                    model_id=args.model if args.generate else None,
                    search_budget=args.search_budget,
                )
                _archive_candidate(
                    args.candidates_dir,
                    stem=f"{cube_edge}x{cube_edge}x{cube_edge}-best",
                    table=table,
                    record=record,
                )
        elif args.candidates_dir is not None and args.generate:
            metrics = evaluate_s_box(
                s_box=table,
                num_input_length=input_length,
                num_output_length=output_length,
                num_unique_symbols=num_unique_symbols,
            )
            fitness, _ = fitness_from_metrics(metrics, num_unique_symbols=num_unique_symbols)
            record = {
                "cube_edge": cube_edge,
                "model_id": args.model,
                "seed_source": resolved,
                "search_budget": 0,
                "fitness": fitness,
                "metrics": metrics,
                "acceptance_summary": acceptance_summary(
                    metrics,
                    num_unique_symbols=num_unique_symbols,
                ),
            }
            _archive_candidate(
                args.candidates_dir,
                stem=f"{cube_edge}x{cube_edge}x{cube_edge}-best",
                table=table,
                record=record,
            )
        return table

    return factory


def _run_primary_targets(args: argparse.Namespace) -> int:
    if args.raw_response is not None:
        print(
            "error: --raw-response applies to single-target mode only; "
            "omit it when using --primary-targets or --bonus-mixed",
            file=sys.stderr,
        )
        return 2

    rng = random.Random(args.rng_seed)
    if args.generate or args.optimize:
        table_factory = _hybrid_cube_factory(args, rng)
    else:
        table_factory = None

    try:
        report = evaluate_primary_targets(
            edges=PRIMARY_CUBE_EDGES,
            table_factory=table_factory,
        )
    except Exception as exc:  # noqa: BLE001 -- surface LM/parse failures clearly
        print(f"error: {exc}", file=sys.stderr)
        return 1

    # Enrich report with fitness for best-of ranking when generating / optimizing.
    for row in report:
        if row.get("max_modular_ddt_entry") is not None:
            fake_metrics = {
                "domain_size": row["num_unique_symbols"],
                "max_modular_ddt_entry": row["max_modular_ddt_entry"],
                "max_character_sum_correlation": row["max_character_sum_correlation"],
                "max_ddt_entry": row.get("max_ddt_entry"),
                "domain_consistency": row.get("domain_consistency"),
                "range_consistency": row.get("range_consistency"),
            }
            fitness, _ = fitness_from_metrics(
                fake_metrics,
                num_unique_symbols=row["num_unique_symbols"],
            )
            row["fitness"] = fitness

    print("primary_targets_report:")
    print(json.dumps(report, indent=2))
    populated = sum(1 for row in report if row["max_modular_ddt_entry"] is not None)
    accepted = sum(1 for row in report if row.get("accepted"))
    best = max(
        (row for row in report if row.get("fitness") is not None),
        key=lambda row: row["fitness"],
        default=None,
    )
    print(
        f"note: scored {len(report)} primary edges "
        f"({PRIMARY_CUBE_EDGES[0]}..{PRIMARY_CUBE_EDGES[-1]}); "
        f"product-group metrics populated for {populated}/{len(report)}; "
        f"accepted={accepted}/{len(report)} "
        "(evaluation-only identity sweeps are not failed solely for weak acceptance).",
        file=sys.stderr,
    )
    if best is not None:
        print(
            f"note: best-of fitness={best['fitness']} at cube_edge={best['cube_edge']} "
            f"(max_modular_ddt_entry={best['max_modular_ddt_entry']}, "
            f"max_character_sum_correlation={best['max_character_sum_correlation']}).",
            file=sys.stderr,
        )
    return 0


def _hybrid_mixed_factory(args: argparse.Namespace, rng: random.Random):
    def factory(factors: tuple[int, int, int]) -> list[list[str]]:
        input_length, output_length, num_unique_symbols = prompt_params_for_factors(factors)
        seed_source: SeedSource = args.seed_source or ("llm" if args.generate else "identity")
        if not args.generate and seed_source == "llm":
            seed_source = "identity"
        table, resolved, _, _ = _seed_table_for_params(
            seed_source=seed_source,
            input_length=input_length,
            output_length=output_length,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=factors,
            model_id=args.model,
            attempts=args.attempts,
            raw_response=None,
            rng=rng,
        )
        if args.optimize:
            opt = hill_climb_s_box(
                table,
                num_input_length=input_length,
                num_output_length=output_length,
                num_unique_symbols=num_unique_symbols,
                product_group_factors=factors,
                max_steps=args.search_budget,
                seed_source=resolved,
                rng=rng,
            )
            table = opt.table
            if args.candidates_dir is not None:
                record = run_record_from_result(
                    opt,
                    num_unique_symbols=num_unique_symbols,
                    product_group_factors=factors,
                    model_id=args.model if args.generate else None,
                    search_budget=args.search_budget,
                )
                _archive_candidate(
                    args.candidates_dir,
                    stem=f"{format_factors(factors)}-best",
                    table=table,
                    record=record,
                )
        return table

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

    rng = random.Random(args.rng_seed)
    if args.generate or args.optimize:
        table_factory = _hybrid_mixed_factory(args, rng)
    else:
        table_factory = None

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
        f"cube_edge={row['cube_edge']}; accepted={row.get('accepted')} "
        "(evaluation-only identity sweeps are not failed solely for weak acceptance).",
        file=sys.stderr,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.primary_targets and args.bonus_mixed:
        print("error: use only one of --primary-targets or --bonus-mixed", file=sys.stderr)
        return 2
    if args.mixed_factors and args.primary_targets:
        print(
            "error: --mixed-factors applies to single-target or --bonus-mixed; omit it when using --primary-targets",
            file=sys.stderr,
        )
        return 2
    if args.save_tsv is not None and (args.primary_targets or args.bonus_mixed):
        print(
            "error: --save-tsv applies to single-target mode only; "
            "omit it when using --primary-targets or --bonus-mixed",
            file=sys.stderr,
        )
        return 2
    if args.notes is not None and (args.primary_targets or args.bonus_mixed):
        print(
            "error: --notes applies to single-target mode only; omit it when using --primary-targets or --bonus-mixed",
            file=sys.stderr,
        )
        return 2
    if args.search_budget < 0:
        print("error: --search-budget must be >= 0", file=sys.stderr)
        return 2
    if args.attempts < 1:
        print("error: --attempts must be >= 1", file=sys.stderr)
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
