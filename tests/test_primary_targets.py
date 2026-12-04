"""Primary n**3 target mapping and multi-target evaluation reporting."""

import pytest

from src.evaluate_s_box import PRODUCT_GROUP_EMBEDDING
from src.primary_targets import (
    PRIMARY_CUBE_EDGES,
    PRIMARY_INPUT_LENGTH,
    PRIMARY_OUTPUT_LENGTH,
    domain_size_for_edge,
    evaluate_primary_targets,
    hex_table_from_values,
    identity_cube_table,
    prompt_params_for_edge,
    summarize_target_metrics,
)


def test_primary_cube_edges_cover_5_through_11():
    assert PRIMARY_CUBE_EDGES == tuple(range(5, 12))


def test_prompt_params_use_3_3_n_cubed_mapping():
    for cube_edge in PRIMARY_CUBE_EDGES:
        assert prompt_params_for_edge(cube_edge) == (
            PRIMARY_INPUT_LENGTH,
            PRIMARY_OUTPUT_LENGTH,
            cube_edge**3,
        )
        assert domain_size_for_edge(cube_edge) == cube_edge**3


def test_identity_cube_table_flattens_to_domain():
    table = identity_cube_table(5)
    flat = [cell for row in table for cell in row]
    assert len(flat) == 125
    assert flat[0] == "0"
    assert flat[-1] == format(124, "x")


def test_hex_table_supports_values_beyond_one_byte():
    table = hex_table_from_values([255, 256, 1330], columns=3)
    assert table == [["ff", "100", "532"]]


def test_summarize_target_metrics_preserves_none_xor_keys():
    metrics = {
        "domain_size": 125,
        "domain_consistency": False,
        "range_consistency": True,
        "max_ddt_entry": None,
        "max_linear_correlation": None,
        "is_bent": False,
        "cube_edge": 5,
        "product_group_embedding": PRODUCT_GROUP_EMBEDDING,
        "max_modular_ddt_entry": 125,
        "max_character_sum_correlation": 1.0,
    }
    row = summarize_target_metrics(5, metrics)
    assert row["max_ddt_entry"] is None
    assert row["max_linear_correlation"] is None
    assert row["max_modular_ddt_entry"] == 125
    assert row["evaluated_cube_edge"] == 5
    assert row["accepted"] is False
    assert row["acceptance_branch"] == "product_group"


def test_evaluate_primary_targets_identity_sweep_reports_product_group():
    report = evaluate_primary_targets(edges=PRIMARY_CUBE_EDGES)
    assert [row["cube_edge"] for row in report] == list(PRIMARY_CUBE_EDGES)
    for row in report:
        n = row["cube_edge"]
        assert row["num_unique_symbols"] == n**3
        assert row["domain_size"] == n**3
        assert row["evaluated_cube_edge"] == n
        assert row["product_group_embedding"] == PRODUCT_GROUP_EMBEDDING
        assert row["max_modular_ddt_entry"] == n**3
        assert row["max_character_sum_correlation"] == pytest.approx(1.0)
        # Prompt convention keeps input_length=3, so XOR path does not apply to these domains.
        assert row["max_ddt_entry"] is None
        assert row["max_linear_correlation"] is None
        assert row["accepted"] is False
        assert row["acceptance_branch"] == "product_group"


def test_evaluate_primary_targets_accepts_custom_tables():
    custom = {
        5: identity_cube_table(5),
        6: hex_table_from_values(list(range(216)), columns=12),
    }
    report = evaluate_primary_targets(tables_by_edge=custom, edges=(5, 6))
    assert len(report) == 2
    assert report[0]["max_modular_ddt_entry"] == 125
    assert report[1]["max_modular_ddt_entry"] == 216
