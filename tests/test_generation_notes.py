"""Tests for the JSON Lines cross-run generation notes file."""

from pathlib import Path

from src.generation_notes import append_attempt, load_attempts
from src.utils import AttemptOutcome, GenerationAttempt, GenerationTarget

CUBE_5 = GenerationTarget(3, 3, 125)
MIXED_557 = GenerationTarget(3, 3, 175, (5, 5, 7))


def _attempt(
    target: GenerationTarget,
    outcome: AttemptOutcome = "parse_error",
    code: str = "s_box = []",
) -> GenerationAttempt:
    return GenerationAttempt(
        target=target,
        model_id="mistral",
        timestamp="2026-01-01T00:00:00+00:00",
        outcome=outcome,
        message=None if outcome == "accepted" else "boom",
        code=code,
    )


def test_append_then_load_round_trips(tmp_path: Path):
    notes = tmp_path / "nested" / "notes.jsonl"
    first = _attempt(CUBE_5, code="s_box = first")
    second = _attempt(CUBE_5, outcome="rejected", code="s_box = second")
    append_attempt(notes, first)
    append_attempt(notes, second)

    assert len(notes.read_text(encoding="utf-8").splitlines()) == 2
    attempts, skipped = load_attempts(notes, target=CUBE_5)
    assert attempts == [first, second]
    assert skipped == 0


def test_load_filters_by_target(tmp_path: Path):
    notes = tmp_path / "notes.jsonl"
    cube = _attempt(CUBE_5)
    mixed = _attempt(MIXED_557)
    append_attempt(notes, cube)
    append_attempt(notes, mixed)

    assert load_attempts(notes, target=CUBE_5) == ([cube], 0)
    assert load_attempts(notes, target=MIXED_557) == ([mixed], 0)
    assert load_attempts(notes, target=GenerationTarget(3, 3, 343)) == ([], 0)


def test_load_missing_file_is_empty(tmp_path: Path):
    assert load_attempts(tmp_path / "absent.jsonl", target=CUBE_5) == ([], 0)


def test_load_skips_malformed_lines(tmp_path: Path):
    notes = tmp_path / "notes.jsonl"
    good = _attempt(CUBE_5)
    append_attempt(notes, good)
    with notes.open("a", encoding="utf-8") as handle:
        handle.write("{not json\n")
        handle.write('{"outcome": "accepted"}\n')
        handle.write('{"outcome": "exploded", "input_length": 3}\n')
        handle.write("[1, 2, 3]\n")
        handle.write("\n")
    append_attempt(notes, good)

    attempts, skipped = load_attempts(notes, target=CUBE_5)
    assert attempts == [good, good]
    assert skipped == 4
