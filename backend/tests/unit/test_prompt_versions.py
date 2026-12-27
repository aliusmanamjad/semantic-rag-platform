"""Every prompt version must load and render with the placeholders services supply."""

from __future__ import annotations

from importlib.resources import files
from string import Template

import pytest

from rag.prompts import load_prompt

pytestmark = pytest.mark.unit

_NAMES = ("answer", "no-answer", "rewrite", "revise")
_VALUES = {
    "history": "user: earlier question",
    "evidence": "[11111111-0000-0000-0000-000000000000] page 1: evidence text",
    "question": "and the follow-up?",
    "draft": "draft answer",
}


def _versions() -> list[str]:
    names = files("rag.prompts").iterdir()
    return sorted(
        {
            name.name.rsplit("-", 1)[-1].removesuffix(".txt")
            for name in names
            if name.name.endswith(".txt")
        }
    )


@pytest.mark.parametrize("version", _versions())
@pytest.mark.parametrize("name", _NAMES)
def test_prompt_version_loads_and_renders(version: str, name: str) -> None:
    prompt = load_prompt(f"{name}-{version}.txt")

    rendered = Template(prompt).substitute(**_VALUES)

    assert "$" not in rendered
