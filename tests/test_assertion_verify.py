"""Assertion verification with Z3."""

import pytest

from logiclock.core.assertion_verify import findings_for_assertions
from logiclock.core.verification_model import VerificationOutcome
from logiclock.decorators import logic_lock

z3 = pytest.importorskip("z3")


def test_assert_implied_by_requires_proved() -> None:
    @logic_lock("x", requires=["n > 0"])
    def f(n: int) -> int:
        assert n > 0
        return n

    rows = findings_for_assertions(f, requires=["n > 0"])
    assert rows[0].outcome == VerificationOutcome.PROVED


def test_assert_stronger_than_requires_refuted() -> None:
    @logic_lock("x", requires=["n >= 0"])
    def g(n: int) -> int:
        assert n > 0
        return n

    rows = findings_for_assertions(g, requires=["n >= 0"])
    assert rows[0].outcome == VerificationOutcome.REFUTED
