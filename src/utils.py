"""Prompt helpers, reference-table loading, and LLM response parsing."""

from __future__ import annotations

import ast
import os
import re
import signal
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import ollama
from dotenv import load_dotenv

from src.acceptance import (
    acceptance_summary,
    product_group_acceptance_limits,
    strength_rejection,
    xor_acceptance_limits,
)
from src.evaluate_s_box import evaluate_s_box
from src.ranking import fitness_from_metrics

# Bound runaway model builders (nested 343^3 loops, accidental ``while True``, etc.).
_LLM_EXEC_TIMEOUT_S = 20.0

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"


def load_s_box_tsv(path: Path | str) -> list[list[str]]:
    """Load a tab-separated S-box table into ``list[list[str]]``."""
    rows: list[list[str]] = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(line.split("\t"))
    if not rows:
        raise ValueError(f"No S-box rows found in {path}")
    return rows


def save_s_box_tsv(path: Path | str, table: list[list[str]]) -> None:
    """Write a ``list[list[str]]`` S-box as tab-separated rows (inverse of ``load_s_box_tsv``)."""
    if not table:
        raise ValueError("Cannot save an empty S-box table")
    if not all(isinstance(row, list) and row for row in table):
        raise ValueError("S-box table must be a non-empty list of non-empty rows")
    lines = ["\t".join(cell for cell in row) + "\n" for row in table]
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("".join(lines), encoding="utf-8")


def create_system_prompt(
    forward_tsv: Path | None = None,
    reverse_tsv: Path | None = None,
    template_path: Path | None = None,
) -> str:
    """Build the system prompt from ``data/system_prompt.txt`` and known S-box TSVs."""
    forward_path = forward_tsv or (DATA_DIR / "rijndael-forward.tsv")
    reverse_path = reverse_tsv or (DATA_DIR / "rijndael-reverse.tsv")
    prompt_path = template_path or (DATA_DIR / "system_prompt.txt")

    known_s_box_1 = forward_path.read_text(encoding="utf-8")
    known_s_box_2 = reverse_path.read_text(encoding="utf-8")
    raw_system_prompt = prompt_path.read_text(encoding="utf-8")

    return raw_system_prompt.format(example_sbox_1=known_s_box_1, example_sbox_2=known_s_box_2)


def _is_perfect_cube(value: int) -> bool:
    if value < 8:
        return False
    edge = round(value ** (1.0 / 3.0))
    return edge >= 2 and edge**3 == value


def expects_product_group_metrics(
    num_unique_symbols: int,
    *,
    product_group_factors: tuple[int, int, int] | None = None,
) -> bool:
    """True when prompt / CLI scoreability should require product-group score keys.

    Explicit mixed factors always prefer the product-group path. Equal-edge cubes
    (including dual-path ``512 = 8**3 = 2**9``) do as well so Cubigma-facing prompts,
    scoreability, and strength acceptance stay aligned on product-group keys.
    """
    if product_group_factors is not None:
        return True
    return _is_perfect_cube(num_unique_symbols)


def scoreability_rejection(
    metrics: dict,
    *,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None = None,
) -> str | None:
    """Return an error message when the candidate is not scoreable for this request."""
    if expects_product_group_metrics(
        num_unique_symbols,
        product_group_factors=product_group_factors,
    ):
        if metrics["max_modular_ddt_entry"] is None or metrics["max_character_sum_correlation"] is None:
            return (
                "candidate is not scoreable for this product-group alphabet "
                "(max_modular_ddt_entry / max_character_sum_correlation missing)"
            )
        return None
    if not metrics["domain_consistency"] or metrics["max_ddt_entry"] is None:
        return (
            "candidate is not scoreable for this power-of-two alphabet "
            "(domain_consistency false or max_ddt_entry missing)"
        )
    return None


