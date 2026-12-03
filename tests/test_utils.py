"""Tests for prompt path resolution and LLM output parsing."""

from pathlib import Path

import pytest

from src.utils import create_system_prompt, load_s_box_tsv, parse_s_box_from_llm_output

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


def test_parse_s_box_from_assignment():
    code = 's_box = [["00", "01"], ["02", "03"]]'
    assert parse_s_box_from_llm_output(code) == [["00", "01"], ["02", "03"]]


def test_parse_s_box_from_markdown_fence():
    text = '```python\ns_box = [["a", "b"], ["c", "d"]]\n```'
    assert parse_s_box_from_llm_output(text) == [["a", "b"], ["c", "d"]]


def test_parse_s_box_rejects_empty():
    with pytest.raises(ValueError, match="Empty"):
        parse_s_box_from_llm_output("   ")
