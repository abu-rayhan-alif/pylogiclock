"""HTML report formatter tests."""

from logiclock.core.verification_model import (
    VerificationChannel,
    VerificationFinding,
    VerificationOutcome,
)
from logiclock.reporting.html import (
    format_validate_findings_html,
    format_verify_findings_html,
)


def test_validate_html_escapes_and_includes_rows() -> None:
    html = format_validate_findings_html(
        title="t",
        findings=[
            {
                "severity": "error",
                "code": "X",
                "rule_id": "r",
                "message": "<script>",
                "path": "p",
                "line": "1",
            }
        ],
    )
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "DECORATOR" not in html
    assert "X" in html


def test_verify_html_includes_outcome() -> None:
    html = format_verify_findings_html(
        module="m.py",
        function="f",
        findings=(
            VerificationFinding(
                property_id="ensures[0]",
                channel=VerificationChannel.SYMBOLIC,
                outcome=VerificationOutcome.PROVED,
                message="ok",
                expression="result >= 0",
            ),
        ),
    )
    assert "proved" in html
    assert "result &gt;= 0" in html or "result >= 0" in html