def create_user_prompt(
    input_length: int,
    output_length: int,
    num_unique_symbols: int,
    *,
    product_group_factors: tuple[int, int, int] | None = None,
    feedback: str | None = None,
) -> str:
    # Product-group guidance for explicit factors and equal-edge cubes (including 512).
    construction_hint = ""
    if product_group_factors is not None:
        a, b, c = product_group_factors
        max_modular, max_corr = product_group_acceptance_limits((a, b, c))
        metric_guidance = (
            "Prefer low modular differential peaks and low character-sum correlation "
            f"for this product alphabet with factors {a}x{b}x{c}; "
            f"target max_modular_ddt_entry <= {max_modular} and "
            f"max_character_sum_correlation <= {max_corr:.6g}; "
            "do not target XOR DDT / Walsh-Hadamard."
        )
        factor_line = f"\n* product_group_factors: {a},{b},{c}"
        construction_hint = (
            "Prefer a short construction or seed permutation (coordinate-wise affine maps, "
            "Latin-style recipes, or seeded shuffles) that assigns s_box; trusted repository "
            "code will optimize metrics -- do not nest metric search inside the builder."
        )
    elif expects_product_group_metrics(num_unique_symbols):
        edge = round(num_unique_symbols ** (1.0 / 3.0))
        max_modular, max_corr = product_group_acceptance_limits((edge, edge, edge))
        metric_guidance = (
            "Prefer low modular differential peaks and low character-sum correlation "
            "for this cube alphabet; do not target XOR DDT / Walsh-Hadamard. "
            f"Target max_modular_ddt_entry <= {max_modular} and "
            f"max_character_sum_correlation <= {max_corr:.6g}. "
            f"Use cube edge {edge} (since {edge}**3 == {num_unique_symbols}); a convenient "
            f"table shape is {edge} rows of {edge * edge} hex tokens (or any rectangular "
            f"layout whose flattened length is exactly {num_unique_symbols})."
        )
        factor_line = ""
        construction_hint = (
            "Prefer a short construction or seed permutation on (Z/nZ)**3 "
            "(coordinate-wise affine maps, Latin-style recipes, or seeded shuffles) that "
            "assigns s_box; trusted repository code will optimize metrics -- do not nest "
            "metric search inside the builder."
        )
    else:
        ddt_limit = xor_acceptance_limits()
        metric_guidance = (
            "Prefer strong XOR differential uniformity and low linear correlation when "
            f"the alphabet is a power of two; target max_ddt_entry <= {ddt_limit}."
        )
        factor_line = ""
    construction_block = f"\n{construction_hint}\n" if construction_hint else "\n"
    feedback_block = f"\n{feedback.strip()}\n" if feedback and feedback.strip() else ""
    return f"""Can you create a cryptographic s-box that fit these parameters?
* number_of_characters_in_input: {input_length}
* number_of_characters_in_output: {output_length}
* number_of_possible_symbols: {num_unique_symbols}{factor_line}

{metric_guidance}
{construction_block}{feedback_block}
Return only Python 3 code that builds a variable named `s_box` as a list[list[str]]
with exactly {num_unique_symbols} entries when flattened row-major.
Use concrete numeric literals (or locally assigned constants) for sizes; do not assume
prompt labels such as number_of_possible_symbols are predefined Python names.
Do not print estimated runtimes or call numpy.timedelta64 for decoration."""


def _metric_feedback_message(
    metrics: dict[str, Any],
    rejection: str,
    *,
    num_unique_symbols: int,
    product_group_factors: tuple[int, int, int] | None,
) -> str:
    """Build a repair hint from observed peaks and active acceptance limits."""
    summary = acceptance_summary(
        metrics,
        num_unique_symbols=num_unique_symbols,
        product_group_factors=product_group_factors,
    )
    observed = summary.get("observed") or {}
    limits = summary.get("limits")
    lines = [
        "Previous candidate was rejected after scoring.",
        f"Rejection: {rejection}",
        (
            "Observed peaks: "
            f"max_modular_ddt_entry={observed.get('max_modular_ddt_entry')}, "
            f"max_character_sum_correlation={observed.get('max_character_sum_correlation')}, "
            f"max_ddt_entry={observed.get('max_ddt_entry')}."
        ),
    ]
    if limits is not None:
        lines.append(f"Active limits: {limits}.")
    lines.append(
        "Revise the builder or table (prefer a different construction or seed permutation) "
        "so the next candidate improves those peaks toward the limits."
    )
    return "\n".join(lines)


