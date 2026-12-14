from backend.scripts.check_architecture import inspect_source


def test_strategy_cannot_import_execution_or_broker():
    problems, _ = inspect_source(
        "backend/core/strategies/example.py", "from backend.core.execution import activation\n", {}
    )
    assert any("boundary" in problem for problem in problems)


def test_api_cannot_import_worker_or_mt5():
    for text in ["import MetaTrader5\n", "from backend.worker import trading\n"]:
        problems, _ = inspect_source("backend/api/routes/orders.py", text, {})
        assert problems


def test_hard_limit_and_preferred_limit():
    problems, warnings = inspect_source("core/sample.py", "# comment\n" * 201, {})
    assert problems
    assert warnings
    problems, warnings = inspect_source("core/sample.py", "# comment\n" * 151, {})
    assert not problems
    assert warnings


def test_ordinary_sources_have_no_legacy_size_exemption():
    problems, _ = inspect_source("legacy.py", "# comment\n" * 202, {"legacy.py": 201})
    assert problems
    problems, _ = inspect_source("legacy.py", "# comment\n" * 200, {"legacy.py": 201})
    assert not problems
    assert inspect_source("legacy.py", "# comment\n" * 201, {"legacy.py": 999})[0]


def test_only_gateway_can_import_native_mt5():
    text = "import MetaTrader5 as mt5\n"
    assert inspect_source("backend/brokers/mt5/gateway/session.py", text, {})[0] == []
    assert inspect_source("backend/core/execution/orders.py", text, {})[0]
