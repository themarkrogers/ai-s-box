"""Bonus mixed product alphabets: explicit (a, b, c) mapping and evaluation helpers.

Experiment entry points use this module for unequal Cubigma-facing products such as
``5x5x6``. Cryptographic scoring stays in ``evaluate_s_box``; this module only chooses
parameters, tables, and report shape. Primary equal-edge cubes remain in
``primary_targets``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from src.acceptance import acceptance_summary
from src.evaluate_s_box import ProductGroupFactors, domain_size_for_factors, evaluate_s_box
from src.primary_targets import PRIMARY_INPUT_LENGTH, PRIMARY_OUTPUT_LENGTH, hex_table_from_values

# First bonus product from architecture / FEAT-04 notes; additional products can share this path.
DEFAULT_BONUS_FACTORS: ProductGroupFactors = (5, 5, 6)
BONUS_PRODUCT_FACTORS: tuple[ProductGroupFactors, ...] = (
    (5, 5, 6),
    (5, 5, 8),
    (5, 6, 6),
)


def prompt_params_for_factors(factors: ProductGroupFactors) -> tuple[int, int, int]:
    """Return ``(input_length, output_length, num_unique_symbols)`` for a mixed product.

    Prompt scalars stay ``3, 3`` (trio / 3D-width markers). Domain size is ``a * b * c``.
    Callers must still pass ``factors`` explicitly into ``evaluate_s_box``.
    """
    return (PRIMARY_INPUT_LENGTH, PRIMARY_OUTPUT_LENGTH, domain_size_for_factors(factors))


def identity_mixed_table(
    factors: ProductGroupFactors,
    *,
    columns: int | None = None,
) -> list[list[str]]:
    """Identity permutation on ``0 .. a*b*c - 1`` as a ``list[list[str]]`` hex table.

    Default layout is ``a`` rows of ``b * c`` columns (row-major flatten = domain size).
    Flat indices still embed with little-endian factors ``(a, b, c)`` inside the evaluator.
    """
    a, b, c = factors
    domain = domain_size_for_factors(factors)
    cols = columns if columns is not None else b * c
    table = hex_table_from_values(list(range(domain)), cols)
    if columns is None and len(table) != a:
        raise ValueError(f"expected {a} rows for factors {factors}; got {len(table)}")
    return table


def summarize_mixed_metrics(factors: ProductGroupFactors, metrics: Mapping[str, Any]) -> dict[str, Any]:
    """Compact per-product row from an ``evaluate_s_box`` result dict."""
    resolved = (int(factors[0]), int(factors[1]), int(factors[2]))
    num_unique_symbols = domain_size_for_factors(resolved)
    summary = acceptance_summary(
        dict(metrics),
        num_unique_symbols=num_unique_symbols,
        product_group_factors=resolved,
    )
    return {
        "product_group_factors": resolved,
        "num_unique_symbols": num_unique_symbols,
        "domain_size": metrics.get("domain_size"),
        "domain_consistency": metrics.get("domain_consistency"),
        "range_consistency": metrics.get("range_consistency"),
        "max_ddt_entry": metrics.get("max_ddt_entry"),
        "max_linear_correlation": metrics.get("max_linear_correlation"),
        "is_bent": metrics.get("is_bent"),
        "cube_edge": metrics.get("cube_edge"),
        "evaluated_product_group_factors": metrics.get("product_group_factors"),
        "product_group_embedding": metrics.get("product_group_embedding"),
        "max_modular_ddt_entry": metrics.get("max_modular_ddt_entry"),
        "max_character_sum_correlation": metrics.get("max_character_sum_correlation"),
        "accepted": summary["accepted"],
        "acceptance_branch": summary["branch"],
        "acceptance_limits": summary["limits"],
    }


def evaluate_mixed_targets(
    tables_by_factors: Mapping[ProductGroupFactors, list[list[str]]] | None = None,
    *,
    factor_list: Iterable[ProductGroupFactors] = (DEFAULT_BONUS_FACTORS,),
    table_factory: Callable[[ProductGroupFactors], list[list[str]]] | None = None,
) -> list[dict[str, Any]]:
    """Score one candidate per mixed product via ``evaluate_s_box`` with explicit factors.

    When ``tables_by_factors`` omits a product (or is ``None``), ``table_factory`` builds the
    table; the default factory is :func:`identity_mixed_table`.
    """
    factory = table_factory or identity_mixed_table
    provided = tables_by_factors or {}
    report: list[dict[str, Any]] = []
    for factors in factor_list:
        resolved = (int(factors[0]), int(factors[1]), int(factors[2]))
        table = provided.get(resolved)
        if table is None:
            table = factory(resolved)
        input_length, output_length, num_unique_symbols = prompt_params_for_factors(resolved)
        metrics = evaluate_s_box(
            s_box=table,
            num_input_length=input_length,
            num_output_length=output_length,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=resolved,
        )
        row = summarize_mixed_metrics(resolved, metrics)
        row["candidate_rows"] = len(table)
        row["candidate_cols"] = len(table[0]) if table else 0
        report.append(row)
    return report


def parse_factors_arg(text: str) -> ProductGroupFactors:
    """Parse ``a,b,c`` or ``axbxc`` into a factor triple."""
    cleaned = text.strip().lower().replace("x", ",")
    parts = [part.strip() for part in cleaned.split(",") if part.strip()]
    if len(parts) != 3:
        raise ValueError(f"expected three factors like '5,5,6' or '5x5x6'; got {text!r}")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def format_factors(factors: Sequence[int]) -> str:
    """Format factors as ``axbxc`` for CLI / report labels."""
    return "x".join(str(value) for value in factors)
