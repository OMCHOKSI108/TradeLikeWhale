"""Inspect contracts without importing applications that could start a broker."""

import ast
from pathlib import Path


def routes(directory):
    result = set()
    for path in Path(directory).glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute):
                    if decorator.func.attr in {"get", "post", "patch", "delete", "put"}:
                        result.add((decorator.func.attr, ast.literal_eval(decorator.args[0])))
    return result


def test_backend_route_parity():
    assert routes("server") == routes("trading_backend")


def test_dashboard_contracts_remain_available():
    required = {
        ("post", "/token"),
        ("post", "/control"),
        ("get", "/stats"),
        ("get", "/config"),
        ("post", "/config"),
        ("get", "/health"),
        ("post", "/trade/close"),
        ("post", "/api/emergency-stop"),
        ("get", "/history/trades"),
        ("get", "/notifications"),
        ("get", "/strategies"),
        ("get", "/symbols"),
    }
    assert required <= routes("trading_backend")
