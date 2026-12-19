"""Epic C skeletons: loop invariants, asserts, symbolic stub."""

import pytest

from logiclock.core.assertion_verify import findings_for_assertions
from logiclock.core.loop_invariants import findings_for_loop_invariants
from logiclock.core.symbolic_execution import symbolic_execution_findings
from logiclock.core.verification_model import VerificationOutcome
from logiclock.decorators import logic_lock


def test_loop_invariant_skeleton_not_attempted() -> None:
    rows = findings_for_loop_invariants(["i >= 0"])
    assert len(rows) == 1
    assert rows[0].outcome == VerificationOutcome.NOT_ATTEMPTED


def test_assertion_discovery_without_requires() -> None:
    pytest.importorskip("z3")

    @logic_lock("x")
    def f(n: int) -> int:
        assert n > 0
        return n

    rows = findings_for_assertions(f, requires=None)
    assert len(rows) == 1
    assert "n > 0" in (rows[0].expression or "")
    assert rows[0].outcome == VerificationOutcome.REFUTED


def test_symbolic_stub() -> None:
    @logic_lock("x")
    def g() -> None:
        return None

    rows = symbolic_execution_findings(g)
    assert rows[0].outcome == VerificationOutcome.NOT_ATTEMPTED


@pytest.mark.parametrize("expr", ["<html>", "a & b"])
def test_loop_invariants_copy_expression(expr: str) -> None:
    rows = findings_for_loop_invariants([expr])
    assert rows[0].expression == expr
