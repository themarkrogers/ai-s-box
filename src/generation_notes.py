"""Cross-run generation notes: a JSON Lines file with one ``GenerationAttempt`` per line.

This module only reads and appends the notes file. Prompt rendering of attempt history lives
in ``src.utils``; scoring and acceptance stay in ``evaluate_s_box`` / ``acceptance``.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.utils import GenerationAttempt, GenerationTarget


def load_attempts(path: Path | str, *, target: GenerationTarget) -> tuple[list[GenerationAttempt], int]:
    """Return ``(attempts for target, malformed line count)``; a missing file yields ``([], 0)``.

    Lines for other targets are ignored. Malformed lines are skipped and counted rather than
    failing the run, so a hand-edited or truncated notes file never blocks generation.
    """
    notes_path = Path(path)
    if not notes_path.is_file():
        return [], 0
    attempts: list[GenerationAttempt] = []
    skipped = 0
    with notes_path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                attempt = GenerationAttempt.from_dict(json.loads(line))
            except (ValueError, KeyError, TypeError):
                skipped += 1
                continue
            if attempt.target == target:
                attempts.append(attempt)
    return attempts, skipped


def append_attempt(path: Path | str, attempt: GenerationAttempt) -> None:
    """Append one attempt as a JSON line, creating parent directories as needed."""
    notes_path = Path(path)
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    with notes_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(attempt.to_dict()) + "\n")
