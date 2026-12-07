"""Continuous fitness ranking over ``evaluate_s_box`` result dicts.

Scoring formulas stay in ``evaluate_s_box``. Acceptance cutoffs stay in ``acceptance``.
This module only turns observed metric peaks into a comparable float for search / DSPy
ranking; boolean pass/fail still comes from ``strength_rejection``.
"""

from __future__ import annotations

from typing import Any

from src.acceptance import strength_rejection


def product_group_fitness(
    metrics: dict[str, Any],
    *,
    flat_size: int,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None = None,
) -> tuple[float, bool]:
    """Rank product-group candidates; lower modular DDT / character-sum is better.

    Float shape mirrors the historical DSPy adapter: ``1/(1+modular)`` plus a correlation
    term and a small structural bonus. Boolean pass uses shared acceptance helpers.
    """
    structure_ok = flat_size == num_unique_symbols
    modular = float(metrics["max_modular_ddt_entry"])
    corr = float(metrics["max_character_sum_correlation"])
    score = 1.0 / (1.0 + modular)
    score += 0.5 * (1.0 - corr)
    if structure_ok:
        score += 0.25
    rejection = strength_rejection(
        metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    passed = bool(structure_ok and rejection is None)
    return score, passed


def xor_fitness(metrics: dict[str, Any], *, num_unique_symbols: int) -> tuple[float, bool]:
    """Rank XOR / power-of-two candidates; lower ``max_ddt_entry`` is better."""
    score = 1.0 / (1.0 + float(metrics["max_ddt_entry"]))
    if metrics["domain_consistency"]:
        score += 0.5
    if metrics["range_consistency"]:
        score += 0.25
    rejection = strength_rejection(metrics, num_unique_symbols=num_unique_symbols)
    passed = bool(metrics["domain_consistency"] and rejection is None)
    return score, passed


def structural_fitness(*, flat_size: int, num_unique_symbols: int) -> tuple[float, bool]:
    """Fallback when neither product-group nor XOR strength keys are present."""
    ok = flat_size == num_unique_symbols
    return (1.0 if ok else 0.0), ok


def fitness_from_metrics(
    metrics: dict[str, Any],
    *,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None = None,
) -> tuple[float, bool]:
    """Dispatch ranking by which evaluator keys are populated (product-group preferred)."""
    flat_size = int(metrics["domain_size"])
    if metrics.get("max_modular_ddt_entry") is not None:
        return product_group_fitness(
            metrics,
            flat_size=flat_size,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        )
    if metrics.get("max_ddt_entry") is not None:
        return xor_fitness(metrics, num_unique_symbols=num_unique_symbols)
    return structural_fitness(flat_size=flat_size, num_unique_symbols=num_unique_symbols)
