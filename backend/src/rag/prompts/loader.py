"""Load versioned prompt files; templates never live in Python source."""

from __future__ import annotations

from pathlib import Path

from rag.domain.errors import ValidationError

_PROMPT_DIR = Path(__file__).parent


def load_prompt(filename: str) -> str:
    """Read one configured prompt file from the versioned prompt directory."""
    if not filename or Path(filename).name != filename:
        raise ValidationError("An invalid prompt filename was configured.")
    path = _PROMPT_DIR / filename
    if not path.is_file():
        raise ValidationError("The configured prompt file does not exist.")
    return path.read_text(encoding="utf-8")


__all__ = ["load_prompt"]