@dataclass(frozen=True)
class SBoxGenerationResult:
    """Parsed LLM generation outcome, including best-so-far when acceptance fails."""

    table: list[list[str]]
    metrics: dict[str, Any] | None
    fitness: float
    accepted: bool
    attempts_used: int
    last_error: str | None


def generate_s_box_candidate(
    input_length: int,
    output_length: int,
    num_unique_symbols: int,
    model_id: Any = "mistral",
    *,
    enforce_size: bool = True,
    product_group_factors: tuple[int, int, int] | None = None,
    attempts: int = 3,
) -> SBoxGenerationResult:
    """Request an S-box with metric-informed retries; always track best-so-far by fitness.

    On parse / size failure, the next turn gets a short structural hint. On scoreability or
    strength rejection, the next turn includes observed peaks and active limits. When no
    attempt is accepted, returns the highest-fitness scoreable table if one exists (callers
    that require acceptance should check ``accepted`` or use ``get_s_box_for``).
    """
    if attempts < 1:
        raise ValueError(f"attempts must be >= 1; got {attempts}")

    system_prompt = create_system_prompt()
    feedback: str | None = None
    last_error: Exception | None = None
    best_table: list[list[str]] | None = None
    best_metrics: dict[str, Any] | None = None
    best_fitness = float("-inf")
    attempts_used = 0

    for _ in range(attempts):
        attempts_used += 1
        user_query = create_user_prompt(
            input_length,
            output_length,
            num_unique_symbols,
            product_group_factors=product_group_factors,
            feedback=feedback,
        )
        output = get_llm_response_for_prompt(
            system_prompt=system_prompt,
            user_prompt=user_query,
            model=model_id,
        )
        try:
            table = parse_s_box_from_llm_output(
                output,
                input_length=input_length,
                output_length=output_length,
                num_unique_symbols=num_unique_symbols,
                enforce_size=False,
            )
        except ValueError as exc:
            last_error = exc
            feedback = (
                "Previous attempt failed to parse as Python that assigns s_box: "
                f"{exc}. Fix the builder so it assigns a rectangular list[list[str]]."
            )
            continue

        try:
            require_requested_table_size(table, num_unique_symbols)
        except ValueError as exc:
            last_error = exc
            # Still track a mismatched table only when enforce_size is False and nothing
            # better exists yet -- fitness will be structural-only after evaluation fails size.
            if best_table is None:
                best_table = table
            feedback = (
                f"Previous attempt had the wrong flattened size ({exc}). "
                f"Emit a table with exactly {num_unique_symbols} entries."
            )
            continue

        metrics = evaluate_s_box(
            s_box=table,
            num_input_length=input_length,
            num_output_length=output_length,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        )
        fitness, _ = fitness_from_metrics(
            metrics,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        )
        if fitness >= best_fitness:
            best_fitness = fitness
            best_table = table
            best_metrics = metrics

        rejection = scoreability_rejection(
            metrics,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        ) or strength_rejection(
            metrics,
            num_unique_symbols=num_unique_symbols,
            product_group_factors=product_group_factors,
        )
        if rejection is not None:
            last_error = ValueError(rejection)
            feedback = _metric_feedback_message(
                metrics,
                rejection,
                num_unique_symbols=num_unique_symbols,
                product_group_factors=product_group_factors,
            )
            continue

        return SBoxGenerationResult(
            table=table,
            metrics=metrics,
            fitness=fitness,
            accepted=True,
            attempts_used=attempts_used,
            last_error=None,
        )

    if best_table is not None and (not enforce_size or best_metrics is not None):
        # Prefer a size-valid scored table; undersized-only best is allowed when
        # enforce_size is False (CLI --save-tsv contract).
        if best_metrics is None and enforce_size:
            assert last_error is not None
            raise last_error
        accepted = False
        if best_metrics is not None:
            accepted = bool(
                acceptance_summary(
                    best_metrics,
                    num_unique_symbols=num_unique_symbols,
                    product_group_factors=product_group_factors,
                )["accepted"]
            )
        return SBoxGenerationResult(
            table=best_table,
            metrics=best_metrics,
            fitness=best_fitness if best_metrics is not None else 0.0,
            accepted=accepted,
            attempts_used=attempts_used,
            last_error=str(last_error) if last_error is not None else None,
        )

    assert last_error is not None
    raise last_error


