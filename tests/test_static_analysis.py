"""Static decorator vs AST condition checks."""

from pathlib import Path

from logiclock.core.rule_usage import RuleUsageSite
from logiclock.core.static_analysis import findings_decorator_conditions_vs_ast

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_checkout_example_conditions_match_ast() -> None:
    mod = (
        Path(__file__).resolve().parents[1]
        / "examples"
        / "django_shop"
        / "shop"
        / "services"
        / "checkout.py"
    )
    site = RuleUsageSite(
        rule_id="checkout_discount",
        result_declared="discount_applied",
        file=str(mod),
        line=11,
        qualname="calculate_discount",
        conditions_declared=(
            "user.is_premium",
            "cart.total >= 100",
        ),
    )
    findings = findings_decorator_conditions_vs_ast(site)
    assert findings == []


def test_missing_ast_condition_reported() -> None:
    path = FIXTURES / "static" / "condition_mismatch.py"
    site = RuleUsageSite(
        rule_id="r1",
        result_declared=None,
        file=str(path),
        line=8,
        qualname="apply_rule",
        conditions_declared=("user.is_premium", "cart.total > 999"),
    )
    findings = findings_decorator_conditions_vs_ast(site)
    codes = {f.code for f in findings}
    assert "DECORATOR_CONDITION_NOT_IN_AST" in codes
    assert any("cart.total > 999" in f.message for f in findings)


def test_omitted_decorator_conditions_skips_static_check() -> None:
    path = FIXTURES / "sample_module.py"
    site = RuleUsageSite(
        rule_id="premium_discount",
        result_declared=None,
        file=str(path),
        line=5,
        qualname="apply_discount",
        conditions_declared=None,
    )
    assert findings_decorator_conditions_vs_ast(site) == []
