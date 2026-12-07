"""Local search and shared ranking for product-group S-box candidates."""

from __future__ import annotations

import random

from src.evaluate_s_box import evaluate_s_box
from src.local_search import (
    flatten_table_values,
    hill_climb_s_box,
    random_permutation_values,
    table_from_values,
)
from src.primary_targets import identity_cube_table
from src.ranking import fitness_from_metrics, product_group_fitness


def test_identity_cube_has_worst_case_peaks():
    table = identity_cube_table(5)
    metrics = evaluate_s_box(table, 3, 3, 125)
    assert metrics["max_modular_ddt_entry"] == 125
    assert metrics["max_character_sum_correlation"] == 1.0
    fitness, passed = product_group_fitness(
        metrics,
        flat_size=125,
        num_unique_symbols=125,
    )
    assert passed is False
    assert fitness < 0.5


def test_hill_climb_from_random_seed_beats_identity():
    identity = identity_cube_table(5)
    identity_metrics = evaluate_s_box(identity, 3, 3, 125)
    identity_fitness, _ = fitness_from_metrics(identity_metrics, num_unique_symbols=125)

    rng = random.Random(0)
    seed = table_from_values(random_permutation_values(125, rng), columns=25)
    result = hill_climb_s_box(
        seed,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=125,
        product_group_factors=(5, 5, 5),
        max_steps=40,
        seed_source="random",
        rng=rng,
    )
    assert result.metrics["max_modular_ddt_entry"] < identity_metrics["max_modular_ddt_entry"]
    assert result.metrics["max_character_sum_correlation"] < 1.0
    assert result.fitness > identity_fitness
    assert len(flatten_table_values(result.table)) == 125


def test_hill_climb_max_steps_zero_returns_seed_scores():
    table = identity_cube_table(5)
    result = hill_climb_s_box(
        table,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=125,
        max_steps=0,
        seed_source="identity",
    )
    assert result.steps_used == 0
    assert result.metrics["max_modular_ddt_entry"] == 125
    assert result.accepted is False
