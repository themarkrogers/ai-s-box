"""Assertion-based evaluation tests for known power-of-two S-boxes."""

from pathlib import Path

import pytest

from src.evaluate_s_box import PRODUCT_GROUP_EMBEDDING, evaluate_s_box
from src.utils import load_s_box_tsv

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"

# Fixed permutation of (Z/3Z)**3 used as a non-identity product-group fixture.
_N3_PERMUTATION = [
    3,
    14,
    10,
    17,
    5,
    0,
    7,
    21,
    19,
    18,
    23,
    25,
    4,
    2,
    22,
    6,
    11,
    20,
    9,
    26,
    15,
    16,
    8,
    1,
    13,
    24,
    12,
]


def _hex_table_from_values(values: list[int], columns: int) -> list[list[str]]:
    rows: list[list[str]] = []
    for start in range(0, len(values), columns):
        chunk = values[start : start + columns]
        rows.append([f"{value:02x}" for value in chunk])
    return rows


def test_evaluate_s_box_with_rijndael_forward():
    """AES / Rijndael forward S-box: differential uniformity 4, consistent 8->8 domain."""
    aes_s_box = load_s_box_tsv(DATA_DIR / "rijndael-forward.tsv")
    metrics = evaluate_s_box(
        s_box=aes_s_box,
        num_input_length=8,
        num_output_length=8,
        num_unique_symbols=256,
        symbol_encoding="hex",
    )

    assert metrics["domain_size"] == 256
    assert metrics["expected_domain_size"] == 256
    assert metrics["domain_consistency"] is True
    assert metrics["range_consistency"] is True
    assert metrics["max_ddt_entry"] == 4
    assert metrics["max_linear_correlation"] is not None
    assert metrics["is_bent"] is False
    # 256 is not a perfect cube, so product-group metrics stay inactive.
    assert metrics["cube_edge"] is None
    assert metrics["product_group_factors"] is None
    assert metrics["product_group_embedding"] is None
    assert metrics["max_modular_ddt_entry"] is None
    assert metrics["max_character_sum_correlation"] is None


def test_evaluate_s_box_with_des_binary_encoding():
    """DES-style binary tokens need encoding='binary' (hex-before-binary would misread them)."""
    des_s_box = load_s_box_tsv(DATA_DIR / "des-forward.tsv")
    metrics = evaluate_s_box(
        s_box=des_s_box,
        num_input_length=6,
        num_output_length=4,
        num_unique_symbols=16,
        symbol_encoding="binary",
    )

    assert metrics["domain_size"] == 64
    assert metrics["domain_consistency"] is True
    assert metrics["range_consistency"] is True
    assert metrics["max_ddt_entry"] is not None
    assert metrics["max_ddt_entry"] > 0
    assert metrics["cube_edge"] is None
    assert metrics["max_modular_ddt_entry"] is None


def test_non_power_of_two_domain_skips_xor_metrics():
    """Non-cube research-adjacent sizes must not invent XOR or product-group scores."""
    # 5x5 table -> domain_size 25, not 2**3 and not a perfect cube
    toy = [[f"{i:02x}" for i in range(j * 5, j * 5 + 5)] for j in range(5)]
    metrics = evaluate_s_box(
        s_box=toy,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=125,
    )

    assert metrics["domain_size"] == 25
    assert metrics["domain_consistency"] is False
    assert metrics["max_ddt_entry"] is None
    assert metrics["max_linear_correlation"] is None
    assert metrics["cube_edge"] is None
    assert metrics["product_group_factors"] is None
    assert metrics["max_modular_ddt_entry"] is None
    assert metrics["max_character_sum_correlation"] is None


def test_des_auto_encoding_misparses_binary_tokens():
    """Documented pitfall: auto (hex-first) turns '0010' into 16 and overflows DDT."""
    des_s_box = load_s_box_tsv(DATA_DIR / "des-forward.tsv")
    with pytest.raises(IndexError):
        evaluate_s_box(
            s_box=des_s_box,
            num_input_length=6,
            num_output_length=4,
            num_unique_symbols=16,
            symbol_encoding="auto",
        )


