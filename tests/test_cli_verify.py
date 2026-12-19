"""CLI tests for verify command."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from logiclock.cli import app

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
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "verify",
            "--module",
            "x.py",
            "--function",
            "f",
        ],
    )
    assert result.exit_code != 0
    assert "trusted-code" in result.output.lower()
