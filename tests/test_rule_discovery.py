"""Static rule discovery tests."""

from pathlib import Path

from logiclock.core.rule_discovery import discover_rule_usage_sites


def test_discover_conflicts_fixtures() -> None:
    root = Path(__file__).resolve().parent / "fixtures" / "conflicts"
    sites = discover_rule_usage_sites(root)
    rule_ids = {s.rule_id for s in sites}
    assert "decision_route" in rule_ids
    routes = [s for s in sites if s.rule_id == "decision_route"]
    assert len(routes) >= 2
    assert all(
        any("user.is_verified" in c for c in (s.conditions_declared or ()))
        for s in routes
    )