def get_llm_response_for_prompt(system_prompt: str, user_prompt: str, model: Any = "mistral") -> str:
    response = ollama.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {"role": "user", "content": user_prompt},
        ],
    )
    return response["message"]["content"]


def get_open_ai_api_key() -> str:
    load_dotenv()
    api_key = os.getenv("OPEN_AI_API_KEY", None)
    if api_key is None:
        raise ValueError("Could not find OpenAI Api Key")
    return api_key


def _strip_markdown_fences(text: str) -> str:
    fence = re.search(r"```(?:python)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return text.strip()


def _is_table_cell(value: object) -> bool:
    """True for string / integral / near-integral float cells models emit in tables."""
    if isinstance(value, bool):
        return False
    if isinstance(value, str):
        return True
    if isinstance(value, (int, np.integer)):
        return True
    if isinstance(value, (float, np.floating)):
        as_float = float(value)
        return abs(as_float - round(as_float)) <= 1e-9
    return False


def _cell_to_str(value: object) -> str:
    """Normalize a cell to the hex-token strings used by identity cube tables."""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, np.integer)):
        return format(int(value), "x")
    if isinstance(value, (float, np.floating)):
        return format(int(round(float(value))), "x")
    raise TypeError(f"Unsupported S-box cell type: {type(value)!r}")


def _looks_like_str_table(value: object) -> bool:
    if not isinstance(value, list) or not value:
        return False
    if not all(isinstance(row, list) and row for row in value):
        return False
    return all(isinstance(cell, str) for row in value for cell in row)


def _looks_like_coercible_table(value: object) -> bool:
    if not isinstance(value, list) or not value:
        return False
    if not all(isinstance(row, list) and row for row in value):
        return False
    return all(_is_table_cell(cell) for row in value for cell in row)


def _coerce_str_table(value: object) -> list[list[str]] | None:
    """Accept ``list[list[str|number]]`` or a 2-D NumPy array of the same shape."""
    if _looks_like_str_table(value):
        assert isinstance(value, list)
        return value
    candidate: object = value.tolist() if isinstance(value, np.ndarray) else value
    if _looks_like_str_table(candidate):
        assert isinstance(candidate, list)
        return candidate
    if _looks_like_coercible_table(candidate):
        assert isinstance(candidate, list)
        return [[_cell_to_str(cell) for cell in row] for row in candidate]
    return None


def _table_from_ast(tree: ast.AST) -> list[list[str]] | None:
    """Return a literal ``s_box`` / ``sbox`` / ``S_BOX`` assignment table, else None.

    Intermediate nested string lists must not short-circuit the ``exec`` path that
    builds a procedural ``s_box``.
    """
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in {"s_box", "sbox", "S_BOX"}:
                try:
                    value = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    continue
                if _looks_like_str_table(value):
                    return value
    return None


def require_requested_table_size(
    table: list[list[str]],
    num_unique_symbols: int | None,
) -> list[list[str]]:
    """Reject non-rectangular tables or flatten-size mismatches when size is known."""
    if num_unique_symbols is None:
        return table
    row_lengths = [len(row) for row in table]
    if not row_lengths or any(length != row_lengths[0] for length in row_lengths):
        raise ValueError(f"S-box table must be rectangular list[list[str]]; row lengths={row_lengths}")
    flat_size = sum(row_lengths)
    if flat_size != num_unique_symbols:
        raise ValueError(f"S-box flattened size {flat_size} does not match num_unique_symbols={num_unique_symbols}")
    return table


def _prompt_exec_bindings(
    *,
    input_length: int | None = None,
    output_length: int | None = None,
    num_unique_symbols: int | None = None,
) -> dict[str, int]:
    """Map known prompt dimensions onto the label names shown to the model."""
    bindings: dict[str, int] = {}
    if input_length is not None:
        bindings["number_of_characters_in_input"] = input_length
    if output_length is not None:
        bindings["number_of_characters_in_output"] = output_length
    if num_unique_symbols is not None:
        bindings["number_of_possible_symbols"] = num_unique_symbols
    return bindings


