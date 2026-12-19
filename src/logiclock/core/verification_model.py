"""Verification outcomes and findings (honest property status)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

__all__ = [
    "VerificationChannel",
    "VerificationFinding",
    "VerificationOutcome",
    "has_refuted",
    "sort_findings",
]


class VerificationOutcome(str, Enum):
    PROVED = "proved"
    REFUTED = "refuted"
    UNKNOWN = "unknown"
    NOT_ATTEMPTED = "not_attempted"


class VerificationChannel(str, Enum):
    METADATA = "metadata"
    STATIC = "static"
    SYMBOLIC = "symbolic"
    TEST = "test"


@dataclass(frozen=True)
class VerificationFinding:
    property_id: str
    channel: VerificationChannel
    outcome: VerificationOutcome
    message: str
    expression: str | None = None
    counterexample: tuple[tuple[str, str], ...] | None = None


def has_refuted(findings: tuple[VerificationFinding, ...]) -> bool:
    return any(f.outcome == VerificationOutcome.REFUTED for f in findings)


def sort_findings(
    findings: tuple[VerificationFinding, ...],
) -> tuple[VerificationFinding, ...]:
    order = {
        VerificationOutcome.REFUTED: 0,
        VerificationOutcome.UNKNOWN: 1,
        VerificationOutcome.NOT_ATTEMPTED: 2,
        VerificationOutcome.PROVED: 3,
    }
    return tuple(
        sorted(
            findings,
            key=lambda f: (
                order.get(f.outcome, 99),
                f.property_id,
                f.expression or "",
            ),
        )
    )
