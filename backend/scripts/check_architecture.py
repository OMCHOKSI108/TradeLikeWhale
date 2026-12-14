"""Validate source boundaries, file sizes, and reproducible notebook exports."""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".css"}
IGNORED = {".git", "node_modules", ".next", ".venv", "venv", "__pycache__"}


def imports(source: str) -> list[str]:
    result: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            result.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            result.append(node.module)
    return result


def inspect_source(
    path: str,
    source: str,
    _budget: dict[str, int] | None = None,
    *,
    generated: bool = False,
) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []
    lines = len(source.splitlines())
    if lines > 150 and not generated:
        warnings.append(f"{path}: {lines} lines; preferred limit is 150")
    if lines > 200 and not generated:
        problems.append(f"{path}: {lines} lines exceeds hard limit 200")
    if not path.endswith(".py"):
        return problems, warnings
    try:
        modules = imports(source)
    except SyntaxError as error:
        return problems + [f"{path}: invalid Python: {error.msg}"], warnings
    for module in modules:
        if module == "MetaTrader5" and not path.startswith("backend/brokers/mt5/gateway/"):
            problems.append(f"{path}: native MT5 import outside gateway")
        forbidden: tuple[str, ...] = ()
        if path.startswith("backend/core/strategies/"):
            forbidden = (
                "backend.api",
                "backend.worker",
                "backend.brokers",
                "integrations",
                "backend.shared.persistence",
                "backend.core.execution",
                "fastapi",
                "sqlalchemy",
                "redis",
            )
        elif path.startswith("backend/api/"):
            forbidden = ("backend.worker", "integrations")
        elif path.startswith("backend/worker/research/"):
            forbidden = ("backend.worker.trading", "integrations")
        elif path.startswith("backend/core/"):
            forbidden = (
                "backend.api",
                "backend.worker",
                "backend.brokers",
                "integrations",
                "backend.shared.persistence",
            )
        if any(module == item or module.startswith(item + ".") for item in forbidden):
            problems.append(f"{path}: dependency boundary violation: {module}")
    return problems, warnings


def check(root: Path = ROOT) -> tuple[list[str], list[str]]:
    from backend.scripts.export_notebooks import rendered_exports, verify

    exports = rendered_exports(root)
    problems = [
        f"{name}: generated export differs from canonical notebook" for name in verify(root)
    ]
    warnings: list[str] = []
    for path in sorted(root.rglob("*")):
        if any(part in IGNORED for part in path.relative_to(root).parts):
            continue
        if not path.is_file() or path.suffix not in SUFFIXES:
            continue
        name = path.relative_to(root).as_posix()
        errors, notices = inspect_source(name, path.read_text(), generated=name in exports)
        problems.extend(errors)
        warnings.extend(notices)
    for retired in [
        "server",
        "trading_backend",
        "trading_frontend",
        "dashboard.py",
        "backtesting_dashboard",
    ]:
        if (root / retired).exists():
            problems.append(f"Duplicate runtime exists: {retired}")
    return problems, warnings


def main() -> int:
    problems, warnings = check()
    for message in warnings:
        print(f"WARNING {message}")
    for message in problems:
        print(f"ERROR {message}")
    print(f"Architecture: {len(problems)} errors, {len(warnings)} preferred-size warnings")
    return int(bool(problems))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