def _as_range_int(value: object) -> object:
    """Coerce NumPy / near-integral floats to ``int`` for ``range`` (LLM cube-edge math)."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, (float, np.floating)):
        as_float = float(value)
        nearest = round(as_float)
        if abs(as_float - nearest) <= 1e-9:
            return int(nearest)
    return value


def _llm_range(*args: object) -> range:
    return range(*(_as_range_int(arg) for arg in args))


_REAL_NP_TIMEDELTA64 = np.timedelta64


def _forgiving_timedelta64(*args: object, **kwargs: object) -> Any:
    """Tolerate decorative ``np.timedelta64(...)`` timing prints in model output.

    Models often wrap array diffs / cumsums in ``timedelta64`` when asked (or previously
    asked) to print an estimated finish time. Those calls are unrelated to the S-box and
    must not abort ``exec`` before ``s_box`` is assigned.
    """
    try:
        return _REAL_NP_TIMEDELTA64(*args, **kwargs)
    except (TypeError, ValueError):
        return _REAL_NP_TIMEDELTA64(0, "ns")


def _llm_exec_helpers() -> dict[str, Any]:
    """Names and forgiving builtins models omit or misuse in generated builders."""
    return {
        "array": np.array,
        "np": np,
        "numpy": np,
        "range": _llm_range,
    }


class _PatchedTimedelta64:
    """Temporarily replace ``numpy.timedelta64`` even after ``import numpy as np``."""

    def __enter__(self) -> None:
        np.timedelta64 = _forgiving_timedelta64  # type: ignore[assignment,misc]

    def __exit__(self, *_exc: object) -> None:
        np.timedelta64 = _REAL_NP_TIMEDELTA64  # type: ignore[misc]


class _ExecDeadline:
    """Raise ``TimeoutError`` if ``exec`` of model code exceeds ``seconds`` (Unix SIGALRM)."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        self._previous_handler: Any = None
        self._supported = hasattr(signal, "SIGALRM") and hasattr(signal, "setitimer")

    def _handle_alarm(self, _signum: int, _frame: Any) -> None:
        raise TimeoutError(f"LLM S-box code exceeded exec timeout ({self.seconds:g}s)")

    def __enter__(self) -> None:
        if not self._supported or self.seconds <= 0:
            return
        self._previous_handler = signal.signal(signal.SIGALRM, self._handle_alarm)
        signal.setitimer(signal.ITIMER_REAL, self.seconds)

    def __exit__(self, *_exc: object) -> None:
        if not self._supported or self.seconds <= 0:
            return
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        if self._previous_handler is not None:
            signal.signal(signal.SIGALRM, self._previous_handler)


