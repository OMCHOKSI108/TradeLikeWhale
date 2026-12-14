"""Module entry point compatibility for the v2 backtester command."""

import backtester.__main__ as module_cli


def test_module_cli_accepts_the_backtest_subcommand(monkeypatch):
    seen: list[str] = []
    monkeypatch.setattr(module_cli, "run_cli", lambda args: seen.extend(args) or 0)
    assert module_cli.main(["backtest", "--no-write"]) == 0
    assert seen == ["--no-write"]
