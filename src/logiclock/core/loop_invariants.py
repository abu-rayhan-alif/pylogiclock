"""Loop invariant annotations (skeleton; full checking deferred)."""

from __future__ import annotations

from logiclock.core.verification_model import (
    VerificationChannel,
    VerificationFinding,
    VerificationOutcome,
)

__all__ = ["findings_for_loop_invariants"]


def findings_for_loop_invariants(
    loop_invariants: list[str] | None,
) -> tuple[VerificationFinding, ...]:
    """Return ``not_attempted`` rows for each declared loop invariant."""
    if not loop_invariants:
        return ()
    rows: list[VerificationFinding] = []
    for i, expr in enumerate(loop_invariants):
        rows.append(
            VerificationFinding(
                property_id=f"loop_invariant[{i}]",
                channel=VerificationChannel.SYMBOLIC,
                outcome=VerificationOutcome.NOT_ATTEMPTED,
                message="loop invariant verification is not implemented yet",
                expression=expr,
            )
        )
    return tuple(rows)
