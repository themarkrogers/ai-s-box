"""Unit tests for the DSPy metric adapter (no LM calls)."""

import random
from pathlib import Path
from types import SimpleNamespace

from src.dspy_utils import s_box_dspy_metric
from src.evaluate_s_box import evaluate_s_box
from src.utils import load_s_box_tsv

DATA = Path(__file__).resolve().parents[1] / "data"


def _hex_table_from_values(values: list[int], cols: int) -> list[list[str]]:
    rows: list[list[str]] = []
    for i in range(0, len(values), cols):
        rows.append([f"{v:x}" for v in values[i : i + cols]])
    return rows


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


def test_metric_cube_uses_product_group_fitness():
    # Identity on 5**3: product-group keys present; float fitness must not be structural-only 1.0.
    identity = _hex_table_from_values(list(range(125)), cols=5)
    identity_metrics = evaluate_s_box(identity, 3, 3, 125)
    assert identity_metrics["max_ddt_entry"] is None
    assert identity_metrics["max_modular_ddt_entry"] is not None

    identity_pred = SimpleNamespace(answer=f"s_box = {identity!r}")
    identity_example = SimpleNamespace(question="3,3,125")
    identity_score = s_box_dspy_metric(identity_example, identity_pred, trace=None)
    assert isinstance(identity_score, float)
    assert identity_score != 1.0
    assert identity_score < 0.5
    assert s_box_dspy_metric(identity_example, identity_pred, trace=()) is False

    # Seeded shuffle: better product-group scores should rank above identity.
    rng = random.Random(0)
    perm = list(range(125))
    rng.shuffle(perm)
    shuffled = _hex_table_from_values(perm, cols=5)
    shuffled_metrics = evaluate_s_box(shuffled, 3, 3, 125)
    assert shuffled_metrics["max_modular_ddt_entry"] < identity_metrics["max_modular_ddt_entry"]

    shuffled_pred = SimpleNamespace(answer=f"s_box = {shuffled!r}")
    shuffled_score = s_box_dspy_metric(identity_example, shuffled_pred, trace=None)
    assert shuffled_score > identity_score
    assert shuffled_score != 1.0
    # Typical random permutations still fail shared cryptographic acceptance.
    assert s_box_dspy_metric(identity_example, shuffled_pred, trace=()) is False


def test_metric_mixed_product_uses_product_group_fitness_with_factors():
    identity = _hex_table_from_values(list(range(150)), cols=30)
    identity_metrics = evaluate_s_box(
        identity,
        3,
        3,
        150,
        product_group_factors=(5, 5, 6),
    )
    assert identity_metrics["max_ddt_entry"] is None
    assert identity_metrics["max_modular_ddt_entry"] == 150

    pred = SimpleNamespace(answer=f"s_box = {identity!r}")
    example = SimpleNamespace(question="3,3,150", product_group_factors=(5, 5, 6))
    score = s_box_dspy_metric(example, pred, trace=None)
    assert isinstance(score, float)
    assert score != 1.0
    assert score < 0.5
    assert s_box_dspy_metric(example, pred, trace=()) is False


def test_metric_fails_unparseable():
    pred = SimpleNamespace(answer="not python and not a table")
    example = SimpleNamespace(question="3,3,125")
    assert s_box_dspy_metric(example, pred, trace=()) is False
    assert s_box_dspy_metric(example, pred, trace=None) == 0.0


def test_load_few_shot_trainset_includes_product_group_demos(tmp_path: Path):
    from src.dspy_utils import load_few_shot_trainset
    from src.primary_targets import identity_cube_table
    from src.utils import save_s_box_tsv

    demos = tmp_path / "product_group_demos"
    demos.mkdir()
    table = identity_cube_table(5)
    save_s_box_tsv(demos / "cube5.tsv", table)
    (demos / "cube5.factors.json").write_text(
        '{"product_group_factors": [5, 5, 5], "question": "3,3,125"}\n',
        encoding="utf-8",
    )
    examples = load_few_shot_trainset(product_group_demos_dir=demos)
    assert len(examples) == 3  # two Rijndael + one cube demo
    assert examples[-1].question == "3,3,125"
    assert examples[-1].product_group_factors == (5, 5, 5)
