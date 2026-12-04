"""Unit tests for shared cryptographic acceptance helpers."""

from pathlib import Path

import pytest

from src.acceptance import (
    acceptance_summary,
    product_group_acceptance_limits,
    strength_rejection,
    xor_acceptance_limits,
)
from src.evaluate_s_box import evaluate_s_box
from src.mixed_targets import identity_mixed_table
from src.primary_targets import identity_cube_table
from src.utils import load_s_box_tsv

DATA = Path(__file__).resolve().parents[1] / "data"


def test_product_group_limits_for_cube_and_mixed():
    max_mod, max_corr = product_group_acceptance_limits((5, 5, 5))
    assert max_mod == 5
    assert max_corr == pytest.approx(3.0 / (125**0.5))
    max_mod, max_corr = product_group_acceptance_limits((5, 5, 7))
    assert max_mod == 7
    assert max_corr == pytest.approx(3.0 / (175**0.5))
    max_mod, max_corr = product_group_acceptance_limits((3, 3, 3))
    assert max_mod == 4
    assert max_corr == pytest.approx(3.0 / (27**0.5))


def test_xor_acceptance_limit_is_four():
    assert xor_acceptance_limits() == 4


def test_identity_cube_fails_strength():
    table = identity_cube_table(5)
    metrics = evaluate_s_box(table, 3, 3, 125)
    message = strength_rejection(metrics, num_unique_symbols=125)
    assert message is not None
    assert "product-group strength" in message
    summary = acceptance_summary(metrics, num_unique_symbols=125)
    assert summary["accepted"] is False
    assert summary["branch"] == "product_group"
    assert summary["limits"]["max_modular_ddt_entry"] == 5


def test_identity_mixed_fails_strength():
    factors = (5, 5, 7)
    table = identity_mixed_table(factors)
    metrics = evaluate_s_box(
        table,
        3,
        3,
        175,
        product_group_factors=factors,
    )
    message = strength_rejection(
        metrics,
        num_unique_symbols=175,
        product_group_factors=factors,
    )
    assert message is not None
    assert strength_rejection(metrics, num_unique_symbols=175) is not None


def test_rijndael_forward_passes_xor_acceptance():
    table = load_s_box_tsv(DATA / "rijndael-forward.tsv")
    metrics = evaluate_s_box(table, 8, 8, 256)
    assert metrics["max_modular_ddt_entry"] is None
    assert metrics["max_ddt_entry"] == 4
    assert strength_rejection(metrics, num_unique_symbols=256) is None
    summary = acceptance_summary(metrics, num_unique_symbols=256)
    assert summary["accepted"] is True
    assert summary["branch"] == "xor"
    assert summary["limits"]["max_ddt_entry"] == 4
