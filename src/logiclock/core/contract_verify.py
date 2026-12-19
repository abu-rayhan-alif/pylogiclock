"""MVP contract checking for simple ``return`` bodies."""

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
    sort_findings,
)

__all__ = ["verify_callable_contracts"]


def verify_callable_contracts(
    fn: Callable[..., Any],
    *,
    requires: list[str] | None,
    ensures: list[str] | None,
) -> tuple[VerificationFinding, ...]:
    """Check contract strings against a simple function body."""
    findings: list[VerificationFinding] = []
    req = list(requires or [])
    ens = list(ensures or [])
    if not req and not ens:
        return tuple()

    return_exprs: list[str]
    try:
        return_exprs = _return_expressions(fn)
    except Exception:
        return_exprs = []

    if ens and not return_exprs:
        for i, post in enumerate(ens):
            findings.append(
                VerificationFinding(
                    property_id=f"ensures[{i}]",
                    channel=VerificationChannel.SYMBOLIC,
                    outcome=VerificationOutcome.UNKNOWN,
                    message=(
                        "could not extract a single return expression "
                        "for ensures check"
                    ),
                    expression=post,
                )
            )
        return sort_findings(tuple(findings))

    for i, post in enumerate(ens):
        prop_id = f"ensures[{i}]"
        path_results: list[bool | None] = []
        last_ce: tuple[tuple[str, str], ...] | None = None
        for ret in return_exprs:
            try:
                res = check_entailment(
                    req,
                    post,
                    return_expr=ret,
                )
            except Z3Unavailable as exc:
                findings.append(
                    VerificationFinding(
                        property_id=prop_id,
                        channel=VerificationChannel.SYMBOLIC,
                        outcome=VerificationOutcome.NOT_ATTEMPTED,
                        message=str(exc),
                        expression=post,
                    )
                )
                path_results = []
                break
            except SmtBridgeError as exc:
                findings.append(
                    VerificationFinding(
                        property_id=prop_id,
                        channel=VerificationChannel.SYMBOLIC,
                        outcome=VerificationOutcome.UNKNOWN,
                        message=str(exc),
                        expression=post,
                    )
                )
                path_results = []
                break
            path_results.append(res.holds)
            if res.holds is False and res.counterexample:
                last_ce = tuple(sorted(res.counterexample.items()))
        else:
            if not path_results:
                continue
            if any(h is False for h in path_results):
                findings.append(
                    VerificationFinding(
                        property_id=prop_id,
                        channel=VerificationChannel.SYMBOLIC,
                        outcome=VerificationOutcome.REFUTED,
                        message=(
                            "postcondition can be violated on some "
                            "return path"
                        ),
                        expression=post,
                        counterexample=last_ce,
                    )
                )
            elif any(h is None for h in path_results):
                findings.append(
                    VerificationFinding(
                        property_id=prop_id,
                        channel=VerificationChannel.SYMBOLIC,
                        outcome=VerificationOutcome.UNKNOWN,
                        message="solver returned unknown",
                        expression=post,
                    )
                )
            else:
                findings.append(
                    VerificationFinding(
                        property_id=prop_id,
                        channel=VerificationChannel.SYMBOLIC,
                        outcome=VerificationOutcome.PROVED,
                        message="postcondition holds on all return paths",
                        expression=post,
                    )
                )

    for i, pre in enumerate(req):
        prop_id = f"requires[{i}]"
        findings.append(
            VerificationFinding(
                property_id=prop_id,
                channel=VerificationChannel.SYMBOLIC,
                outcome=VerificationOutcome.NOT_ATTEMPTED,
                message=(
                    "precondition checked only as hypothesis for ensures "
                    "(no independent refutation in MVP)"
                ),
                expression=pre,
            )
        )

    return sort_findings(tuple(findings))


def _return_expressions(fn: Callable[..., Any]) -> list[str]:
    source = textwrap.dedent(inspect.getsource(fn))
    tree = ast.parse(source)
    fn_name = fn.__name__
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name != fn_name:
            continue
        returns: list[ast.Return] = [
            n
            for n in ast.walk(node)
            if isinstance(n, ast.Return) and n.value is not None
        ]
        if not returns:
            return []
        exprs: list[str] = []
        for ret in returns:
            try:
                exprs.append(ast.unparse(ret.value))
            except Exception:
                continue
        seen: list[str] = []
        for e in exprs:
            if e not in seen:
                seen.append(e)
        return seen
    return []
