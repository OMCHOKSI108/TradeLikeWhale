from backtester.__main__ import main


def test_tlw_backtest_luxalgo_uses_the_single_file_simple_bundle_cli(monkeypatch):
    captured = {}

    def fake_main(strategy_id, argv, **kwargs):
        captured.update(strategy_id=strategy_id, argv=argv, kwargs=kwargs)
        return 7

    monkeypatch.setattr("backtester.simple.strategy_cli.main", fake_main)

    assert main(["backtest", "Luxalgo", "--symbol", "XAUTUSD", "--timeframe", "15min"]) == 7
    assert captured == {
        "strategy_id": "Luxalgo",
        "argv": ["--symbol", "XAUTUSD", "--timeframe", "15min"],
        "kwargs": {
            "symbol": "XAUTUSD",
            "timeframe": "5min",
            "prog": "tlw backtest Luxalgo",
        },
    }
