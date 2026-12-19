"""Restricted expression parsing and Z3 encoding."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Any

__all__ = [
    "SmtBridgeError",
    "Z3Unavailable",
    "check_entailment",
    "parse_bool_expr",
]


class SmtBridgeError(ValueError):
    """Expression outside the supported SMT subset."""


class Z3Unavailable(SmtBridgeError):
    """Optional z3-solver package is not installed."""


@dataclass(frozen=True)
class EntailmentResult:
    holds: bool | None
    counterexample: dict[str, str] | None


def parse_bool_expr(
    expr: str,
    *,
    env: dict[str, Any],
) -> Any:
    """Parse ``expr`` to a Z3 bool using names from ``env``."""
    z3, _, BoolRef = _load_z3()
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise SmtBridgeError(f"invalid expression: {expr!r}") from exc
    return _emit_bool(tree.body, env, z3, BoolRef)


def check_entailment(
    hypothesis: list[str],
    conclusion: str,
    *,
    return_expr: str | None = None,
) -> EntailmentResult:
    """
    If ``hypothesis`` all hold, does ``conclusion`` hold?

    ``conclusion`` may use ``result`` when ``return_expr`` is provided.
    """
    z3, Int, BoolRef = _load_z3()
    solver = z3.Solver()
    symbols: dict[str, Any] = {}
    for name in _collect_names(hypothesis, conclusion, return_expr):
        if name == "result":
            continue
        symbols[name] = Int(name)

    env = dict(symbols)
    if return_expr is not None:
        env["result"] = _emit_int(
            ast.parse(return_expr.strip(), mode="eval").body,
            symbols,
            z3,
            Int,
        )
    for hyp in hypothesis:
        solver.add(parse_bool_expr(hyp, env=env))
    concl = parse_bool_expr(conclusion, env=env)
    solver.add(z3.Not(concl))
    res = solver.check()
    if res == z3.sat:
        model = solver.model()
        ce = {
            str(d.name()): model[d].as_string()
            for d in model.decls()
        }
        return EntailmentResult(holds=False, counterexample=ce)
    if res == z3.unsat:
        return EntailmentResult(holds=True, counterexample=None)
    return EntailmentResult(holds=None, counterexample=None)


def _load_z3() -> tuple[Any, Any, Any]:
    try:
        import z3
    except ImportError as exc:
        raise Z3Unavailable(
            "install optional verification extra: "
            "pip install 'pylogiclock[verification]'"
        ) from exc
    return z3, z3.Int, z3.BoolRef


def _collect_names(
    hypothesis: list[str],
    conclusion: str,
    return_expr: str | None,
) -> set[str]:
    names: set[str] = set()
    for text in [*hypothesis, conclusion]:
        names |= _names_in_expr(text)
    if return_expr:
        names |= _names_in_expr(return_expr)
    names.discard("result")
    return names


def _names_in_expr(expr: str) -> set[str]:
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        return set()
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
    return out


def _emit_bool(node: ast.AST, env: dict[str, Any], z3: Any, _: Any) -> Any:
    if isinstance(node, ast.Compare):
        if len(node.ops) != 1 or len(node.comparators) != 1:
            raise SmtBridgeError("chained comparisons not supported")
        left = _emit_val(node.left, env, z3)
        right = _emit_val(node.comparators[0], env, z3)
        return _cmp(node.ops[0], left, right, z3)
    if isinstance(node, ast.BoolOp):
        vals = [_emit_bool(v, env, z3, _) for v in node.values]
        if isinstance(node.op, ast.And):
            return z3.And(*vals)
        if isinstance(node.op, ast.Or):
            return z3.Or(*vals)
        raise SmtBridgeError("unsupported bool op")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return z3.Not(_emit_bool(node.operand, env, z3, _))
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise SmtBridgeError(f"unknown name {node.id!r}")
        val = env[node.id]
        if _is_int_sort(val):
            return val != 0
        return val
    raise SmtBridgeError(f"unsupported bool expression: {type(node).__name__}")


def _emit_val(node: ast.AST, env: dict[str, Any], z3: Any) -> Any:
    if isinstance(node, ast.Constant) and isinstance(
        node.value, (int, bool)
    ):
        return z3.IntVal(int(node.value))
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise SmtBridgeError(f"unknown name {node.id!r}")
        return env[node.id]
    if isinstance(node, ast.BinOp):
        return _emit_int(node, env, z3, z3.Int)
    raise SmtBridgeError(f"unsupported value: {type(node).__name__}")


def _emit_int(node: ast.AST, env: dict[str, Any], z3: Any, Int: Any) -> Any:
    if isinstance(node, ast.Name):
        if node.id not in env:
            env[node.id] = Int(node.id)
        return env[node.id]
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return z3.IntVal(node.value)
    if isinstance(node, ast.BinOp):
        left = _emit_int(node.left, env, z3, Int)
        right = _emit_int(node.right, env, z3, Int)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        raise SmtBridgeError("unsupported arithmetic op")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_emit_int(node.operand, env, z3, Int)
    raise SmtBridgeError(f"unsupported int expr: {type(node).__name__}")


def _cmp(op: ast.cmpop, left: Any, right: Any, z3: Any) -> Any:
    if isinstance(op, ast.Lt):
        return left < right
    if isinstance(op, ast.LtE):
        return left <= right
    if isinstance(op, ast.Gt):
        return left > right
    if isinstance(op, ast.GtE):
        return left >= right
    if isinstance(op, ast.Eq):
        return left == right
    if isinstance(op, ast.NotEq):
        return left != right
    raise SmtBridgeError("unsupported comparison")


def _is_int_sort(val: Any) -> bool:
    if hasattr(val, "sort"):
        return str(val.sort()) == "Int"
    return False
