"""CLI generate-and-save path for single-target mode (offline / raw-response)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from src.evaluate_s_box import evaluate_s_box
from src.mixed_targets import identity_mixed_table
from src.primary_targets import identity_cube_table
from src.utils import load_s_box_tsv

REPO_ROOT = Path(__file__).resolve().parents[1]
AGENT_PATH = REPO_ROOT / "src" / "agent-s-box.py"


def _load_agent_module():
    spec = importlib.util.spec_from_file_location("agent_s_box_cli", AGENT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_single_target_save_tsv_from_raw_response_rejects_weak_identity(tmp_path: Path, capsys):
    agent = _load_agent_module()
    table = identity_cube_table(5)
    raw_path = tmp_path / "response.txt"
    raw_path.write_text(f"s_box = {table!r}\n", encoding="utf-8")
    out_path = tmp_path / "first-5x5x5.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "125",
        ]
    )
    assert exit_code == 1
    assert out_path.is_file()

    reloaded = load_s_box_tsv(out_path)
    flat = [cell for row in reloaded for cell in row]
    assert len(flat) == 125
    assert reloaded == table

    metrics = evaluate_s_box(
        s_box=reloaded,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=125,
    )
    assert metrics["product_group_factors"] == (5, 5, 5)
    assert metrics["cube_edge"] == 5
    assert metrics["max_modular_ddt_entry"] is not None
    assert metrics["max_character_sum_correlation"] is not None
    assert metrics["max_ddt_entry"] is None
    assert metrics["max_linear_correlation"] is None
    err = capsys.readouterr().err
    assert "product-group strength" in err


def test_raw_response_exec_uses_prompt_bindings(tmp_path: Path):
    agent = _load_agent_module()
    raw_path = tmp_path / "procedural.txt"
    raw_path.write_text(
        "s_box = [[format(i, '02x') for i in range(j, j + 5)] for j in range(0, number_of_possible_symbols, 5)]\n",
        encoding="utf-8",
    )
    out_path = tmp_path / "bound-5x5x5.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "125",
        ]
    )
    # Identity-class sequential table is scoreable but fails strength; TSV still saved.
    assert exit_code == 1
    assert out_path.is_file()
    reloaded = load_s_box_tsv(out_path)
    flat = [cell for row in reloaded for cell in row]
    assert len(flat) == 125


def test_parse_failure_does_not_write_tsv(tmp_path: Path):
    agent = _load_agent_module()
    raw_path = tmp_path / "bad.txt"
    raw_path.write_text("not a valid s_box assignment\n", encoding="utf-8")
    out_path = tmp_path / "should-not-exist.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
        ]
    )
    assert exit_code == 1
    assert not out_path.exists()


def test_undersized_raw_response_saves_tsv_then_rejects(tmp_path: Path):
    agent = _load_agent_module()
    raw_path = tmp_path / "undersized.txt"
    raw_path.write_text(
        's_box = [["01", "02", "01", "02", "01"], '
        '["02", "01", "02", "01", "02"], '
        '["01", "02", "01", "02", "01"], '
        '["02", "01", "02", "01", "02"], '
        '["01", "02", "01", "02", "01"], '
        '["02", "01", "02", "01", "02"]]\n',
        encoding="utf-8",
    )
    out_path = tmp_path / "undersized.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "125",
        ]
    )
    assert exit_code == 1
    assert out_path.is_file()
    reloaded = load_s_box_tsv(out_path)
    assert len([cell for row in reloaded for cell in row]) == 30


def test_unscoreable_full_size_raw_response_saves_tsv_then_rejects(tmp_path: Path):
    """Size matches 125 but outputs are out of range, so product-group keys stay None."""
    agent = _load_agent_module()
    table = [["ff"] * 25 for _ in range(5)]
    raw_path = tmp_path / "out-of-range.txt"
    raw_path.write_text(f"s_box = {table!r}\n", encoding="utf-8")
    out_path = tmp_path / "out-of-range.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "125",
        ]
    )
    assert exit_code == 1
    assert out_path.is_file()
    assert load_s_box_tsv(out_path) == table


def test_single_target_mixed_factors_rejects_weak_identity_5x5x7(tmp_path: Path, capsys):
    agent = _load_agent_module()
    factors = (5, 5, 7)
    table = identity_mixed_table(factors)
    raw_path = tmp_path / "response-5x5x7.txt"
    raw_path.write_text(f"s_box = {table!r}\n", encoding="utf-8")
    out_path = tmp_path / "first-5x5x7.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "175",
            "--mixed-factors",
            "5x5x7",
        ]
    )
    assert exit_code == 1
    assert out_path.is_file()
    reloaded = load_s_box_tsv(out_path)
    assert reloaded == table

    metrics = evaluate_s_box(
        s_box=reloaded,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=175,
        product_group_factors=factors,
    )
    assert metrics["product_group_factors"] == (5, 5, 7)
    assert metrics["cube_edge"] is None
    assert metrics["max_modular_ddt_entry"] is not None
    assert metrics["max_character_sum_correlation"] is not None
    assert metrics["max_ddt_entry"] is None
    assert "product-group strength" in capsys.readouterr().err


def test_single_target_rijndael_raw_response_accepted(tmp_path: Path):
    agent = _load_agent_module()
    table = load_s_box_tsv(REPO_ROOT / "data" / "rijndael-forward.tsv")
    raw_path = tmp_path / "rijndael.txt"
    raw_path.write_text(f"s_box = {table!r}\n", encoding="utf-8")

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--input-length",
            "8",
            "--output-length",
            "8",
            "--num-unique-symbols",
            "256",
        ]
    )
    assert exit_code == 0


def test_single_target_mixed_factors_undersized_saves_then_rejects(tmp_path: Path):
    agent = _load_agent_module()
    raw_path = tmp_path / "undersized-mixed.txt"
    raw_path.write_text('s_box = [["00", "01", "02"], ["03", "04", "05"], ["06", "07", "08"]]\n', encoding="utf-8")
    out_path = tmp_path / "undersized-5x5x7.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "175",
            "--mixed-factors",
            "5x5x7",
        ]
    )
    assert exit_code == 1
    assert out_path.is_file()
    reloaded = load_s_box_tsv(out_path)
    assert len([cell for row in reloaded for cell in row]) == 9


def test_single_target_non_cube_without_factors_fails_scoreability(tmp_path: Path, capsys):
    agent = _load_agent_module()
    table = identity_mixed_table((5, 5, 7))
    raw_path = tmp_path / "no-factors.txt"
    raw_path.write_text(f"s_box = {table!r}\n", encoding="utf-8")
    out_path = tmp_path / "no-factors-5x5x7.tsv"

    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--save-tsv",
            str(out_path),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "175",
        ]
    )
    assert exit_code == 1
    assert out_path.is_file()
    err = capsys.readouterr().err
    assert "power-of-two alphabet" in err


def test_single_target_mixed_factors_rejects_symbol_mismatch(tmp_path: Path, capsys):
    agent = _load_agent_module()
    raw_path = tmp_path / "unused.txt"
    raw_path.write_text("s_box = []\n", encoding="utf-8")
    exit_code = agent.main(
        [
            "--raw-response",
            str(raw_path),
            "--num-unique-symbols",
            "125",
            "--mixed-factors",
            "5x5x7",
        ]
    )
    assert exit_code == 2
    assert "does not match" in capsys.readouterr().err


def test_optimize_random_seed_archives_best_beating_identity(tmp_path: Path, capsys):
    agent = _load_agent_module()
    candidates = tmp_path / "candidates"
    out_path = tmp_path / "optimized-5x5x5.tsv"

    exit_code = agent.main(
        [
            "--seed-source",
            "random",
            "--optimize",
            "--search-budget",
            "40",
            "--rng-seed",
            "0",
            "--save-tsv",
            str(out_path),
            "--candidates-dir",
            str(candidates),
            "--input-length",
            "3",
            "--output-length",
            "3",
            "--num-unique-symbols",
            "125",
        ]
    )
    # Random hill-climb typically still fails acceptance; archive and TSV must exist.
    assert exit_code == 1
    assert out_path.is_file()
    archived = list(candidates.glob("*.tsv"))
    assert len(archived) == 1
    record_path = archived[0].with_suffix(".json")
    assert record_path.is_file()
    record = __import__("json").loads(record_path.read_text(encoding="utf-8"))
    assert record["seed_source"] == "random"
    assert record["metrics"]["max_modular_ddt_entry"] < 125
    assert record["metrics"]["max_character_sum_correlation"] < 1.0
    out = capsys.readouterr()
    assert "local_search:" in out.out
    assert "fitness:" in out.out


def test_notes_rejected_with_sweep_modes(tmp_path: Path, capsys):
    agent = _load_agent_module()
    notes = str(tmp_path / "notes.jsonl")
    for sweep_flag in ("--primary-targets", "--bonus-mixed"):
        assert agent.main([sweep_flag, "--notes", notes]) == 2
        assert "--notes applies to single-target mode only" in capsys.readouterr().err


def test_notes_ignored_for_raw_response(tmp_path: Path, capsys):
    agent = _load_agent_module()
    raw_path = tmp_path / "response.txt"
    raw_path.write_text(f"s_box = {identity_cube_table(5)!r}\n", encoding="utf-8")
    notes = tmp_path / "notes.jsonl"

    exit_code = agent.main(["--raw-response", str(raw_path), "--notes", str(notes)])
    assert exit_code == 1
    assert "--notes not used" in capsys.readouterr().err
    assert not notes.exists()


def test_second_run_loads_notes_into_first_prompt(tmp_path: Path, monkeypatch, capsys):
    import src.utils as utils_mod

    agent = _load_agent_module()
    notes = tmp_path / "logs" / "5x5x5-notes.jsonl"
    seen_prompts: list[str] = []
    replies = [
        "s_box = build_from_marker_run_one()",
        f"s_box = {identity_cube_table(5)!r}",
    ]

    def fake_llm(*, system_prompt, user_prompt, model):
        del system_prompt, model
        seen_prompts.append(user_prompt)
        return replies.pop(0)

    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", fake_llm)
    base_args = ["--num-unique-symbols", "125", "--attempts", "1", "--notes", str(notes)]

    assert agent.main(base_args) == 1
    first = capsys.readouterr()
    assert "error: no usable S-box after 1 attempt(s) (parse_error=1)" in first.err
    assert len(notes.read_text(encoding="utf-8").splitlines()) == 1

    assert agent.main(base_args) == 1  # weak identity still fails strength
    second = capsys.readouterr()
    assert "loaded 1 prior attempt(s)" in second.err
    assert "build_from_marker_run_one" in seen_prompts[1]
    assert '"rejected": 1' in second.out
    assert len(notes.read_text(encoding="utf-8").splitlines()) == 2

    # A different target sharing the notes file loads none of the 5x5x5 entries.
    replies.append(f"s_box = {identity_mixed_table((5, 5, 7))!r}")
    agent.main(["--num-unique-symbols", "175", "--mixed-factors", "5x5x7", "--attempts", "1", "--notes", str(notes)])
    assert "loaded 0 prior attempt(s)" in capsys.readouterr().err


def test_optimize_identity_seed_without_llm(tmp_path: Path):
    agent = _load_agent_module()
    exit_code = agent.main(
        [
            "--seed-source",
            "identity",
            "--optimize",
            "--search-budget",
            "40",
            "--rng-seed",
            "1",
            "--num-unique-symbols",
            "125",
        ]
    )
    assert exit_code == 1