def test_product_group_identity_cube_n2():
    """Identity on (Z/2Z)**3: modular DDT peaks at domain size; character sum peak is 1.0."""
    identity = _hex_table_from_values(list(range(8)), columns=4)
    metrics = evaluate_s_box(
        s_box=identity,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=8,
        symbol_encoding="hex",
    )

    assert metrics["domain_size"] == 8
    assert metrics["domain_consistency"] is True
    assert metrics["max_ddt_entry"] is not None  # also 2**3, XOR path applies
    assert metrics["cube_edge"] == 2
    assert metrics["product_group_factors"] == (2, 2, 2)
    assert metrics["product_group_embedding"] == PRODUCT_GROUP_EMBEDDING
    assert metrics["max_modular_ddt_entry"] == 8
    assert metrics["max_character_sum_correlation"] == pytest.approx(1.0)


def test_product_group_research_size_n5_identity():
    """Cubigma-default alphabet size 125: XOR skipped; product-group metrics populated."""
    identity = _hex_table_from_values(list(range(125)), columns=25)
    metrics = evaluate_s_box(
        s_box=identity,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=125,
        symbol_encoding="hex",
    )

    assert metrics["domain_size"] == 125
    assert metrics["domain_consistency"] is False
    assert metrics["max_ddt_entry"] is None
    assert metrics["max_linear_correlation"] is None
    assert metrics["cube_edge"] == 5
    assert metrics["product_group_factors"] == (5, 5, 5)
    assert metrics["product_group_embedding"] == PRODUCT_GROUP_EMBEDDING
    assert metrics["max_modular_ddt_entry"] == 125
    assert metrics["max_character_sum_correlation"] == pytest.approx(1.0)


def test_product_group_non_identity_permutation_n3():
    """Fixed perm on n=3: product-group scores are finite and below the identity worst case."""
    table = _hex_table_from_values(_N3_PERMUTATION, columns=3)
    metrics = evaluate_s_box(
        s_box=table,
        num_input_length=5,
        num_output_length=5,
        num_unique_symbols=27,
        symbol_encoding="hex",
    )

    assert metrics["domain_size"] == 27
    assert metrics["domain_consistency"] is False
    assert metrics["max_ddt_entry"] is None
    assert metrics["cube_edge"] == 3
    assert metrics["product_group_factors"] == (3, 3, 3)
    assert metrics["product_group_embedding"] == PRODUCT_GROUP_EMBEDDING
    assert metrics["max_modular_ddt_entry"] == 5
    assert metrics["max_character_sum_correlation"] == pytest.approx(0.5091750772173156)


def test_mixed_product_without_factors_skips_product_group():
    """Domain 150 is not a cube and not 2**k; without explicit factors, skip product-group."""
    identity = _hex_table_from_values(list(range(150)), columns=30)
    metrics = evaluate_s_box(
        s_box=identity,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=150,
        symbol_encoding="hex",
    )

    assert metrics["domain_size"] == 150
    assert metrics["max_ddt_entry"] is None
    assert metrics["max_linear_correlation"] is None
    assert metrics["cube_edge"] is None
    assert metrics["product_group_factors"] is None
    assert metrics["max_modular_ddt_entry"] is None
    assert metrics["max_character_sum_correlation"] is None


def test_mixed_product_5x5x6_identity_with_explicit_factors():
    """Bonus 5x5x6 identity: product-group metrics populated; XOR stays None; cube_edge None."""
    identity = _hex_table_from_values(list(range(150)), columns=30)
    metrics = evaluate_s_box(
        s_box=identity,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=150,
        symbol_encoding="hex",
        product_group_factors=(5, 5, 6),
    )

    assert metrics["domain_size"] == 150
    assert metrics["domain_consistency"] is False
    assert metrics["max_ddt_entry"] is None
    assert metrics["max_linear_correlation"] is None
    assert metrics["cube_edge"] is None
    assert metrics["product_group_factors"] == (5, 5, 6)
    assert metrics["product_group_embedding"] == PRODUCT_GROUP_EMBEDDING
    assert metrics["max_modular_ddt_entry"] == 150
    assert metrics["max_character_sum_correlation"] == pytest.approx(1.0)


def test_explicit_equal_factors_still_set_cube_edge():
    """Passing (n,n,n) explicitly keeps cube_edge = n for equal-edge compatibility."""
    identity = _hex_table_from_values(list(range(27)), columns=9)
    metrics = evaluate_s_box(
        s_box=identity,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=27,
        symbol_encoding="hex",
        product_group_factors=(3, 3, 3),
    )

    assert metrics["cube_edge"] == 3
    assert metrics["product_group_factors"] == (3, 3, 3)
    assert metrics["max_modular_ddt_entry"] == 27
