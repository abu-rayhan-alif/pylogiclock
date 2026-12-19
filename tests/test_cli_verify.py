"""CLI tests for verify command."""

import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from logiclock.cli import app

_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text: str) -> str:
    return _ANSI_ESCAPE.sub("", text).lower()


z3 = pytest.importorskip("z3")


def test_verify_withdraw_fixture() -> None:
    mod = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "verification"
        / "withdraw.py"
    )
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "verify",
            "--module",
            str(mod),
            "--function",
            "withdraw",
            "--trusted-code",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "ensures[0]" in result.stdout
    assert "proved" in result.stdout


def test_verify_requires_trusted_code(tmp_path: Path) -> None:
    mod = tmp_path / "m.py"
    mod.write_text(
        "from logiclock.decorators import logic_lock\n"
        "@logic_lock('x', requires=['n > 0'], ensures=['result >= 0'])\n"
        "def f(n):\n    return n\n",
        encoding="utf-8",
    )
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "verify",
            "--module",
            str(mod),
            "--function",
            "f",
        ],
    )
    assert result.exit_code != 0
    assert "trusted" in _plain(result.output or "")
