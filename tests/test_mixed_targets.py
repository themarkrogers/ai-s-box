"""Bonus mixed product mapping and evaluation reporting."""

import pytest

from src.evaluate_s_box import PRODUCT_GROUP_EMBEDDING
from src.mixed_targets import (
    BONUS_PRODUCT_FACTORS,
    DEFAULT_BONUS_FACTORS,
    evaluate_mixed_targets,
    format_factors,
    identity_mixed_table,
    parse_factors_arg,
    prompt_params_for_factors,
    summarize_mixed_metrics,
)
from src.primary_targets import PRIMARY_INPUT_LENGTH, PRIMARY_OUTPUT_LENGTH


def test_default_bonus_is_5x5x6():
    assert DEFAULT_BONUS_FACTORS == (5, 5, 6)
    assert DEFAULT_BONUS_FACTORS in BONUS_PRODUCT_FACTORS


def test_prompt_params_keep_3_3_and_product_domain():
    assert prompt_params_for_factors((5, 5, 6)) == (
        PRIMARY_INPUT_LENGTH,
        PRIMARY_OUTPUT_LENGTH,
        150,
    )


def test_identity_mixed_table_uses_a_rows_of_bc_columns():
    table = identity_mixed_table((5, 5, 6))
    assert len(table) == 5
    assert len(table[0]) == 30
    flat = [cell for row in table for cell in row]
    assert len(flat) == 150
    assert flat[0] == "0"
    assert flat[-1] == format(149, "x")


def test_parse_and_format_factors():
    assert parse_factors_arg("5x5x6") == (5, 5, 6)
    assert parse_factors_arg("5,5,8") == (5, 5, 8)
    assert format_factors((5, 6, 6)) == "5x6x6"
    with pytest.raises(ValueError):
        parse_factors_arg("5x5")


def test_summarize_mixed_metrics_preserves_none_xor_and_cube_edge():
    metrics = {
        "domain_size": 150,
        "domain_consistency": False,
        "range_consistency": True,
        "max_ddt_entry": None,
        "max_linear_correlation": None,
        "is_bent": False,
        "cube_edge": None,
        "product_group_factors": (5, 5, 6),
        "product_group_embedding": PRODUCT_GROUP_EMBEDDING,
        "max_modular_ddt_entry": 150,
        "max_character_sum_correlation": 1.0,
    }
    row = summarize_mixed_metrics((5, 5, 6), metrics)
    assert row["max_ddt_entry"] is None
    assert row["cube_edge"] is None
    assert row["evaluated_product_group_factors"] == (5, 5, 6)
    assert row["max_modular_ddt_entry"] == 150
    assert row["accepted"] is False
    assert row["acceptance_branch"] == "product_group"


def test_evaluate_mixed_targets_identity_default_bonus():
    report = evaluate_mixed_targets()
    assert len(report) == 1
    row = report[0]
    assert row["product_group_factors"] == (5, 5, 6)
    assert row["num_unique_symbols"] == 150
    assert row["domain_size"] == 150
    assert row["cube_edge"] is None
    assert row["evaluated_product_group_factors"] == (5, 5, 6)
    assert row["product_group_embedding"] == PRODUCT_GROUP_EMBEDDING
    assert row["max_modular_ddt_entry"] == 150
    assert row["max_character_sum_correlation"] == pytest.approx(1.0)
    assert row["max_ddt_entry"] is None
    assert row["max_linear_correlation"] is None
    assert row["candidate_rows"] == 5
    assert row["candidate_cols"] == 30
    assert row["accepted"] is False
    assert row["acceptance_branch"] == "product_group"


def test_evaluate_mixed_targets_accepts_custom_table():
    custom = {(5, 5, 8): identity_mixed_table((5, 5, 8))}
    report = evaluate_mixed_targets(tables_by_factors=custom, factor_list=((5, 5, 8),))
    assert len(report) == 1
    assert report[0]["max_modular_ddt_entry"] == 200
    assert report[0]["product_group_factors"] == (5, 5, 8)
