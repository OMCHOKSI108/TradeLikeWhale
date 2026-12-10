"""Broker physics: lot step, min-lot guardrail, margin and shared risk."""

import numpy as np
import pandas as pd
import pytest

from research.backtesting.trendline import broker
from research.backtesting.trendline.breaker import DrawdownBreaker
from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.portfolio import run_portfolio
from research.backtesting.trendline.presets import build_monthly


def gold_params(**overrides) -> TrendlineParams:
    base = dict(
        exact_lot_sizing=True,
        risk_percent=1.5,
        min_lot_risk_cap_pct=3.0,
        leverage=50.0,
        contract_size=100.0,
        point=0.01,
        lot_min=0.01,
        lot_step=0.01,
        commission_per_lot_round_turn=7.0,
        initial_balance=200.0,
    )
    base.update(overrides)
    return TrendlineParams(**base)


def test_round_turn_commission_includes_both_sides_and_percent():
    gold = gold_params()
    assert broker.round_turn_commission_per_lot(gold, 2000.0) == pytest.approx(7.0)
    btc = gold_params(contract_size=1.0, commission_per_lot_round_turn=0.0, commission_pct=0.0005)
    assert broker.round_turn_commission_per_lot(btc, 100_000.0) == pytest.approx(50.0)


def test_cost_per_lot_is_price_distance_plus_commission():
    gold = gold_params()
    assert broker.cost_per_lot(2000.0, 1994.0, gold) == pytest.approx(6 * 100 + 7)


def test_min_lot_guardrail_skips_when_stop_is_too_wide_for_200_dollars():
    gold = gold_params()
    # 0.01 lot risks 6*100*0.01 + 7*0.01 = $6.07 > 3% of $200 ($6.00).
    decision = broker.size_lot(2000.0, 1994.0, 200.0, gold)
    assert decision.volume == 0.0
    assert decision.reason == "min_lot_risk"
    assert decision.risk_money > 6.0


def test_min_lot_is_taken_when_it_fits_the_cap():
    gold = gold_params()
    # 5 points wide -> 0.01 lot risks ~$5.07, inside the 3% cap.
    decision = broker.size_lot(2000.0, 1995.0, 200.0, gold)
    assert decision.ok
    assert decision.volume == 0.01
    assert decision.risk_money == pytest.approx(5.07)


def test_risk_sizing_floors_to_lot_step():
    gold = gold_params(risk_percent=1.0)
    # $2 budget, $5.07 per min lot -> still the min lot, never a fraction.
    decision = broker.size_lot(2000.0, 1995.0, 200.0, gold)
    assert decision.volume == 0.01
    big = gold_params(risk_percent=10.0, initial_balance=10_000.0)
    decision = broker.size_lot(2000.0, 1995.0, 10_000.0, big)
    assert decision.volume == pytest.approx(1.97, abs=0.02)


def test_margin_uses_fifty_x_and_rejects_over_leverage():
    gold = gold_params()
    margin = broker.required_margin(2000.0, 0.01, gold)
    assert margin == pytest.approx(40.0)
    assert broker.margin_allows(200.0, 0.0, margin, gold)
    # 0.05 lot needs $200 margin, so a $200 account is at 100% < 150%.
    assert not broker.margin_allows(200.0, 0.0, broker.required_margin(2000.0, 0.05, gold), gold)


def test_portfolio_risk_cap_rejects_the_second_concurrent_position():
    gold = gold_params()
    assert broker.portfolio_risk_allows(200.0, 0.0, 5.0, gold)
    # $5 already open + $5 new = $10 > 3% of $200 ($6).
    assert not broker.portfolio_risk_allows(200.0, 5.0, 5.0, gold)


def test_drawdown_breaker_pauses_until_monday():
    params = TrendlineParams(drawdown_pause_pct=0.06, drawdown_window_days=5)
    breaker = DrawdownBreaker(params)
    ts = pd.Timestamp("2025-06-04 10:00", tz="UTC")  # Wednesday
    breaker.update(ts, ts.value, 200.0)
    later = pd.Timestamp("2025-06-05 10:00", tz="UTC")
    breaker.update(later, later.value, 187.0)  # -6.5%
    assert breaker.paused
    assert breaker.pause_until_ns == pd.Timestamp("2025-06-09 00:00", tz="UTC").value
    breaker.clear_if_expired(pd.Timestamp("2025-06-09 00:05", tz="UTC").value)
    assert not breaker.paused


