"""Enforce migration budgets and dependencies without importing broker code."""

import ast
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".css"}


def imports(source: str) -> list[str]:
    result: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            result.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            result.append(node.module)
    return result


def inspect_source(
    path: str, source: str, budget: dict[str, int], legacy: set[str] | None = None
) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []
    lines = len(source.splitlines())
    if lines > 150:
        warnings.append(f"{path}: {lines} lines; preferred limit is 150")
    limit = max(200, budget.get(path, 200))
    if lines > limit:
        problems.append(f"{path}: {lines} lines exceeds allowed {limit}")
    if not path.endswith(".py"):
        return problems, warnings
    try:
        modules = imports(source)
    except SyntaxError as error:
        problems.append(f"{path}: invalid Python: {error.msg}")
        return problems, warnings
    old = legacy or set()
    for module in modules:
        if module == "MetaTrader5" and not path.startswith("integrations/mt5/gateway/"):
            if path not in old:
                problems.append(f"{path}: native MT5 import outside gateway")
        forbidden: tuple[str, ...] = ()
        if path.startswith("core/strategies/"):
            forbidden = ("apps", "integrations", "shared.persistence", "core.execution")
        elif path.startswith("apps/api/"):
            forbidden = ("apps.worker", "integrations.mt5.gateway")
        elif path.startswith("core/"):
            forbidden = ("apps", "integrations", "shared.persistence")
        if any(module == item or module.startswith(item + ".") for item in forbidden):
            problems.append(f"{path}: dependency boundary violation: {module}")
    return problems, warnings


def check(root: Path = ROOT) -> tuple[list[str], list[str]]:
    baseline: dict[str, Any] = json.loads((root / "architecture-baseline.json").read_text())
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
    paths = {root / path for path in tracked if path}
    for directory in ["apps", "core", "shared", "integrations", "tests"]:
        paths.update((root / directory).rglob("*.py"))
    paths.add(root / "scripts/check_architecture.py")
    problems, warnings = [], []
    for path in sorted(paths):
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        name = path.relative_to(root).as_posix()
        errors, notices = inspect_source(
            name, path.read_text(), baseline["line_limits"], set(baseline["native_mt5_imports"])
        )
        problems.extend(errors)
        warnings.extend(notices)
    return problems, warnings


def main() -> int:
    problems, warnings = check()
    for message in warnings:
        print(f"WARNING {message}")
    for message in problems:
        print(f"ERROR {message}")
    print(f"Architecture: {len(problems)} errors, {len(warnings)} size warnings")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
