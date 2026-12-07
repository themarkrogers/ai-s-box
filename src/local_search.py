"""In-repo local search over S-box tables using shared product-group fitness.

The LLM (or a random / identity seed) proposes a starting table; this module mutates
outputs under ``evaluate_s_box`` scores. Search loops stay in trusted repository code --
not inside model-generated ``exec`` builders. Acceptance cutoffs remain in ``acceptance``.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Literal

from src.acceptance import acceptance_summary
from src.evaluate_s_box import coords_to_index, evaluate_s_box, index_to_coords
from src.primary_targets import hex_table_from_values
from src.ranking import fitness_from_metrics

SeedSource = Literal["llm", "random", "identity"]


@dataclass(frozen=True)
class LocalSearchResult:
    """Best table found under the search budget, with ranking and acceptance metadata."""

    table: list[list[str]]
    values: tuple[int, ...]
    metrics: dict[str, Any]
    fitness: float
    accepted: bool
    steps_used: int
    improvements: int
    seed_source: SeedSource


def flatten_table_values(table: list[list[str]]) -> list[int]:
    """Parse hex (or decimal) cell tokens into flat integer outputs."""
    values: list[int] = []
    for row in table:
        for cell in row:
            text = str(cell).strip().lower()
            if text.startswith("0x"):
                values.append(int(text, 16))
            else:
                try:
                    values.append(int(text, 16))
                except ValueError:
                    values.append(int(text, 10))
    return values


def table_from_values(values: list[int], *, columns: int) -> list[list[str]]:
    """Rebuild a hex ``list[list[str]]`` with the given row width."""
    return hex_table_from_values(values, columns)


def random_permutation_values(domain_size: int, rng: random.Random) -> list[int]:
    """Uniform random permutation of ``0 .. domain_size - 1``."""
    values = list(range(domain_size))
    rng.shuffle(values)
    return values


def _score_values(
    values: list[int],
    *,
    columns: int,
    num_input_length: int,
    num_output_length: int,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None,
) -> tuple[list[list[str]], dict[str, Any], float, bool]:
    table = table_from_values(values, columns=columns)
    metrics = evaluate_s_box(
        s_box=table,
        num_input_length=num_input_length,
        num_output_length=num_output_length,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    fitness, _ = fitness_from_metrics(
        metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    accepted = bool(
        acceptance_summary(
            metrics,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        )["accepted"]
    )
    return table, metrics, fitness, accepted


def _swap_mutation(values: list[int], rng: random.Random) -> list[int]:
    if len(values) < 2:
        return list(values)
    i, j = rng.sample(range(len(values)), 2)
    mutated = list(values)
    mutated[i], mutated[j] = mutated[j], mutated[i]
    return mutated


def _coordinate_permute_mutation(
    values: list[int],
    factors: tuple[int, int, int],
    rng: random.Random,
) -> list[int]:
    """Compose the map with a random permutation of the three product coordinates."""
    order = [0, 1, 2]
    rng.shuffle(order)
    if order == [0, 1, 2]:
        # Ensure a non-identity axis shuffle when possible.
        order = [1, 0, 2]
    mutated = [0] * len(values)
    for x, y in enumerate(values):
        coords = index_to_coords(y, factors)
        remapped = (coords[order[0]], coords[order[1]], coords[order[2]])
        # Remapped tuple may not be a valid (a,b,c) indexing if factors differ and axes
        # are unequal; only apply when all edges match the permuted positions' ranges.
        a, b, c = factors
        edges = (a, b, c)
        new_edges = (edges[order[0]], edges[order[1]], edges[order[2]])
        if new_edges != factors:
            # Unequal mixed products: fall back to a swap so the move stays in-domain.
            return _swap_mutation(values, rng)
        mutated[x] = coords_to_index(remapped, factors)
    return mutated


def hill_climb_s_box(
    seed: list[list[str]] | list[int],
    *,
    num_input_length: int,
    num_output_length: int,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None = None,
    max_steps: int = 200,
    columns: int | None = None,
    seed_source: SeedSource = "llm",
    rng: random.Random | None = None,
) -> LocalSearchResult:
    """Hill-climb from ``seed`` with swap (and equal-edge coordinate) mutations.

    Stops early when shared acceptance succeeds, otherwise returns the best-so-far table
    after ``max_steps`` improving-or-tried mutations.
    """
    if max_steps < 0:
        raise ValueError(f"max_steps must be >= 0; got {max_steps}")
    rng = rng or random.Random()

    if seed and isinstance(seed[0], list):
        table_seed = seed  # type: ignore[assignment]
        values = flatten_table_values(table_seed)  # type: ignore[arg-type]
        cols = columns if columns is not None else len(table_seed[0])  # type: ignore[index]
    else:
        values = [int(v) for v in seed]  # type: ignore[union-attr]
        if columns is None:
            raise ValueError("columns is required when seed is a flat value list")
        cols = columns

    if len(values) != num_unique_symbols:
        raise ValueError(f"seed flattened size {len(values)} does not match num_unique_symbols={num_unique_symbols}")

    table, metrics, fitness, accepted = _score_values(
        values,
        columns=cols,
        num_input_length=num_input_length,
        num_output_length=num_output_length,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    best_values = list(values)
    best_table = table
    best_metrics = metrics
    best_fitness = fitness
    best_accepted = accepted
    improvements = 0

    if best_accepted or max_steps == 0:
        return LocalSearchResult(
            table=best_table,
            values=tuple(best_values),
            metrics=best_metrics,
            fitness=best_fitness,
            accepted=best_accepted,
            steps_used=0,
            improvements=0,
            seed_source=seed_source,
        )

    equal_edge = (
        product_group_factors is not None
        and product_group_factors[0] == product_group_factors[1] == product_group_factors[2]
    )
    # Infer equal-edge factors from a perfect cube when not provided.
    factors_for_coord = product_group_factors
    if factors_for_coord is None:
        edge = round(num_unique_symbols ** (1.0 / 3.0))
        if edge >= 2 and edge**3 == num_unique_symbols:
            factors_for_coord = (edge, edge, edge)
            equal_edge = True

    steps_used = 0
    for step in range(1, max_steps + 1):
        steps_used = step
        if equal_edge and factors_for_coord is not None and rng.random() < 0.15:
            candidate_values = _coordinate_permute_mutation(best_values, factors_for_coord, rng)
        else:
            candidate_values = _swap_mutation(best_values, rng)

        _table, cand_metrics, cand_fitness, cand_accepted = _score_values(
            candidate_values,
            columns=cols,
            num_input_length=num_input_length,
            num_output_length=num_output_length,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        )
        if cand_fitness > best_fitness or cand_accepted:
            best_values = candidate_values
            best_table = _table
            best_metrics = cand_metrics
            best_fitness = cand_fitness
            best_accepted = cand_accepted
            improvements += 1
            if best_accepted:
                break

    return LocalSearchResult(
        table=best_table,
        values=tuple(best_values),
        metrics=best_metrics,
        fitness=best_fitness,
        accepted=best_accepted,
        steps_used=steps_used,
        improvements=improvements,
        seed_source=seed_source,
    )


def run_record_from_result(
    result: LocalSearchResult,
    *,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None,
    model_id: str | None,
    search_budget: int,
    tsv_path: str | None = None,
) -> dict[str, Any]:
    """JSON-friendly experiment record for CLI / notebook archives."""
    summary = acceptance_summary(
        result.metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    if product_group_factors is not None:
        factors_payload: list[int] | Any = list(product_group_factors)
    else:
        factors_payload = result.metrics.get("product_group_factors")
    return {
        "product_group_factors": factors_payload,
        "cube_edge": result.metrics.get("cube_edge"),
        "model_id": model_id,
        "seed_source": result.seed_source,
        "search_budget": search_budget,
        "search_steps_used": result.steps_used,
        "improvements": result.improvements,
        "fitness": result.fitness,
        "metrics": result.metrics,
        "acceptance_summary": summary,
        "tsv_path": tsv_path,
    }
