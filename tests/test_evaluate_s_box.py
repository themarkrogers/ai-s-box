"""Assertion-based evaluation tests for known power-of-two S-boxes."""

from pathlib import Path

import pytest

from src.evaluate_s_box import evaluate_s_box
from src.utils import load_s_box_tsv

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"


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


def test_non_power_of_two_domain_skips_xor_metrics():
    """Research-target sizes (e.g. 125) must not invent XOR DDT / WHT scores."""
    # 5x5 table -> domain_size 25, not 2**3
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
