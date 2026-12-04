"""Primary research-target cube alphabets: n**3 for each n in 5..11.

Experiment entry points and notebooks use this module for the shared ``3,3,n**3``
parameter mapping and for evaluation-only multi-target sweeps. Cryptographic scoring
stays in ``evaluate_s_box``; this module only chooses parameters, tables, and report shape.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from src.acceptance import acceptance_summary
from src.evaluate_s_box import evaluate_s_box

# Inclusive research range from architecture notes / PLAN-01.
PRIMARY_CUBE_EDGES: tuple[int, ...] = tuple(range(5, 12))

PRIMARY_INPUT_LENGTH = 3
PRIMARY_OUTPUT_LENGTH = 3


def domain_size_for_edge(cube_edge: int) -> int:
    """Return ``n**3`` for cube edge ``n``."""
    return cube_edge**3


def prompt_params_for_edge(cube_edge: int) -> tuple[int, int, int]:
    """Return ``(input_length, output_length, num_unique_symbols)`` for a primary cube."""
    return (PRIMARY_INPUT_LENGTH, PRIMARY_OUTPUT_LENGTH, domain_size_for_edge(cube_edge))


def hex_table_from_values(values: Sequence[int], columns: int) -> list[list[str]]:
    """Build a row-major hex symbol table (variable-width hex for values beyond ``0xff``)."""
    if columns < 1:
        raise ValueError(f"columns must be >= 1; got {columns}")
    rows: list[list[str]] = []
    for start in range(0, len(values), columns):
        chunk = values[start : start + columns]
        rows.append([format(value, "x") for value in chunk])
    return rows


def identity_cube_table(cube_edge: int, *, columns: int | None = None) -> list[list[str]]:
    """Identity permutation on ``0 .. n**3 - 1`` as a ``list[list[str]]`` hex table.

    Default layout is ``n`` rows of ``n**2`` columns so the flattened size is exactly ``n**3``.
    """
    domain = domain_size_for_edge(cube_edge)
    cols = columns if columns is not None else cube_edge * cube_edge
    return hex_table_from_values(list(range(domain)), cols)


def summarize_target_metrics(cube_edge: int, metrics: Mapping[str, Any]) -> dict[str, Any]:
    """Compact per-``n`` row from an ``evaluate_s_box`` result dict (no invented XOR scores)."""
    num_unique_symbols = domain_size_for_edge(cube_edge)
    summary = acceptance_summary(dict(metrics), num_unique_symbols=num_unique_symbols)
    return {
        "cube_edge": cube_edge,
        "num_unique_symbols": num_unique_symbols,
        "domain_size": metrics.get("domain_size"),
        "domain_consistency": metrics.get("domain_consistency"),
        "range_consistency": metrics.get("range_consistency"),
        "max_ddt_entry": metrics.get("max_ddt_entry"),
        "max_linear_correlation": metrics.get("max_linear_correlation"),
        "is_bent": metrics.get("is_bent"),
        "evaluated_cube_edge": metrics.get("cube_edge"),
        "product_group_embedding": metrics.get("product_group_embedding"),
        "max_modular_ddt_entry": metrics.get("max_modular_ddt_entry"),
        "max_character_sum_correlation": metrics.get("max_character_sum_correlation"),
        "accepted": summary["accepted"],
        "acceptance_branch": summary["branch"],
        "acceptance_limits": summary["limits"],
    }


def evaluate_primary_targets(
    tables_by_edge: Mapping[int, list[list[str]]] | None = None,
    *,
    edges: Iterable[int] = PRIMARY_CUBE_EDGES,
    table_factory: Callable[[int], list[list[str]]] | None = None,
) -> list[dict[str, Any]]:
    """Score one candidate per primary cube edge via ``evaluate_s_box``.

    When ``tables_by_edge`` omits an edge (or is ``None``), ``table_factory`` builds the
    table; the default factory is :func:`identity_cube_table` so operators can run an
    evaluation-only sweep without an LLM.
    """
    factory = table_factory or identity_cube_table
    provided = tables_by_edge or {}
    report: list[dict[str, Any]] = []
    for cube_edge in edges:
        table = provided.get(cube_edge)
        if table is None:
            table = factory(cube_edge)
        input_length, output_length, num_unique_symbols = prompt_params_for_edge(cube_edge)
        metrics = evaluate_s_box(
            s_box=table,
            num_input_length=input_length,
            num_output_length=output_length,
            num_unique_symbols=num_unique_symbols,
        )
        row = summarize_target_metrics(cube_edge, metrics)
        row["candidate_rows"] = len(table)
        row["candidate_cols"] = len(table[0]) if table else 0
        report.append(row)
    return report
