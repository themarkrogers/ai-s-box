"""DSPy module and BootstrapFewShot wiring for S-box generation.

Metric shape for optimizers: ``metric(example, pred, trace=None) -> bool | float``.
When ``trace`` is not ``None`` (optimizer / bootstrap path), return a boolean pass/fail.
When evaluating, a float fitness is fine.

``dspy.Suggest`` can constrain intermediate generations in custom modules; this PoC keeps
the module minimal (no unused retriever). TextGrad-style prompt optimization is a follow-on
idea -- see ``docs/ToDo.md`` and ``docs/alternative-approaches.md``.

Product-group demos: place improving / accepted cube or mixed TSV tables under
``data/product_group_demos/`` (optional ``*.factors.json`` sidecar with
``{"product_group_factors": [a, b, c], "question": "3,3,N"}``). Until those files exist,
``load_few_shot_trainset`` stays Rijndael-only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import dspy
from dspy.teleprompt import BootstrapFewShot

from src.evaluate_s_box import evaluate_s_box
from src.ranking import fitness_from_metrics
from src.utils import DATA_DIR, load_s_box_tsv, parse_s_box_from_llm_output

PRODUCT_GROUP_DEMOS_DIR = DATA_DIR / "product_group_demos"


class CryptographicSBoxQA(dspy.Signature):
    """Generate Python 3 that builds a cryptographic S-box as list[list[str]]."""

    question = dspy.InputField(
        desc="Parameters: input_length, output_length, num_unique_symbols (comma-separated or prose)"
    )
    answer = dspy.OutputField(
        desc="Python 3 code that assigns s_box: list[list[str]] with the requested flattened size"
    )


class CryptographicSBoxModule(dspy.Module):
    """Chain-of-thought generator without retrieval (few-shots come from the teleprompter)."""

    def __init__(self) -> None:
        super().__init__()
        self.generate_answer = dspy.ChainOfThought(CryptographicSBoxQA)

    def forward(self, question: str):
        prediction = self.generate_answer(question=question)
        return dspy.Prediction(answer=prediction.answer)


def _parse_question_params(question: str) -> tuple[int, int, int]:
    """Best-effort parse of ``input_length, output_length, num_unique_symbols`` from the question."""
    parts = [p.strip() for p in question.replace(" ", "").split(",") if p.strip()]
    if len(parts) >= 3:
        return int(parts[0]), int(parts[1]), int(parts[2])
    raise ValueError(f"Expected question like '3,3,125' with three integers; got {question!r}")


def s_box_dspy_metric(example: Any, pred: Any, trace: Any = None) -> bool | float:
    """Adapter from ``evaluate_s_box`` results to a BootstrapFewShot-compatible metric.

    Fitness policy:
    * Parse failure -> fail / 0.0
    * When product-group keys are present: modular / character-sum float ranking; boolean
      pass uses shared acceptance (product-group preferred over XOR when both exist)
    * When only XOR DDT is available: prefer domain consistency and lower ``max_ddt_entry``;
      boolean pass uses shared XOR acceptance
    * Otherwise: structural score only -- flattened size must match ``num_unique_symbols``
    """
    answer = getattr(pred, "answer", pred)
    question = getattr(example, "question", None) or getattr(example, "input_length", None)
    n_in: int | None = None
    n_out: int | None = None
    n_sym: int | None = None
    if isinstance(question, str):
        try:
            n_in, n_out, n_sym = _parse_question_params(question)
        except ValueError:
            pass
    if n_in is None:
        raw_in = getattr(example, "input_length", None)
        n_in = int(raw_in) if raw_in is not None else None
    if n_out is None:
        raw_out = getattr(example, "output_length", None)
        n_out = int(raw_out) if raw_out is not None else None
    if n_sym is None:
        raw_sym = getattr(example, "num_unique_symbols", None)
        n_sym = int(raw_sym) if raw_sym is not None else None

    try:
        table = parse_s_box_from_llm_output(
            str(answer),
            input_length=n_in,
            output_length=n_out,
            num_unique_symbols=n_sym,
        )
    except ValueError:
        return False if trace is not None else 0.0

    if n_in is None:
        n_in = 8
    if n_out is None:
        n_out = 8
    if n_sym is None:
        n_sym = len(table) * len(table[0])

    raw_factors = getattr(example, "product_group_factors", None)
    factors = None
    if raw_factors is not None:
        factors = (int(raw_factors[0]), int(raw_factors[1]), int(raw_factors[2]))

    metrics = evaluate_s_box(
        s_box=table,
        num_input_length=n_in,
        num_output_length=n_out,
        num_unique_symbols=n_sym,
        product_group_factors=factors,
    )

    score, passed = fitness_from_metrics(
        metrics,
        num_unique_symbols=n_sym,
        product_group_factors=factors,
    )

    if trace is not None:
        return passed
    return score


def _code_for_table(table: list[list[str]]) -> str:
    return f"s_box = {table!r}"


def _load_product_group_demo_examples(demos_dir: Path) -> list[dspy.Example]:
    """Load optional cube / mixed demos from ``demos_dir/*.tsv`` (+ optional sidecar JSON)."""
    if not demos_dir.is_dir():
        return []
    examples: list[dspy.Example] = []
    for tsv_path in sorted(demos_dir.glob("*.tsv")):
        table = load_s_box_tsv(tsv_path)
        flat_size = len(table) * len(table[0])
        sidecar = tsv_path.with_suffix(".factors.json")
        factors = None
        question = f"3,3,{flat_size}"
        if sidecar.is_file():
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            raw_factors = meta.get("product_group_factors")
            if raw_factors is not None:
                factors = (int(raw_factors[0]), int(raw_factors[1]), int(raw_factors[2]))
            if meta.get("question"):
                question = str(meta["question"])
        example = dspy.Example(question=question, answer=_code_for_table(table))
        if factors is not None:
            example.product_group_factors = factors
        examples.append(example.with_inputs("question"))
    return examples


def load_few_shot_trainset(*, product_group_demos_dir: Path | None = None) -> list[dspy.Example]:
    """Build labeled demos from Rijndael TSVs plus optional product-group demo tables."""
    forward = load_s_box_tsv(DATA_DIR / "rijndael-forward.tsv")
    reverse = load_s_box_tsv(DATA_DIR / "rijndael-reverse.tsv")

    examples = [
        dspy.Example(
            question="8,8,256",
            answer=_code_for_table(forward),
        ).with_inputs("question"),
        dspy.Example(
            question="8,8,256",
            answer=_code_for_table(reverse),
        ).with_inputs("question"),
    ]
    demos_dir = product_group_demos_dir if product_group_demos_dir is not None else PRODUCT_GROUP_DEMOS_DIR
    examples.extend(_load_product_group_demo_examples(demos_dir))
    return examples


def configure_lm(model: str = "ollama_chat/mistral", api_key: str | None = None) -> dspy.LM:
    """Configure a DSPy LM using current ``dspy.LM`` / ``dspy.configure`` practices."""
    kwargs: dict[str, Any] = {}
    if api_key is not None:
        kwargs["api_key"] = api_key
    lm = dspy.LM(model, **kwargs)
    dspy.configure(lm=lm)
    return lm


def build_s_box_teleprompter(train_set: Any | None = None) -> Any:
    """Compile ``CryptographicSBoxModule`` with BootstrapFewShot and the metric adapter."""
    if train_set is None:
        train_set = load_few_shot_trainset()
    teleprompter = BootstrapFewShot(metric=s_box_dspy_metric)
    return teleprompter.compile(CryptographicSBoxModule(), trainset=train_set)
