"""Static checks: decorator metadata vs parsed implementation AST."""

from __future__ import annotations

from logiclock.core.ast_parser import FunctionLogic, parse_module_logic
from logiclock.core.condition_matcher import match_conditions
from logiclock.core.rule_usage import RuleUsageSite
from logiclock.core.rule_validator import Finding, Severity

__all__ = ["findings_decorator_conditions_vs_ast"]

_DEFAULT_MISSING_IN_AST = Severity.WARNING


def findings_decorator_conditions_vs_ast(
    site: RuleUsageSite,
    *,
    missing_in_ast: Severity = _DEFAULT_MISSING_IN_AST,
) -> list[Finding]:
    """
    Compare declared ``conditions`` on the site to ``if`` tests in source.

    Skipped when ``conditions_declared`` is ``None`` (omitted on decorator).
    """
    if site.conditions_declared is None:
        return []
    try:
        parsed = parse_module_logic(site.file, decorated_only=False)
    except Exception as exc:
        return [
            Finding(
                severity=Severity.WARNING,
                code="AST_PARSE_FAILED",
                message=(
                    f"Could not parse module for static condition check: {exc}"
                ),
                rule_id=site.rule_id,
            ),
        ]
    fn = _function_at_site(parsed.functions, site.qualname, site.line)
    if fn is None:
        return [
            Finding(
                severity=Severity.WARNING,
                code="AST_FUNCTION_NOT_FOUND",
                message=(
                    f"Could not locate function {site.qualname!r} at line "
                    f"{site.line} for static condition check."
                ),
                rule_id=site.rule_id,
            ),
        ]
    code_conditions = [dp.condition_source for dp in fn.decision_points]
    decl = list(site.conditions_declared)
    match = match_conditions(decl, code_conditions)
    findings: list[Finding] = []
    for miss in match.missing_schema_conditions:
        hint = ""
        if miss.suggested_code_condition is not None:
            hint = (
                " Closest AST condition: "
                f"{miss.suggested_code_condition!r}."
            )
        findings.append(
            Finding(
                severity=missing_in_ast,
                code="DECORATOR_CONDITION_NOT_IN_AST",
                message=(
                    "Decorator condition "
                    f"{miss.schema_condition!r} not found in function "
                    f"``if`` tests.{hint}"
                ),
                rule_id=site.rule_id,
            ),
        )
    return findings


def _function_at_site(
    functions: tuple[FunctionLogic, ...],
    qualname: str,
    line: int,
) -> FunctionLogic | None:
    at_line = [f for f in functions if f.line == line]
    if len(at_line) == 1:
        return at_line[0]
    by_name = [f for f in functions if f.name == qualname and f.line == line]
    if len(by_name) == 1:
        return by_name[0]
    by_name_only = [f for f in functions if f.name == qualname]
    if len(by_name_only) == 1:
        return by_name_only[0]
    return None
