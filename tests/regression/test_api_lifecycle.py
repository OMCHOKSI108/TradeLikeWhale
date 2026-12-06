"""Run only parsed lifecycle functions; never import the MT5 application."""

import ast
import logging
import os
from pathlib import Path
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize("backend", ["server", "trading_backend"])
def test_api_startup_never_activates_trading(backend, monkeypatch):
    monkeypatch.setenv("AUTO_START_BOT", "true")
    tree = ast.parse((Path(backend) / "app.py").read_text())
    handler = next(node for node in tree.body if getattr(node, "name", "") == "startup_event")
    handler.decorator_list = []
    namespace = {
        "os": os,
        "logger": logging.getLogger("test"),
        "load_config": Mock(),
        "save_config": Mock(),
        "trader": Mock(),
        "start_watchdog": Mock(),
    }
    exec(compile(ast.Module(body=[handler], type_ignores=[]), "<startup>", "exec"), namespace)
    coroutine = namespace["startup_event"]()
    with pytest.raises(StopIteration):
        coroutine.send(None)
    namespace["load_config"].assert_not_called()
    namespace["save_config"].assert_not_called()
    namespace["trader"].start.assert_not_called()
    namespace["start_watchdog"].assert_not_called()


@pytest.mark.parametrize("backend", ["server", "trading_backend"])
def test_api_and_strategy_routes_reference_the_same_trader(backend):
    tree = ast.parse((Path(backend) / "app.py").read_text())
    constructed = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "MT5Trader"
    ]
    assert not constructed, "API must import the existing trader, not create a second one"
    assert any(
        isinstance(node, ast.ImportFrom)
        and node.module == f"{backend}.bot_engine"
        and any(alias.name == "trader" for alias in node.names)
        for node in tree.body
    )
