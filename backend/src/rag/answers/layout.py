"""Split formatted answers into claim units while keeping markdown layout."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

__all__ = [
    "LinePlan",
    "claim_units",
    "plan_text",
    "reconstruct",
]

_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+")
_FENCE = re.compile(r"^\s*(?:```|~~~)")
_HORIZONTAL_RULE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
_TABLE_CELL = re.compile(r"^:?-+:?$")
_CITATION_ONLY = re.compile(r"^(?:\[[0-9a-fA-F-]{36}\])+[.!?]?$")
_LIST_PREFIX = re.compile(r"^(\s*(?:[-*+•–]\s+|\d+[.)]\s+|>\s+)?)(.*)$", re.DOTALL)
_INLINE_BREAK = re.compile(r"(?<=[.!?])\s+")


@dataclass(slots=True)
class LinePlan:
    """One source line split into claim units; structural lines stay intact."""

    raw: str
    structural: bool
    whole: bool
    prefix: str
    units: tuple[str, ...]


def _cells(line: str) -> tuple[str, ...]:
    stripped = line.strip()
    if "|" not in stripped:
        return ()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith("\\|"):
        stripped = stripped[:-1]
    return tuple(cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", stripped))


def _is_table_separator(line: str) -> bool:
    cells = _cells(line)
    return bool(cells) and all(_TABLE_CELL.fullmatch(cell) for cell in cells)


def _structural_flags(lines: list[str]) -> list[bool]:
    flags = [False] * len(lines)
    for index, raw in enumerate(lines):
        stripped = raw.strip()
        table_header = (
            bool(_cells(raw)) and index + 1 < len(lines) and _is_table_separator(lines[index + 1])
        )
        flags[index] = (
            not stripped
            or _HEADING.match(raw) is not None
            or _FENCE.match(raw) is not None
            or _HORIZONTAL_RULE.match(raw) is not None
            or _is_table_separator(raw)
            or table_header
        )
    return flags


def _line_plan(raw: str, structural: bool, in_fence: bool) -> LinePlan:
    if structural:
        return LinePlan(raw=raw, structural=True, whole=True, prefix="", units=())
    if in_fence or _cells(raw):
        stripped = raw.strip()
        return LinePlan(
            raw=raw,
            structural=False,
            whole=True,
            prefix="",
            units=(stripped,) if stripped else (),
        )
    match = _LIST_PREFIX.match(raw)
    prefix = match.group(1) if match is not None else ""
    content = (match.group(2) if match is not None else raw).rstrip()
    units: list[str] = []
    for part in _INLINE_BREAK.split(content):
        unit = part.strip()
        if not unit:
            continue
        if _CITATION_ONLY.fullmatch(unit) and units:
            # "Claim. [label]" is one cited sentence, not a separate citation.
            units[-1] = f"{units[-1]} {unit}"
        else:
            units.append(unit)
    return LinePlan(raw=raw, structural=False, whole=False, prefix=prefix, units=tuple(units))


def plan_text(text: str) -> list[LinePlan]:
    """Split normalized answer text into line plans with claim units."""
    lines = text.split("\n")
    structural = _structural_flags(lines)
    plans: list[LinePlan] = []
    in_fence = False
    for index, raw in enumerate(lines):
        plan = _line_plan(raw, structural[index], in_fence)
        if plan.structural and _FENCE.match(raw) is not None:
            in_fence = not in_fence
        plans.append(plan)
    return plans


def claim_units(plans: Sequence[LinePlan]) -> list[str]:
    """Flatten the non-structural claim units in reading order."""
    return [unit for plan in plans for unit in plan.units]


def reconstruct(plans: Sequence[LinePlan], flags: Sequence[bool]) -> str:
    """Rebuild the answer keeping structure and only claim units marked true."""
    cursor = 0
    output: list[str] = []
    for plan in plans:
        if plan.structural:
            output.append(plan.raw)
            continue
        kept_flags = list(flags[cursor : cursor + len(plan.units)])
        cursor += len(plan.units)
        if not any(kept_flags):
            continue
        if plan.whole:
            output.append(plan.raw)
            continue
        kept = [unit for unit, ok in zip(plan.units, kept_flags, strict=True) if ok]
        output.append(plan.prefix + " ".join(kept))
    return "\n".join(output).strip()
