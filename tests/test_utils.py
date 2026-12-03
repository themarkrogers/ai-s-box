"""Tests for prompt path resolution and LLM output parsing."""

from pathlib import Path

import pytest

from src.primary_targets import identity_cube_table
from src.utils import (
    create_system_prompt,
    load_s_box_tsv,
    parse_s_box_from_llm_output,
    save_s_box_tsv,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_create_system_prompt_uses_on_disk_tsv_names():
    prompt = create_system_prompt()
    assert "number_of_characters_in_input: 8" in prompt
    assert "63" in prompt  # rijndael-forward content
    assert (REPO_ROOT / "data" / "rijndael-forward.tsv").exists()


def test_load_s_box_tsv_rijndael_shape():
    table = load_s_box_tsv(REPO_ROOT / "data" / "rijndael-forward.tsv")
    assert len(table) == 16
    assert len(table[0]) == 16


def test_save_s_box_tsv_round_trips_identity_cube(tmp_path: Path):
    table = identity_cube_table(5)
    path = tmp_path / "cube5.tsv"
    save_s_box_tsv(path, table)
    assert load_s_box_tsv(path) == table
    flat = [cell for row in load_s_box_tsv(path) for cell in row]
    assert len(flat) == 125


def test_save_s_box_tsv_rejects_empty_table(tmp_path: Path):
    with pytest.raises(ValueError, match="empty"):
        save_s_box_tsv(tmp_path / "empty.tsv", [])


def test_parse_s_box_from_assignment():
    code = 's_box = [["00", "01"], ["02", "03"]]'
    assert parse_s_box_from_llm_output(code) == [["00", "01"], ["02", "03"]]


def test_parse_s_box_from_markdown_fence():
    text = '```python\ns_box = [["a", "b"], ["c", "d"]]\n```'
    assert parse_s_box_from_llm_output(text) == [["a", "b"], ["c", "d"]]


def test_parse_s_box_rejects_empty():
    with pytest.raises(ValueError, match="Empty"):
        parse_s_box_from_llm_output("   ")
