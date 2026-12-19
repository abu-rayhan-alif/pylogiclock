"""Static discovery of ``logic_lock`` sites from Python source (no import)."""

from __future__ import annotations

import ast
from pathlib import Path

from logiclock.core.rule_usage import RuleUsageSite
from logiclock.core.scanner import DEFAULT_EXCLUDES, _iter_python_files

__all__ = [
    "collect_rule_usage_sites",
    "discover_rule_usage_sites",
    "extract_logic_lock_decorator_info",
]


def discover_rule_usage_sites(
    root: str | Path,
    *,
    excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
) -> tuple[RuleUsageSite, ...]:
    """Walk ``root`` and parse ``@logic_lock`` metadata from AST."""
    root_path = Path(root).resolve()
    sites: list[RuleUsageSite] = []
    for path in _iter_python_files(root_path, excludes=excludes):
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
        except Exception:
            continue
        if "logic_lock" not in source:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            qualname = getattr(node, "name", "<unknown>")
            for dec in node.decorator_list:
                info = extract_logic_lock_decorator_info(dec)
                if info is None:
                    continue
                rule_id, result, conditions = info
                sites.append(
                    RuleUsageSite(
                        rule_id=rule_id,
                        result_declared=result,
                        file=str(path),
                        line=int(getattr(node, "lineno", 0)),
                        qualname=qualname,
                        conditions_declared=conditions,
                    ),
                )
    return tuple(sites)


def collect_rule_usage_sites(
    *,
    root: str | Path | None = None,
    excludes: tuple[str, ...] = DEFAULT_EXCLUDES,
) -> tuple[RuleUsageSite, ...]:
    """
  Combine AST discovery under ``root`` with in-process registry sites.

  Registry entries win on duplicate (file, line, qualname, rule_id).
  """
    from logiclock.core.rule_usage import iter_rule_usage_sites

    discovered = (
        discover_rule_usage_sites(root, excludes=excludes)
        if root is not None
        else ()
    )
    registered = iter_rule_usage_sites()
    by_key: dict[tuple[str, int, str, str], RuleUsageSite] = {}
    for site in discovered:
        by_key[_site_key(site)] = site
    for site in registered:
        by_key[_site_key(site)] = site
    return tuple(by_key[k] for k in sorted(by_key))


def _site_key(site: RuleUsageSite) -> tuple[str, int, str, str]:
    return (site.file, site.line, site.qualname, site.rule_id)


def extract_logic_lock_decorator_info(
    dec: ast.AST,
) -> tuple[str, str | None, tuple[str, ...] | None] | None:
    """
    Return ``(rule_id, result, conditions)`` for a decorator node, or ``None``.

    ``conditions`` is ``None`` when the kwarg is omitted, ``()`` when ``[]``.
    """
    target = dec.func if isinstance(dec, ast.Call) else dec
    if isinstance(target, ast.Name) and target.id == "logic_lock":
        call = dec if isinstance(dec, ast.Call) else None
    elif isinstance(target, ast.Attribute) and target.attr == "logic_lock":
        call = dec if isinstance(dec, ast.Call) else None
    else:
        return None
    rule_id = _extract_rule_id(call)
    if rule_id is None:
        return None
    result: str | None = None
    conditions: tuple[str, ...] | None = None
    if call is not None:
        for kw in call.keywords:
            if kw.arg == "result" and isinstance(kw.value, ast.Constant):
                v = kw.value.value
                if isinstance(v, str):
                    result = v
            elif kw.arg == "conditions":
                conditions = _parse_string_list(kw.value)
    return (rule_id, result, conditions)


def _extract_rule_id(call: ast.Call | None) -> str | None:
    if call is None:
        return None
    if call.args and isinstance(call.args[0], ast.Constant):
        v = call.args[0].value
        if isinstance(v, str) and v.strip():
            return v.strip()
    for kw in call.keywords:
        if kw.arg in {"rule", "rule_id"} and isinstance(
            kw.value, ast.Constant
        ):
            v = kw.value.value
            if isinstance(v, str) and v.strip():
                return v.strip()
    return None


def _parse_string_list(node: ast.AST) -> tuple[str, ...]:
    if isinstance(node, ast.List):
        out: list[str] = []
        for elt in node.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                out.append(elt.value)
        return tuple(out)
    return ()
