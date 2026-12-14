"""Every persisted backtest report must answer two fee regimes.

Delta Exchange charges a percentage taker fee (and taxes on top of it), while
the MT5/ECN profile charges a per-lot commission. A single simulation cannot
answer both, so a report stores one result block per regime.
"""

from dataclasses import replace
from types import SimpleNamespace

from backend.tests.unit.backtest_support import config
from backtester.costs import load_cost_profile
from backtester.fee_regimes import FEE_REGIMES, config_for, metrics_by_regime
from backtester.report import render_markdown


def test_regimes_cover_broker_trading_fees_and_delta_fees():
    assert [regime.key for regime in FEE_REGIMES] == ["trading_fees", "delta_fees_taxes"]
    assert [regime.profile for regime in FEE_REGIMES] == ["mt5", "delta"]
    trading, delta = FEE_REGIMES
    assert trading.costs() == _costs("mt5")
    assert delta.costs() == _costs("delta")
    assert "Delta" in delta.label


def test_regime_config_swaps_only_costs_and_profile():
    primary = replace(config(), cost_profile="paper", costs=replace(config().costs, delay_bars=2))
    switched = config_for(primary, FEE_REGIMES[1])

    assert switched.symbol == primary.symbol
    assert switched.timeframe == primary.timeframe
    assert switched.strategy == primary.strategy
    assert switched.risk == primary.risk
    assert switched.cost_profile == "delta"
    assert switched.costs.commission_per_lot == 0.0
    assert switched.costs.spread_bps == 5.0
    assert switched.costs.delay_bars == 2


def test_matching_profile_reuses_the_primary_run_without_rerunning():
    primary = SimpleNamespace(
        config=replace(config(), cost_profile="delta", costs=_costs("delta")),
        metrics={"net_profit": 111.0},
    )
    calls = []

    def runner(cfg, calendar):
        calls.append((cfg.cost_profile, calendar))
        return SimpleNamespace(metrics={"net_profit": 222.0})

    blocks = metrics_by_regime(primary, "crypto", runner)

    assert [block["cost_profile"] for block in blocks] == ["mt5", "delta"]
    assert blocks[1]["metrics"]["net_profit"] == 111.0
    assert blocks[0]["metrics"]["net_profit"] == 222.0
    assert calls == [("mt5", "crypto")]


def test_non_matching_primary_profile_reruns_both_regimes():
    primary = SimpleNamespace(config=config(), metrics={"net_profit": 1.0})
    calls = []

    def runner(cfg, calendar):
        calls.append(cfg.cost_profile)
        return SimpleNamespace(metrics={"net_profit": 5.0})

    blocks = metrics_by_regime(primary, "fx", runner)

    assert calls == ["mt5", "delta"]
    assert [block["key"] for block in blocks] == ["trading_fees", "delta_fees_taxes"]


def test_markdown_renders_one_section_per_regime():
    report = {
        "strategy": "Demo",
        "symbol": "BTCUSD",
        "timeframe": "1hr",
        "metrics": {"net_profit": 10.0, "total_trades": 2},
        "fee_regimes": [
            {
                "key": "trading_fees",
                "label": "Trading fees (MT5/ECN profile)",
                "cost_profile": "mt5",
                "metrics": {"net_profit": 10.0, "total_trades": 2},
            },
            {
                "key": "delta_fees_taxes",
                "label": "Delta Exchange fees & taxes (Delta profile)",
                "cost_profile": "delta",
                "metrics": {"net_profit": -4.0, "total_trades": 2},
            },
        ],
    }

    output = render_markdown(report)

    assert "## Results — Trading fees (MT5/ECN profile)" in output
    assert "## Results — Delta Exchange fees & taxes (Delta profile)" in output
    assert "| net_profit | 10.0 |" in output
    assert "| net_profit | -4.0 |" in output
    assert output.index("Trading fees (MT5/ECN") < output.index("Delta Exchange fees")


def _costs(profile):
    from backtester.config import Costs

    return Costs(**load_cost_profile(profile))


def test_write_reports_emits_both_fee_regime_sections(tmp_path, monkeypatch):
    import json

    from backend.tests.unit.backtest_support import make_frame
    from backtester.engine import run
    from backtester.report import write_reports

    result = run(config(), frame=make_frame(420))
    blocks = [
        {
            "key": regime.key,
            "label": regime.label,
            "cost_profile": regime.profile,
            "metrics": {"net_profit": 1.0},
        }
        for regime in FEE_REGIMES
    ]
    monkeypatch.setattr("backtester.report.metrics_by_regime", lambda *a, **k: blocks)

    paths = write_reports(result, "crypto", name="regimes", output_dir=tmp_path, fee_regimes=True)

    body = open(paths["markdown"]).read()
    assert body.count("## Results —") == 2
    document = json.loads(open(paths["report"]).read())
    assert [block["key"] for block in document["fee_regimes"]] == [
        "trading_fees",
        "delta_fees_taxes",
    ]