def parse_s_box_from_llm_output(
    text: str,
    *,
    input_length: int | None = None,
    output_length: int | None = None,
    num_unique_symbols: int | None = None,
    enforce_size: bool = True,
) -> list[list[str]]:
    """Extract a ``list[list[str]]`` S-box from model output (Python code or literal).

    Preferred contract (see ``data/system_prompt.txt``): Python that assigns ``s_box``.
    When prompt dimensions are known, inject the corresponding prompt-label names into the
    ``exec`` fallback namespace so procedural builders can reference them. Also inject
    NumPy helpers (``array``, ``np``, ``numpy``) and a ``range`` that accepts near-integral
    NumPy/Python floats (cube-edge math often yields ``numpy.float64``). During ``exec``,
    ``numpy.timedelta64`` is patched to ignore decorative timing-print failures (models
    often wrap unrelated array math in ``timedelta64``). Numeric ``list[list[int]]``
    tables are coerced to hex strings. ``exec`` is bounded by ``_LLM_EXEC_TIMEOUT_S`` so
    runaway builders fail fast instead of hanging the CLI.
    When ``num_unique_symbols`` is set and ``enforce_size`` is True (default), the returned
    table must be rectangular with that flattened size. Pass ``enforce_size=False`` to keep
    prompt bindings while returning a parseable table even when size mismatches (callers can
    still run ``require_requested_table_size``). Raises ``ValueError`` when parsing fails.
    """
    if not text or not text.strip():
        raise ValueError("Empty LLM response; cannot parse an S-box table")

    code = _strip_markdown_fences(text)
    size_to_enforce = num_unique_symbols if enforce_size else None

    try:
        tree = ast.parse(code)
    except SyntaxError:
        tree = None

    if tree is not None:
        table = _table_from_ast(tree)
        if table is not None:
            return require_requested_table_size(table, size_to_enforce)

    # Last resort for research PoC: execute generated code in a tiny namespace and
    # read ``s_box`` (or call a zero-arg ``main`` / ``build_s_box`` / ``generate_s_box``).
    # Use one shared mapping so list comprehensions / nested defs see prompt bindings
    # (separate locals would run with class-body scoping and hide those names).
    namespace: dict[str, Any] = {"__builtins__": __builtins__}
    namespace.update(_llm_exec_helpers())
    namespace.update(
        _prompt_exec_bindings(
            input_length=input_length,
            output_length=output_length,
            num_unique_symbols=num_unique_symbols,
        )
    )
    try:
        with _PatchedTimedelta64(), _ExecDeadline(_LLM_EXEC_TIMEOUT_S):
            exec(compile(code, "<llm_s_box>", "exec"), namespace)
    except Exception as exc:  # noqa: BLE001 -- surface model/code failures clearly
        raise ValueError(f"Could not parse or execute LLM S-box output: {exc}") from exc

    for key in ("s_box", "sbox", "S_BOX"):
        table = _coerce_str_table(namespace.get(key))
        if table is not None:
            return require_requested_table_size(table, size_to_enforce)

    for fn_name in ("build_s_box", "generate_s_box", "main", "create_s_box"):
        fn = namespace.get(fn_name)
        if callable(fn):
            try:
                with _ExecDeadline(_LLM_EXEC_TIMEOUT_S):
                    result = fn()
            except TypeError:
                continue
            except Exception as exc:  # noqa: BLE001 -- treat builder failures like exec failures
                raise ValueError(f"Could not parse or execute LLM S-box output: {exc}") from exc
            table = _coerce_str_table(result)
            if table is not None:
                return require_requested_table_size(table, size_to_enforce)

    raise ValueError("LLM output did not yield a list[list[str]] named s_box (or a zero-arg builder returning one)")


def get_s_box_for(
    input_length: int,
    output_length: int,
    num_unique_symbols: int,
    model_id: Any = "mistral",
    *,
    parse: bool = True,
    enforce_size: bool = True,
    product_group_factors: tuple[int, int, int] | None = None,
    attempts: int = 3,
) -> list[list[str]] | str:
    """Request an S-box from the LLM.

    When ``parse`` is True (default), return a ``list[list[str]]`` or raise ``ValueError``.
    When ``parse`` is False, return the raw model text from a single call.
    ``enforce_size`` is forwarded to generation (ignored when ``parse`` is False). When
    parsing, retry up to ``attempts`` times with metric-informed feedback on parse/exec
    failure, wrong size, missing scoreability, or strength rejection. With
    ``enforce_size=False``, returns the best-so-far table by fitness when no attempt is
    accepted (CLI ``--save-tsv`` contract). Prefer ``generate_s_box_candidate`` when callers
    need attempt metadata.
    """
    if not parse:
        system_prompt = create_system_prompt()
        user_query = create_user_prompt(
            input_length,
            output_length,
            num_unique_symbols,
            product_group_factors=product_group_factors,
        )
        return get_llm_response_for_prompt(
            system_prompt=system_prompt,
            user_prompt=user_query,
            model=model_id,
        )

    result = generate_s_box_candidate(
        input_length,
        output_length,
        num_unique_symbols,
        model_id=model_id,
        enforce_size=enforce_size,
        product_group_factors=product_group_factors,
        attempts=attempts,
    )
    if result.accepted:
        return result.table
    if not enforce_size:
        return result.table
    if result.last_error is not None:
        raise ValueError(result.last_error)
    raise ValueError("candidate generation failed without an accepted table")
