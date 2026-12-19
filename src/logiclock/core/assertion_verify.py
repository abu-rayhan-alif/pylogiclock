"""``assert`` statement checks against ``requires`` (Z3 subset)."""

from __future__ import annotations

import ast
import inspect
import textwrap
from collections.abc import Callable
from typing import Any

from logiclock.core.smt_bridge import (
    SmtBridgeError,
    Z3Unavailable,
    check_entailment,
)
from logiclock.core.verification_model import (
    VerificationChannel,
    VerificationFinding,
    VerificationOutcome,
)

__all__ = ["findings_for_assertions"]


def findings_for_assertions(
    fn: Callable[..., Any],
    *,
    requires: list[str] | None = None,
) -> tuple[VerificationFinding, ...]:
    """Check each ``assert`` test is implied by ``requires`` when possible."""
    asserts = _assert_expressions(fn)
    if not asserts:
        return ()
    hypothesis = list(requires or [])
    rows: list[VerificationFinding] = []
    for i, expr in enumerate(asserts):
        prop_id = f"assert[{i}]"
        try:
            res = check_entailment(hypothesis, expr)
        except Z3Unavailable as exc:
            rows.append(
                VerificationFinding(
                    property_id=prop_id,
                    channel=VerificationChannel.STATIC,
                    outcome=VerificationOutcome.NOT_ATTEMPTED,
                    message=str(exc),
                    expression=expr,
                )
            )
            continue
        except SmtBridgeError as exc:
            rows.append(
                VerificationFinding(
                    property_id=prop_id,
                    channel=VerificationChannel.STATIC,
                    outcome=VerificationOutcome.UNKNOWN,
                    message=str(exc),
                    expression=expr,
                )
            )
            continue
        if res.holds is True:
            msg = (
                "assert is implied by requires"
                if hypothesis
                else "assert is valid (tautology under integers)"
            )
            rows.append(
                VerificationFinding(
                    property_id=prop_id,
                    channel=VerificationChannel.STATIC,
                    outcome=VerificationOutcome.PROVED,
                    message=msg,
                    expression=expr,
                )
            )
        elif res.holds is False:
            ce = None
            if res.counterexample:
                ce = tuple(sorted(res.counterexample.items()))
            rows.append(
                VerificationFinding(
                    property_id=prop_id,
                    channel=VerificationChannel.STATIC,
                    outcome=VerificationOutcome.REFUTED,
                    message=(
                        "assert can fail while requires hold"
                        if hypothesis
                        else "assert can fail"
                    ),
                    expression=expr,
                    counterexample=ce,
                )
            )
        else:
            rows.append(
                VerificationFinding(
                    property_id=prop_id,
                    channel=VerificationChannel.STATIC,
                    outcome=VerificationOutcome.UNKNOWN,
                    message="solver returned unknown",
                    expression=expr,
                )
            )
    return tuple(rows)


def _assert_expressions(fn: Callable[..., Any]) -> list[str]:
    try:
        source = textwrap.dedent(inspect.getsource(fn))
        tree = ast.parse(source)
    except Exception:
        return []
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert) and node.test is not None:
            try:
                out.append(ast.unparse(node.test))
            except Exception:
                continue
    return out
