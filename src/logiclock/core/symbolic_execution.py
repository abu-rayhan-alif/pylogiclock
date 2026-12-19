"""Symbolic execution entry point (depth-capped stub)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from logiclock.core.verification_model import (
    VerificationChannel,
    VerificationFinding,
    VerificationOutcome,
)

__all__ = ["symbolic_execution_findings"]

_DEFAULT_MAX_DEPTH = 3


def symbolic_execution_findings(
    fn: Callable[..., Any],
    *,
    max_branch_depth: int = _DEFAULT_MAX_DEPTH,
) -> tuple[VerificationFinding, ...]:
    """Placeholder until path exploration is implemented."""
    _ = fn
    return (
        VerificationFinding(
            property_id="symbolic_paths",
            channel=VerificationChannel.SYMBOLIC,
            outcome=VerificationOutcome.NOT_ATTEMPTED,
            message=(
                "symbolic execution not implemented "
                f"(planned max depth {max_branch_depth})"
            ),
            expression=None,
        ),
    )
