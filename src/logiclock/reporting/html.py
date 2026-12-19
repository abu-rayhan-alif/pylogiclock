"""HTML report formatters for CLI output."""

from __future__ import annotations

import html
from datetime import datetime, timezone
from logiclock.core.verification_model import VerificationFinding

__all__ = [
    "format_validate_findings_html",
    "format_verify_findings_html",
]


def format_validate_findings_html(
    *,
    title: str,
    findings: list[dict[str, str]],
) -> str:
    rows = []
    for row in findings:
        sev = html.escape(row.get("severity", ""))
        rows.append(
            "<tr>"
            f"<td class='sev-{sev}'>{sev}</td>"
            f"<td>{html.escape(row.get('code', ''))}</td>"
            f"<td>{html.escape(row.get('rule_id', ''))}</td>"
            f"<td>{html.escape(row.get('message', ''))}</td>"
            f"<td>{html.escape(row.get('path', ''))}</td>"
            f"<td>{html.escape(row.get('line', ''))}</td>"
            "</tr>"
        )
    body = (
        "\n".join(rows)
        if rows
        else "<tr><td colspan='6'>No findings</td></tr>"
    )
    return _page(
        title=title,
        subtitle="validate",
        table_head=(
            "<th>Severity</th><th>Code</th><th>Rule</th>"
            "<th>Message</th><th>Path</th><th>Line</th>"
        ),
        table_body=body,
    )


def format_verify_findings_html(
    *,
    module: str,
    function: str,
    findings: tuple[VerificationFinding, ...],
) -> str:
    rows = []
    for f in findings:
        ce = ""
        if f.counterexample:
            ce = ", ".join(f"{k}={v}" for k, v in f.counterexample)
        rows.append(
            "<tr>"
            f"<td>{html.escape(f.property_id)}</td>"
            f"<td>{html.escape(f.channel.value)}</td>"
            f"<td class='out-{html.escape(f.outcome.value)}'>"
            f"{html.escape(f.outcome.value)}</td>"
            f"<td>{html.escape(f.message)}</td>"
            f"<td>{html.escape(f.expression or '')}</td>"
            f"<td>{html.escape(ce)}</td>"
            "</tr>"
        )
    body = (
        "\n".join(rows)
        if rows
        else "<tr><td colspan='6'>No properties checked</td></tr>"
    )
    subtitle = html.escape(f"{function} @ {module}")
    return _page(
        title="logiclock verify",
        subtitle=subtitle,
        table_head=(
            "<th>Property</th><th>Channel</th><th>Outcome</th>"
            "<th>Message</th><th>Expression</th><th>Counterexample</th>"
        ),
        table_body=body,
    )


def _page(
    *,
    title: str,
    subtitle: str,
    table_head: str,
    table_body: str,
) -> str:
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>{html.escape(title)}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
    h1 {{ font-size: 1.25rem; }}
    .meta {{ color: #555; margin-bottom: 1rem; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{
      border: 1px solid #ccc; padding: 0.4rem 0.6rem; text-align: left;
    }}
    th {{ background: #f4f4f4; }}
    .sev-error, .out-refuted {{ color: #b00020; font-weight: 600; }}
    .sev-warning, .out-unknown {{ color: #9a6700; }}
    .sev-info, .out-not_attempted {{ color: #555; }}
    .out-proved {{ color: #0d7d3d; font-weight: 600; }}
  </style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p class="meta">{html.escape(subtitle)} · generated {generated}</p>
  <table>
    <thead><tr>{table_head}</tr></thead>
    <tbody>
{table_body}
    </tbody>
  </table>
</body>
</html>
"""
