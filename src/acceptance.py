"""Cryptographic acceptance limits over ``evaluate_s_box`` result dicts.

Scoring formulas stay in ``evaluate_s_box``. This module only decides whether observed
metric peaks meet the shared research PoC strength policy (not a Cubigma security proof).
"""

from __future__ import annotations

import math
from typing import Any

ProductGroupFactors = tuple[int, int, int]


def product_group_acceptance_limits(factors: ProductGroupFactors) -> tuple[int, float]:
    """Return ``(max_modular_ddt_entry, max_character_sum_correlation)`` caps.

    Modular peak: ``max(4, max(a, b, c))``. Character-sum: ``3.0 / sqrt(a*b*c)``.
    """
    a, b, c = (int(factors[0]), int(factors[1]), int(factors[2]))
    if min(a, b, c) < 2:
        raise ValueError(f"each product_group_factors edge must be >= 2; got {(a, b, c)}")
    domain = a * b * c
    return max(4, max(a, b, c)), 3.0 / math.sqrt(domain)


def xor_acceptance_limits() -> int:
    """Return the XOR ``max_ddt_entry`` cap (AES / Rijndael differential uniformity)."""
    return 4


def _resolve_product_factors(
    metrics: dict[str, Any],
    product_group_factors: ProductGroupFactors | None,
) -> ProductGroupFactors | None:
    if product_group_factors is not None:
        return (int(product_group_factors[0]), int(product_group_factors[1]), int(product_group_factors[2]))
    raw = metrics.get("product_group_factors")
    if raw is None:
        return None
    return (int(raw[0]), int(raw[1]), int(raw[2]))


def strength_rejection(
    metrics: dict[str, Any],
    *,
    num_unique_symbols: int,
    product_group_factors: ProductGroupFactors | None = None,
) -> str | None:
    """Return an error message when scoreable metrics fail the shared strength policy.

    Product-group branch wins whenever modular / character-sum keys are populated (including
    dual-path cubes such as ``512 = 8**3 = 2**9``). XOR branch applies only when those keys
    are absent and ``domain_consistency`` plus ``max_ddt_entry`` are present. Returns ``None``
    when no strength gate applies or the candidate meets the active limits.
    """
    modular = metrics.get("max_modular_ddt_entry")
    corr = metrics.get("max_character_sum_correlation")
    if modular is not None and corr is not None:
        factors = _resolve_product_factors(metrics, product_group_factors)
        if factors is None:
            edge = round(int(num_unique_symbols) ** (1.0 / 3.0))
            if edge >= 2 and edge**3 == int(num_unique_symbols):
                factors = (edge, edge, edge)
        if factors is None:
            return (
                "candidate has product-group metrics but factors are unknown; "
                "pass product_group_factors to evaluate strength"
            )
        max_modular, max_corr = product_group_acceptance_limits(factors)
        if float(modular) > max_modular or float(corr) > max_corr:
            return (
                "candidate fails product-group strength limits "
                f"(max_modular_ddt_entry={modular} limit<={max_modular}, "
                f"max_character_sum_correlation={corr} limit<={max_corr})"
            )
        return None

    max_ddt = metrics.get("max_ddt_entry")
    if metrics.get("domain_consistency") and max_ddt is not None:
        limit = xor_acceptance_limits()
        if int(max_ddt) > limit:
            return (
                "candidate fails XOR strength limits "
                f"(max_ddt_entry={max_ddt} limit<={limit})"
            )
        return None
    return None


def acceptance_summary(
    metrics: dict[str, Any],
    *,
    num_unique_symbols: int,
    product_group_factors: ProductGroupFactors | None = None,
) -> dict[str, Any]:
    """JSON-friendly acceptance report: ``accepted``, limits, observed peaks, optional rejection."""
    rejection = strength_rejection(
        metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    modular = metrics.get("max_modular_ddt_entry")
    corr = metrics.get("max_character_sum_correlation")
    max_ddt = metrics.get("max_ddt_entry")
    summary: dict[str, Any] = {
        "accepted": rejection is None
        and (modular is not None and corr is not None or (metrics.get("domain_consistency") and max_ddt is not None)),
        "rejection": rejection,
        "observed": {
            "max_modular_ddt_entry": modular,
            "max_character_sum_correlation": corr,
            "max_ddt_entry": max_ddt,
        },
        "limits": None,
        "branch": None,
    }
    if modular is not None and corr is not None:
        factors = _resolve_product_factors(metrics, product_group_factors)
        summary["branch"] = "product_group"
        if factors is not None:
            max_modular, max_corr = product_group_acceptance_limits(factors)
            summary["limits"] = {
                "max_modular_ddt_entry": max_modular,
                "max_character_sum_correlation": max_corr,
                "product_group_factors": factors,
            }
        return summary
    if metrics.get("domain_consistency") and max_ddt is not None:
        summary["branch"] = "xor"
        summary["limits"] = {"max_ddt_entry": xor_acceptance_limits()}
        return summary
    summary["accepted"] = False
    return summary
