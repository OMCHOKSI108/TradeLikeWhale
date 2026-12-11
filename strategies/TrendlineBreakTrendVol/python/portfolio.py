"""Shared-equity portfolio simulation for a small live account.

XAUUSD and BTCUSD run as two EA instances on one $200 account. They share the
balance, the margin pool, the simultaneous-risk cap and the drawdown circuit
breaker, exactly as two charts on one MT5 login would.

Two capital modes:

``compound``
    Profits stay in the account, so lot sizes grow with equity.
``fixed_monthly``
    At each UTC month boundary every position is closed at its last mark and
    the balance is reset to the starting cash (profits withdrawn, losses
    topped up). This measures monthly cash-flow stability rather than
    geometric compounding.

The module never touches a broker: it consumes local bid/ask frames.
"""

import pandas as pd

from strategies.TrendlineBreakTrendVol.python.bar import Bar as _Bar  # noqa: F401
from strategies.TrendlineBreakTrendVol.python.breaker import DrawdownBreaker
from strategies.TrendlineBreakTrendVol.python.execution import close_position
from strategies.TrendlineBreakTrendVol.python.models import PortfolioResult
from strategies.TrendlineBreakTrendVol.python.params import TrendlineParams
from strategies.TrendlineBreakTrendVol.python.partial import maybe_partial as _maybe_partial  # noqa: F401
from strategies.TrendlineBreakTrendVol.python.portfolio_execution import process_group as _process_group
from strategies.TrendlineBreakTrendVol.python.portfolio_reporting import monthly_rows as _monthly_rows
from strategies.TrendlineBreakTrendVol.python.portfolio_state import PortfolioState as _State
from strategies.TrendlineBreakTrendVol.python.signals import prepare


def run_portfolio(
    frames: dict[str, pd.DataFrame],
    params: dict[str, TrendlineParams],
    *,
    mode: str = "compound",
    reset_balance: float | None = None,
    prepared: dict[str, pd.DataFrame] | None = None,
) -> PortfolioResult:
    """Simulate every symbol against one shared account balance."""
    if mode not in {"compound", "fixed_monthly"}:
        raise ValueError("mode must be 'compound' or 'fixed_monthly'")
    prepared = prepared or {}
    states: dict[str, _State] = {}
    events: list[tuple[int, str, int]] = []
    for symbol, frame in frames.items():
        data = prepare(frame, params[symbol]) if symbol not in prepared else prepared[symbol]
        state = _State(symbol=symbol, params=params[symbol], data=data)
        states[symbol] = state
        for i, stamp in enumerate(state.signals["stamps"]):
            events.append((stamp.value, symbol, i))
    if not events:
        raise ValueError("portfolio needs at least one bar")
    events.sort(key=lambda row: (row[0], row[1]))

    base = next(iter(params.values()))
    balance = base.initial_balance
    start_cash = reset_balance if reset_balance is not None else base.initial_balance
    cash_flow = 0.0
    trades: list = []
    skipped: list[dict] = []
    curve: list[dict] = []
    breaker = DrawdownBreaker(base)
    current_month: str | None = None
    idx = 0
    total_events = len(events)

    def equity_now() -> float:
        return balance + sum(state.floating() for state in states.values())

    def used_margin() -> float:
        return sum(state.position.margin for state in states.values() if state.position is not None)

    def open_risk() -> float:
        return sum(
            state.position.risk_money for state in states.values() if state.position is not None
        )

    while idx < total_events:
        stamp_ns = events[idx][0]
        stamp = pd.Timestamp(stamp_ns, unit="ns", tz="UTC")
        month = stamp.strftime("%Y-%m")
        # Month boundary: realise everything and reset the cash pot.
        if mode == "fixed_monthly" and current_month is not None and month != current_month:
            for state in states.values():
                if state.position is not None:
                    px = state.mark
                    trade, balance = close_position(
                        state.position,
                        px,
                        state.signals["times"][state.last_index],
                        "MONTH_RESET",
                        state.last_index,
                        balance,
                        state.params,
                    )
                    trades.append(trade)
                    state.position = None
            cash_flow += balance - start_cash
            balance = start_cash
            breaker = DrawdownBreaker(base)
        current_month = month

        group: list[tuple[int, str, int]] = []
        while idx < total_events and events[idx][0] == stamp_ns:
            group.append(events[idx])
            idx += 1

        breaker.clear_if_expired(stamp_ns)

        balance = _process_group(
            group, states, breaker, skipped, trades, balance,
            equity_now, used_margin, open_risk,
        )

        # Pass 2: new closed-bar signals become next-bar pendings.
        for _ts, symbol, i in group:
            state = states[symbol]
            if state.position is not None or state.pending is not None:
                continue
            if i >= state.last_index or breaker.paused:
                continue
            if state.signals["warmup"][i]:
                continue
            if state.signals["weekday"][i] in state.params.no_trade_weekdays:
                continue
            side = None
            if state.signals["buy"][i] and state.params.allow_buy:
                side = "BUY"
            elif state.signals["sell"][i] and state.params.allow_sell:
                side = "SELL"
            if side is None:
                continue
            state.pending = {
                "side": side,
                "atr_sl": float(state.signals["atr_sl"][i]),
                "atr_trail": float(state.signals["atr_trail"][i]),
                "last_ph": float(state.signals["last_ph"][i]),
                "last_pl": float(state.signals["last_pl"][i]),
                "candle_high": float(state.arrays["high"][i]),
                "candle_low": float(state.arrays["low"][i]),
            }

        equity = equity_now()
        curve.append(
            {
                "time": stamp.strftime("%Y-%m-%d %H:%M:%S"),
                "balance": balance,
                "equity": equity,
                "margin_used": used_margin(),
                "open_positions": sum(1 for state in states.values() if state.position is not None),
            }
        )
        # Rolling drawdown breaker on shared equity.
        breaker.update(stamp, stamp_ns, equity)

    monthly = _monthly_rows(curve, trades, skipped)

    return PortfolioResult(
        params=params,
        trades=trades,
        equity_curve=curve,
        skipped=skipped,
        signals={
            symbol: {
                "buy": int(state.signals["buy"].sum()),
                "sell": int(state.signals["sell"].sum()),
            }
            for symbol, state in states.items()
        },
        data_start=curve[0]["time"],
        data_end=curve[-1]["time"],
        rows=total_events,
        mode=mode,
        reset_balance=start_cash,
        cash_flow=cash_flow,
        monthly=monthly,
    )


__all__ = ["run_portfolio"]
