"""Contract verification tests."""

import importlib.util
from pathlib import Path

import pytest

from logiclock.core.contract_verify import verify_callable_contracts
from logiclock.core.verification_model import VerificationOutcome
from logiclock.decorators import get_rule_metadata, logic_lock

z3 = pytest.importorskip("z3")


def _load_withdraw():
    path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "verification"
        / "withdraw.py"
    )
    spec = importlib.util.spec_from_file_location("withdraw_fix", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.withdraw


def test_withdraw_ensures_proved_under_requires() -> None:
    fn = _load_withdraw()
    meta = get_rule_metadata(fn)
    findings = verify_callable_contracts(
        fn,
        requires=meta.get("requires"),
        ensures=meta.get("ensures"),
    )
    by_id = {f.property_id: f for f in findings}
    assert by_id["ensures[0]"].outcome == VerificationOutcome.PROVED


def test_multi_return_same_ensures_proved() -> None:
    @logic_lock(
        "xfer",
        requires=["amount > 0", "balance >= amount"],
        ensures=["result >= 0"],
    )
    def xfer(balance: int, amount: int) -> int:
        if amount > balance:
            return balance - amount
        return balance - amount

    findings = verify_callable_contracts(
        xfer,
        requires=["amount > 0", "balance >= amount"],
        ensures=["result >= 0"],
    )
    ens = [f for f in findings if f.property_id == "ensures[0]"][0]
    assert ens.outcome == VerificationOutcome.PROVED


def test_broken_postcondition_refuted() -> None:
    @logic_lock("x", requires=["amount > 0"], ensures=["result < 0"])
    def bad(amount: int) -> int:
        return amount

    findings = verify_callable_contracts(
        bad,
        requires=["amount > 0"],
        ensures=["result < 0"],
    )
    ens = [f for f in findings if f.property_id == "ensures[0]"][0]
    assert ens.outcome == VerificationOutcome.REFUTED
    assert ens.counterexample is not None
