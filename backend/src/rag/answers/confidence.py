"""Derive a reader-facing confidence level from the grounding report."""

from __future__ import annotations

from rag.answers.grounding import GroundingReport
from rag.domain.answer import ConfidenceLevel, EvidenceLevel


def confidence_level(
    report: GroundingReport,
    *,
    evidence_level: EvidenceLevel,
    fallback: bool = False,
) -> ConfidenceLevel:
    """Map evidence state and sentence support to HIGH, MEDIUM or LOW.

    A grounded answer is HIGH; an uncertain answer keeps MEDIUM when at least
    one claim is still supported by its cited evidence, otherwise LOW. Missing
    evidence and hedged/no-answer fallbacks are always LOW.
    """
    if evidence_level is EvidenceLevel.NO_EVIDENCE or fallback:
        return ConfidenceLevel.LOW
    if evidence_level is EvidenceLevel.GROUNDED:
        return ConfidenceLevel.HIGH
    if any(check.supported for check in report.checks):
        return ConfidenceLevel.MEDIUM
    return ConfidenceLevel.LOW


__all__ = ["confidence_level"]
