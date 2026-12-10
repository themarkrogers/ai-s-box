"""Tests for prompt path resolution and LLM output parsing."""

from pathlib import Path

import pytest

from src.evaluate_s_box import evaluate_s_box
from src.primary_targets import identity_cube_table
from src.utils import (
    create_system_prompt,
    create_user_prompt,
    load_s_box_tsv,
    parse_s_box_from_llm_output,
    save_s_box_tsv,
    scoreability_rejection,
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


def test_save_s_box_tsv_creates_missing_parent_dirs(tmp_path: Path):
    table = [["00", "01"], ["02", "03"]]
    path = tmp_path / "logs" / "nested" / "candidate.tsv"
    assert not path.parent.exists()
    save_s_box_tsv(path, table)
    assert load_s_box_tsv(path) == table


def test_scoreability_rejection_accepts_product_cube():
    table = identity_cube_table(5)
    metrics = evaluate_s_box(
        s_box=table,
        num_input_length=3,
        num_output_length=3,
        num_unique_symbols=125,
        product_group_factors=(5, 5, 5),
    )
    assert (
        scoreability_rejection(
            metrics,
            num_unique_symbols=125,
            product_group_factors=(5, 5, 5),
        )
        is None
    )


def test_scoreability_rejection_flags_missing_product_keys():
    metrics = {
        "domain_consistency": False,
        "max_ddt_entry": None,
        "max_modular_ddt_entry": None,
        "max_character_sum_correlation": None,
    }
    message = scoreability_rejection(
        metrics,
        num_unique_symbols=125,
        product_group_factors=(5, 5, 5),
    )
    assert message is not None
    assert "product-group" in message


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


def test_parse_s_box_exec_injects_prompt_bindings():
    code = """
rows = []
for i in range(0, number_of_possible_symbols, 2):
    rows.append([format(i, "02x"), format(i + 1, "02x")])
s_box = rows
"""
    table = parse_s_box_from_llm_output(
        code,
        input_length=2,
        output_length=2,
        num_unique_symbols=4,
    )
    assert table == [["00", "01"], ["02", "03"]]


def test_parse_s_box_exec_without_bindings_still_reports_name_error():
    code = """
s_box = [[format(i, "02x")] for i in range(number_of_possible_symbols)]
"""
    with pytest.raises(ValueError, match="number_of_possible_symbols"):
        parse_s_box_from_llm_output(code)


def test_prompts_discourage_unbound_prompt_label_names():
    system_prompt = create_system_prompt()
    user_prompt = create_user_prompt(3, 3, 125)
    assert "concrete numeric literals" in system_prompt
    assert "predefined Python names" in system_prompt
    assert "import it explicitly" in system_prompt
    assert "concrete numeric literals" in user_prompt
    assert "number_of_possible_symbols" in user_prompt


def test_system_prompt_discourages_decorative_timing_prints():
    system_prompt = create_system_prompt()
    assert "decorative timing" in system_prompt.lower() or "estimated runtimes" in system_prompt.lower()
    assert "includes print statements with the estimated time to finish" not in system_prompt


def test_cube_user_prompt_names_edge_and_layout():
    user_prompt = create_user_prompt(3, 3, 343)
    assert "cube edge 7" in user_prompt
    assert "7 rows of 49" in user_prompt
    assert "numpy.timedelta64" in user_prompt
    assert "max_modular_ddt_entry <= 7" in user_prompt
    assert "max_character_sum_correlation <=" in user_prompt


def test_product_user_prompt_includes_acceptance_limits():
    user_prompt = create_user_prompt(3, 3, 125)
    assert "max_modular_ddt_entry <= 5" in user_prompt
    assert "max_character_sum_correlation <=" in user_prompt


def test_xor_user_prompt_includes_ddt_limit():
    user_prompt = create_user_prompt(8, 8, 256)
    assert "max_ddt_entry <= 4" in user_prompt


def test_get_s_box_for_retries_when_strength_fails(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    strong = load_s_box_tsv(REPO_ROOT / "data" / "rijndael-forward.tsv")
    # Identity on 256 is size-valid but fails XOR strength; second reply is Rijndael.
    identity_bytes = [[f"{i:02x}" for i in range(j, j + 16)] for j in range(0, 256, 16)]
    replies = [
        f"s_box = {identity_bytes!r}",
        f"s_box = {strong!r}",
    ]

    def fake_llm(*, system_prompt, user_prompt, model):
        del system_prompt, user_prompt, model
        return replies.pop(0)

    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", fake_llm)
    table = utils_mod.get_s_box_for(8, 8, 256, attempts=3)
    assert table == strong


def test_get_s_box_for_raises_when_all_attempts_weak(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    identity_bytes = [[f"{i:02x}" for i in range(j, j + 16)] for j in range(0, 256, 16)]

    def fake_llm(*, system_prompt, user_prompt, model):
        del system_prompt, user_prompt, model
        return f"s_box = {identity_bytes!r}"

    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", fake_llm)
    with pytest.raises(ValueError, match="XOR strength"):
        utils_mod.get_s_box_for(8, 8, 256, attempts=2)


def test_generate_s_box_candidate_feeds_metrics_on_retry(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    strong = load_s_box_tsv(REPO_ROOT / "data" / "rijndael-forward.tsv")
    identity_bytes = [[f"{i:02x}" for i in range(j, j + 16)] for j in range(0, 256, 16)]
    replies = [
        f"s_box = {identity_bytes!r}",
        f"s_box = {strong!r}",
    ]
    seen_prompts: list[str] = []

    def fake_llm(*, system_prompt, user_prompt, model):
        del system_prompt, model
        seen_prompts.append(user_prompt)
        return replies.pop(0)

    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", fake_llm)
    result = utils_mod.generate_s_box_candidate(8, 8, 256, attempts=3)
    assert result.accepted is True
    assert result.table == strong
    assert result.attempts_used == 2
    assert "Previous candidate was rejected" in seen_prompts[1]
    assert "max_ddt_entry" in seen_prompts[1]


def test_generate_s_box_candidate_keeps_best_when_unaccepted(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    weak = identity_cube_table(5)
    replies = [f"s_box = {weak!r}", f"s_box = {weak!r}"]

    def fake_llm(*, system_prompt, user_prompt, model):
        del system_prompt, user_prompt, model
        return replies.pop(0)

    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", fake_llm)
    result = utils_mod.generate_s_box_candidate(
        3,
        3,
        125,
        enforce_size=False,
        attempts=2,
    )
    assert result.accepted is False
    assert result.table == weak
    assert result.metrics is not None
    assert result.metrics["max_modular_ddt_entry"] == 125
    assert "product-group strength" in (result.last_error or "")


def _scripted_llm(replies: list[object], seen_prompts: list[str]):
    """Fake LLM: return string replies in order; raise exception replies instead of returning."""

    def fake_llm(*, system_prompt, user_prompt, model):
        del system_prompt, model
        seen_prompts.append(user_prompt)
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    return fake_llm


def test_generate_s_box_candidate_llm_error_consumes_one_attempt(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    strong = load_s_box_tsv(REPO_ROOT / "data" / "rijndael-forward.tsv")
    seen_prompts: list[str] = []
    replies: list[object] = [ConnectionError("ollama unreachable"), f"s_box = {strong!r}"]
    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", _scripted_llm(replies, seen_prompts))

    result = utils_mod.generate_s_box_candidate(8, 8, 256, attempts=3)
    assert result.accepted is True
    assert result.attempts_used == 2
    assert [attempt.outcome for attempt in result.attempt_log] == ["llm_error", "accepted"]
    assert "ollama unreachable" in (result.attempt_log[0].message or "")
    assert result.attempt_log[0].code is None


def test_generate_s_box_candidate_history_carries_prior_code(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    weak = identity_cube_table(5)
    seen_prompts: list[str] = []
    replies: list[object] = [
        "def remainder(a, b):\n    return a % b\ns_box = remainder(7)  # marker-builder",
        f"s_box = {weak!r}",
        f"s_box = {weak!r}",
    ]
    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", _scripted_llm(replies, seen_prompts))

    result = utils_mod.generate_s_box_candidate(3, 3, 125, enforce_size=False, attempts=3)
    assert [attempt.outcome for attempt in result.attempt_log] == ["parse_error", "rejected", "rejected"]
    assert "marker-builder" not in seen_prompts[0]
    assert "marker-builder" in seen_prompts[1]
    assert "failed to parse" in seen_prompts[1]
    # Third prompt keeps the earlier failure and shows the scored attempt with peaks.
    assert "marker-builder" in seen_prompts[2]
    assert "Previous candidate was rejected" in seen_prompts[2]
    assert "Best-scoring attempts" in seen_prompts[2]
    assert "max_modular_ddt_entry=125" in seen_prompts[2]


def test_generate_s_box_candidate_prior_attempts_in_first_prompt(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    strong = load_s_box_tsv(REPO_ROOT / "data" / "rijndael-forward.tsv")
    prior = utils_mod.GenerationAttempt(
        target=utils_mod.GenerationTarget(8, 8, 256),
        model_id="earlier-model",
        timestamp="2026-01-01T00:00:00+00:00",
        outcome="parse_error",
        message="name 'gf_mul' is not defined",
        code="s_box = gf_mul(1, 2)  # prior-run-marker",
    )
    seen_prompts: list[str] = []
    replies: list[object] = [f"s_box = {strong!r}"]
    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", _scripted_llm(replies, seen_prompts))

    result = utils_mod.generate_s_box_candidate(8, 8, 256, attempts=1, prior_attempts=[prior])
    assert result.accepted is True
    assert "prior-run-marker" in seen_prompts[0]
    assert "gf_mul" in seen_prompts[0]
    assert len(result.attempt_log) == 1  # this run only, not prior notes


def test_generate_s_box_candidate_on_attempt_called_per_attempt(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    weak = identity_cube_table(5)
    seen_prompts: list[str] = []
    replies: list[object] = [RuntimeError("model error"), "not python", f"s_box = {weak!r}"]
    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", _scripted_llm(replies, seen_prompts))
    recorded: list = []

    result = utils_mod.generate_s_box_candidate(3, 3, 125, enforce_size=False, attempts=3, on_attempt=recorded.append)
    assert [attempt.outcome for attempt in recorded] == ["llm_error", "parse_error", "rejected"]
    assert tuple(recorded) == result.attempt_log
    assert recorded[2].observed is not None
    assert recorded[2].observed["max_modular_ddt_entry"] == 125
    assert recorded[2].fitness == result.fitness


def test_generate_s_box_candidate_summarizes_when_nothing_parses(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    seen_prompts: list[str] = []
    replies: list[object] = [ConnectionError("refused"), "not python", "still not python"]
    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", _scripted_llm(replies, seen_prompts))

    with pytest.raises(ValueError) as excinfo:
        utils_mod.generate_s_box_candidate(3, 3, 125, attempts=3)
    message = str(excinfo.value)
    assert "3 attempt(s)" in message
    assert "llm_error=1" in message
    assert "parse_error=2" in message
    assert "last error: Could not parse or execute LLM S-box output" in message


def test_generate_s_box_candidate_feedback_stays_bounded(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    target = utils_mod.GenerationTarget(3, 3, 125)
    huge_code = "s_box = " + repr(identity_cube_table(11))
    prior = [
        utils_mod.GenerationAttempt(
            target=target,
            model_id="m",
            timestamp="2026-01-01T00:00:00+00:00",
            outcome="rejected" if index % 2 else "parse_error",
            message=f"distinct failure {index} " + "x" * 2000,
            code=huge_code,
            observed={"max_modular_ddt_entry": 125, "max_character_sum_correlation": 1.0, "max_ddt_entry": None},
            fitness=float(index),
        )
        for index in range(200)
    ]
    seen_prompts: list[str] = []
    replies: list[object] = ["not python"]
    monkeypatch.setattr(utils_mod, "get_llm_response_for_prompt", _scripted_llm(replies, seen_prompts))

    with pytest.raises(ValueError):
        utils_mod.generate_s_box_candidate(3, 3, 125, attempts=1, prior_attempts=prior)
    base_prompt = create_user_prompt(3, 3, 125)
    assert len(seen_prompts[0]) <= len(base_prompt) + utils_mod._HISTORY_MAX_CHARS + 4
    assert "[truncated]" in seen_prompts[0]


def test_generation_attempt_round_trips_through_dict():
    from src.utils import GenerationAttempt, GenerationTarget

    attempt = GenerationAttempt(
        target=GenerationTarget(3, 3, 175, (5, 5, 7)),
        model_id="mistral",
        timestamp="2026-01-01T00:00:00+00:00",
        outcome="rejected",
        message="candidate fails product-group strength limits",
        code="s_box = []",
        observed={"max_modular_ddt_entry": 7, "max_character_sum_correlation": 0.5, "max_ddt_entry": None},
        fitness=0.5,
    )
    assert GenerationAttempt.from_dict(attempt.to_dict()) == attempt


def test_cube_user_prompt_mentions_construction_seed():
    user_prompt = create_user_prompt(3, 3, 125)
    assert "seed permutation" in user_prompt or "construction" in user_prompt
    assert "trusted repository" in user_prompt


def test_user_prompt_includes_optional_feedback():
    user_prompt = create_user_prompt(3, 3, 125, feedback="Revision note: lower modular DDT.")
    assert "Revision note: lower modular DDT." in user_prompt


def test_parse_s_box_exec_injects_numpy_array_helper():
    code = """
s_box = array([
    ["00", "01"],
    ["02", "03"],
], dtype=object)
"""
    assert parse_s_box_from_llm_output(code) == [["00", "01"], ["02", "03"]]


def test_parse_s_box_exec_accepts_numpy_module_alias():
    code = """
s_box = np.array([["a", "b"], ["c", "d"]], dtype=object)
"""
    assert parse_s_box_from_llm_output(code) == [["a", "b"], ["c", "d"]]


def test_parse_s_box_exec_range_accepts_numpy_float_edge():
    code = """
print("Estimated time to finish: 1250 ms")
# cbrt(8) yields an integral float; table is 2x2 so requested size is 4.
edge = np.cbrt(np.float64(8.0))
rows = []
for r in range(edge):
    rows.append([format(int(r * edge + c), "02x") for c in range(edge)])
s_box = rows
"""
    table = parse_s_box_from_llm_output(code, num_unique_symbols=4)
    assert table == [["00", "01"], ["02", "03"]]


def test_parse_s_box_exec_tolerates_broken_timedelta_timing_print():
    # Live mistral output for 343 often wraps unrelated array math in timedelta64.
    code = """
import numpy as np
s_box = [[0, 1], [2, 3]]
print(f"Estimated time to finish: {np.timedelta64(np.diff(np.cumsum(np.abs(s_box))))}")
s_box = [list(row) for row in s_box]
"""
    table = parse_s_box_from_llm_output(code, num_unique_symbols=4)
    assert table == [["0", "1"], ["2", "3"]]


def test_parse_s_box_exec_coerces_numeric_cells_to_hex_strings():
    code = """
s_box = [[10, 11], [12, 13]]
"""
    assert parse_s_box_from_llm_output(code, num_unique_symbols=4) == [["a", "b"], ["c", "d"]]


def test_parse_s_box_exec_times_out_runaway_builders(monkeypatch: pytest.MonkeyPatch):
    import src.utils as utils_mod

    monkeypatch.setattr(utils_mod, "_LLM_EXEC_TIMEOUT_S", 0.25)
    # Procedural assignment so the AST literal path cannot short-circuit before exec.
    code = """
import time
rows = []
time.sleep(5)
rows.append(["00", "01"])
rows.append(["02", "03"])
s_box = rows
"""
    with pytest.raises(ValueError, match="exec timeout"):
        parse_s_box_from_llm_output(code, num_unique_symbols=4)


def test_parse_s_box_rejects_size_mismatch_when_requested():
    code = 's_box = [["00", "01"], ["02", "03"]]'
    with pytest.raises(ValueError, match="flattened size 4.*num_unique_symbols=8"):
        parse_s_box_from_llm_output(code, num_unique_symbols=8)


def test_parse_s_box_enforce_size_false_returns_mismatched_table():
    code = 's_box = [["00", "01"], ["02", "03"]]'
    table = parse_s_box_from_llm_output(
        code,
        num_unique_symbols=8,
        enforce_size=False,
    )
    assert table == [["00", "01"], ["02", "03"]]


def test_parse_s_box_rejects_non_rectangular_when_size_requested():
    code = 's_box = [["00", "01"], ["02"]]'
    with pytest.raises(ValueError, match="rectangular"):
        parse_s_box_from_llm_output(code, num_unique_symbols=3)


def test_parse_s_box_ignores_intermediate_literal_list():
    code = """
[["junk", "row"]]
s_box = [[format(i, "02x") for i in range(j, j + 2)] for j in range(0, number_of_possible_symbols, 2)]
"""
    table = parse_s_box_from_llm_output(code, num_unique_symbols=4)
    assert table == [["00", "01"], ["02", "03"]]
