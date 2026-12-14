import ast
from pathlib import Path


def test_public_api_never_constructs_a_trader_or_imports_a_terminal():
    for path in Path("backend/api").rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert all(alias.name != "MetaTrader5" for alias in node.names)
            if isinstance(node, ast.ImportFrom):
                assert not (node.module or "").startswith(
                    ("backend.worker", "backend.brokers.mt5.gateway")
                )
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {"MT5Trader", "TradingRuntime"}
