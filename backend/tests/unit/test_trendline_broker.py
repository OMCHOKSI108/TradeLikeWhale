"""Broker physics: lot step, min-lot guardrail, margin and shared risk."""

import pandas as pd
import pytest

from strategies.TrendlineBreakTrendVol.python import broker
from strategies.TrendlineBreakTrendVol.python.breaker import DrawdownBreaker
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.presets import build_monthly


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