def test_monthly_preset_has_live_account_costs_and_filters():
    params = build_monthly("XAUUSD")
    assert params.exact_lot_sizing
    assert params.leverage == 50.0
    assert params.contract_size == 100.0
    assert params.commission_per_lot_round_turn == 7.0
    assert params.chop_filter and params.adx_min == 20.0
    assert params.min_range_atr == 1.0 and params.volume_mult == 1.1
    btc = build_monthly("BTCUSD")
    assert btc.contract_size == 1.0
    assert btc.commission_pct == 0.0005
    assert btc.leverage == 50.0


def _frame(prices: list[float], start="2025-01-06 00:00") -> pd.DataFrame:
    ts = pd.date_range(start, periods=len(prices), freq="15min", tz="UTC")
    close = np.asarray(prices, dtype=float)
    return pd.DataFrame(
        {
            "ts": ts,
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": 1000.0,
            "ask_open": close + 0.05,
            "ask_high": close + 0.55,
            "ask_low": close - 0.45,
            "ask_close": close + 0.05,
        }
    )


def test_portfolio_is_deterministic_and_shares_one_balance(monkeypatch):
    from research.backtesting.trendline import portfolio

    def fake_prepare(frame, params):
        out = frame.copy()
        out["atr_sl"] = 1.0
        out["atr_trail"] = 1.0
        out["last_ph"] = frame["high"].max()
        out["last_pl"] = frame["low"].min()
        out["signal_buy"] = False
        out["signal_sell"] = False
        out.loc[3, "signal_buy"] = True
        out.loc[6, "signal_sell"] = True
        out["warmup"] = False
        return out

    monkeypatch.setattr(portfolio, "prepare", fake_prepare)
    frames = {"XAUUSD": _frame([2000 + i for i in range(20)])}
    params = {
        "XAUUSD": build_monthly(
            "XAUUSD", rr=1.5, htf_minutes=240, min_range_atr=0.0, volume_mult=0.0
        )
    }
    first = run_portfolio(frames, params, mode="compound")
    second = run_portfolio(frames, params, mode="compound")
    assert [(t.entry_time, t.exit_time, t.net_pnl) for t in first.trades] == [
        (t.entry_time, t.exit_time, t.net_pnl) for t in second.trades
    ]
    assert first.trades
    assert all(t.symbol == "XAUUSD" for t in first.trades)
    assert first.equity_curve[-1]["balance"] == pytest.approx(
        params["XAUUSD"].initial_balance + sum(t.net_pnl for t in first.trades)
    )


def test_intramonth_drawdown_is_chronological_not_min_over_max(monkeypatch):
    """A month that only rises must report 0 drawdown, not -min/max."""
    from research.backtesting.trendline import portfolio

    def fake_prepare(frame, params):
        out = frame.copy()
        out["atr_sl"] = 1.0
        out["atr_trail"] = 1.0
        out["last_ph"] = frame["high"].max()
        out["last_pl"] = frame["low"].min()
        out["signal_buy"] = False
        out["signal_sell"] = False
        out.loc[3, "signal_buy"] = True
        out["warmup"] = False
        return out

    monkeypatch.setattr(portfolio, "prepare", fake_prepare)
    # Strictly rising prices: a long taken at bar 3 and closed at the end of the
    # month can only move the equity curve up.
    frames = {"XAUUSD": _frame([2000 + 3 * i for i in range(40)])}
    params = {
        "XAUUSD": build_monthly(
            "XAUUSD",
            rr=5.0,
            htf_minutes=240,
            min_range_atr=0.0,
            volume_mult=0.0,
            chop_filter=False,
            initial_balance=10_000.0,
        )
    }
    result = run_portfolio(frames, params, mode="compound")
    for row in result.monthly:
        assert row["max_intramonth_dd_pct"] <= 0.0
        if row["net_pnl"] >= 0 and row["trades"]:
            # Old code returned (monthly min / monthly max - 1), which reported
            # roughly -18% for this rising month. Entry costs may dip equity by
            # a few basis points, so allow a small tolerance.
            assert row["max_intramonth_dd_pct"] > -2.0
