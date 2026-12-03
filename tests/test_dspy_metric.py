"""Unit tests for the DSPy metric adapter (no LM calls)."""

from types import SimpleNamespace

from src.dspy_utils import s_box_dspy_metric
from src.utils import load_s_box_tsv
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def test_metric_scores_rijndael_demo():
    table = load_s_box_tsv(DATA / "rijndael-forward.tsv")
    pred = SimpleNamespace(answer=f"s_box = {table!r}")
    example = SimpleNamespace(question="8,8,256")
    score = s_box_dspy_metric(example, pred, trace=None)
    assert isinstance(score, float)
    assert score > 0.5
    assert s_box_dspy_metric(example, pred, trace=()) is True


def test_metric_structural_pass_for_non_power_of_two():
    # 5x5 = 25 cells; request 25 symbols so structural fitness passes when DDT is None.
    table = [[f"{i:02x}" for i in range(5)] for _ in range(5)]
    pred = SimpleNamespace(answer=f"s_box = {table!r}")
    example = SimpleNamespace(question="3,3,25")
    assert s_box_dspy_metric(example, pred, trace=()) is True
    assert s_box_dspy_metric(example, pred, trace=None) == 1.0


def test_metric_fails_unparseable():
    pred = SimpleNamespace(answer="not python and not a table")
    example = SimpleNamespace(question="3,3,125")
    assert s_box_dspy_metric(example, pred, trace=()) is False
    assert s_box_dspy_metric(example, pred, trace=None) == 0.0
