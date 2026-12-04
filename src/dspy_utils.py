"""DSPy module and BootstrapFewShot wiring for S-box generation.

Metric shape for optimizers: ``metric(example, pred, trace=None) -> bool | float``.
When ``trace`` is not ``None`` (optimizer / bootstrap path), return a boolean pass/fail.
When evaluating, a float fitness is fine.

``dspy.Suggest`` can constrain intermediate generations in custom modules; this PoC keeps
the module minimal (no unused retriever). TextGrad-style prompt optimization is a follow-on
idea -- see ``docs/ToDo.md`` and ``docs/alternative-approaches.md``.
"""

from __future__ import annotations

from typing import Any

import dspy
from dspy.teleprompt import BootstrapFewShot

from src.acceptance import strength_rejection
from src.evaluate_s_box import evaluate_s_box
from src.utils import DATA_DIR, load_s_box_tsv, parse_s_box_from_llm_output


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


def _product_group_fitness(
    metrics: dict[str, Any],
    *,
    flat_size: int,
    n_sym: int,
    product_group_factors: tuple[int, int, int] | None = None,
) -> tuple[float, bool]:
    """PoC fitness from product-group keys (lower modular DDT / character-sum is better).

    Mirrors the XOR float shape ``1/(1+ddt)`` plus a correlation term for ranking. Boolean
    pass/fail uses the shared cryptographic acceptance helpers (trace mode means accepted,
    not merely better than identity).
    """
    structure_ok = flat_size == n_sym
    modular = float(metrics["max_modular_ddt_entry"])
    corr = float(metrics["max_character_sum_correlation"])
    score = 1.0 / (1.0 + modular)
    score += 0.5 * (1.0 - corr)
    if structure_ok:
        score += 0.25
    rejection = strength_rejection(
        metrics,
        num_unique_symbols=n_sym,
        product_group_factors=product_group_factors,
    )
    passed = bool(structure_ok and rejection is None)
    return score, passed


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

    flat_size = metrics["domain_size"]
    if metrics["max_modular_ddt_entry"] is not None:
        score, passed = _product_group_fitness(
            metrics,
            flat_size=flat_size,
            n_sym=n_sym,
            product_group_factors=factors,
        )
    elif metrics["max_ddt_entry"] is not None:
        # Smaller differential uniformity is better; AES reference is 4.
        score = 1.0 / (1.0 + float(metrics["max_ddt_entry"]))
        if metrics["domain_consistency"]:
            score += 0.5
        if metrics["range_consistency"]:
            score += 0.25
        rejection = strength_rejection(
            metrics,
            num_unique_symbols=n_sym,
            product_group_factors=factors,
        )
        passed = bool(metrics["domain_consistency"] and rejection is None)
    else:
        # Neither XOR nor product-group strength path: structural match only.
        score = 1.0 if flat_size == n_sym else 0.0
        passed = flat_size == n_sym

    if trace is not None:
        return passed
    return score


def load_few_shot_trainset() -> list[dspy.Example]:
    """Build labeled demos from on-disk Rijndael tables (power-of-two references)."""
    forward = load_s_box_tsv(DATA_DIR / "rijndael-forward.tsv")
    reverse = load_s_box_tsv(DATA_DIR / "rijndael-reverse.tsv")

    def _code_for(table: list[list[str]]) -> str:
        return f"s_box = {table!r}"

    examples = [
        dspy.Example(
            question="8,8,256",
            answer=_code_for(forward),
        ).with_inputs("question"),
        dspy.Example(
            question="8,8,256",
            answer=_code_for(reverse),
        ).with_inputs("question"),
    ]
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
