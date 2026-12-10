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

from dataclasses import dataclass, field

import pandas as pd

from research.backtesting.trendline.breaker import DrawdownBreaker
from research.backtesting.trendline.execution import close_position, open_position
from research.backtesting.trendline.models import OpenPosition, PortfolioResult
from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.signals import prepare
from research.backtesting.trendline.simulate import _Bar, _maybe_partial
from research.backtesting.trendline.stops import resolve_exit, update_trailing

ARRAYS = (
    "open",
    "high",
    "low",
    "close",
    "ask_open",
    "ask_high",
    "ask_low",
    "ask_close",
)


@dataclass
class _State:
    symbol: str
    params: TrendlineParams
    data: pd.DataFrame
    arrays: dict = field(default_factory=dict)
    signals: dict = field(default_factory=dict)
    position: OpenPosition | None = None
    pending: dict | None = None
    mark: float = 0.0
    last_index: int = 0

    def __post_init__(self) -> None:
        self.arrays = {name: self.data[name].to_numpy() for name in ARRAYS}
        self.signals = {
            "buy": self.data["signal_buy"].to_numpy(),
            "sell": self.data["signal_sell"].to_numpy(),
            "warmup": self.data["warmup"].to_numpy(),
            "atr_sl": self.data["atr_sl"].to_numpy(),
            "atr_trail": self.data["atr_trail"].to_numpy(),
            "last_ph": self.data["last_ph"].to_numpy(),
            "last_pl": self.data["last_pl"].to_numpy(),
            "times": self.data["ts"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy(),
            "stamps": pd.DatetimeIndex(pd.to_datetime(self.data["ts"], utc=True)),
            "weekday": pd.to_datetime(self.data["ts"], utc=True).dt.dayofweek.to_numpy(),
        }
        self.last_index = len(self.data) - 1
        self.mark = float(self.arrays["close"][0]) if len(self.data) else 0.0

    def floating(self) -> float:
        pos = self.position
        if pos is None:
            return 0.0
        direction = 1.0 if pos.side == "BUY" else -1.0
        return (self.mark - pos.entry_price) * direction * self.params.contract_size * pos.volume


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

        # Pass 1: fill pending orders, then manage open positions.
        for _ts, symbol, i in group:
            state = states[symbol]
            bar = _Bar(i, state.arrays)
            spread = state.arrays["ask_open"][i] - state.arrays["open"][i]
            time_label = state.signals["times"][i]
            blocked = bool(state.signals["weekday"][i] in state.params.no_trade_weekdays)

            if state.pending is not None and state.position is None:
                side = state.pending["side"]
                if blocked:
                    skipped.append(
                        {
                            "time": time_label,
                            "symbol": symbol,
                            "side": side,
                            "reason": "no-trade day",
                        }
                    )
                elif breaker.paused:
                    skipped.append(
                        {
                            "time": time_label,
                            "symbol": symbol,
                            "side": side,
                            "reason": "circuit_breaker",
                        }
                    )
                elif (
                    state.params.max_spread_points > 0
                    and spread > state.params.max_spread_points * state.params.point
                ):
                    skipped.append(
                        {"time": time_label, "symbol": symbol, "side": side, "reason": "spread"}
                    )
                else:
                    state.position = open_position(
                        side,
                        i,
                        time_label,
                        bar,
                        state.pending,
                        balance,
                        state.params,
                        spread,
                        skipped,
                        equity=equity_now(),
                        used_margin=used_margin(),
                        open_risk=open_risk(),
                    )
                state.pending = None

            pos = state.position
            if pos is not None:
                hit = resolve_exit(pos, bar)
                if hit is not None:
                    trade, balance = close_position(
                        pos, hit[1], time_label, hit[0], i, balance, state.params
                    )
                    trades.append(trade)
                    state.position = None
                    pos = None
                elif i == state.last_index:
                    close_px = bar.bid_close if pos.side == "BUY" else bar.ask_close
                    trade, balance = close_position(
                        pos, close_px, time_label, "END", i, balance, state.params
                    )
                    trades.append(trade)
                    state.position = None
                    pos = None

            if pos is not None and state.params.partial_close_r > 0 and not pos.partial_done:
                leg = _maybe_partial(pos, bar, i, time_label, state.params, balance)
                if leg is not None:
                    trades.append(leg)
                    balance += leg.net_pnl

            if pos is not None:
                update_trailing(
                    pos,
                    bar,
                    state.params,
                    state.arrays["ask_close"][i] - state.arrays["close"][i],
                    float(state.signals["atr_trail"][i]),
                )
                state.mark = bar.bid_close if pos.side == "BUY" else bar.ask_close
            else:
                state.mark = bar.close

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

    starts: dict[str, float] = {}
    ends: dict[str, float] = {}
    eq_peak: dict[str, float] = {}
    eq_trough: dict[str, float] = {}
    for point in curve:
        month = point["time"][:7]
        starts.setdefault(month, point["balance"])
        ends[month] = point["balance"]
        # Peak-to-trough in chronological order: a month that only rises must
        # show 0 drawdown, so the running peak has to be taken first.
        running_peak = max(eq_peak.get(month, point["equity"]), point["equity"])
        eq_peak[month] = running_peak
        if running_peak > 0:
            depth = 100.0 * (point["equity"] / running_peak - 1.0)
            eq_trough[month] = min(eq_trough.get(month, 0.0), depth)

    trade_months: dict[str, list] = {}
    for trade in trades:
        trade_months.setdefault(trade.exit_time[:7], []).append(trade)
    skip_months: dict[str, dict[str, int]] = {}
    for row in skipped:
        bucket = skip_months.setdefault(row["time"][:7], {})
        bucket[row["reason"]] = bucket.get(row["reason"], 0) + 1

    monthly = []
    for month in sorted(starts):
        legs = trade_months.get(month, [])
        entries = [t for t in legs if t.exit_reason != "PARTIAL"]
        wins = [t for t in entries if t.net_pnl > 0]
        losses = [t for t in entries if t.net_pnl < 0]
        gross_profit = sum(t.net_pnl for t in wins)
        gross_loss = -sum(t.net_pnl for t in losses)
        start = starts[month]
        end = ends[month]
        monthly.append(
            {
                "month": month,
                "start_balance": round(start, 4),
                "end_balance": round(end, 4),
                "net_pnl": round(end - start, 4),
                "return_pct": round(100.0 * (end / start - 1.0), 4) if start else 0.0,
                "trades": len(entries),
                "partial_legs": len(legs) - len(entries),
                "wins": len(wins),
                "losses": len(losses),
                "win_rate": round(100.0 * len(wins) / len(entries), 2) if entries else 0.0,
                "profit_factor": round(gross_profit / gross_loss, 4)
                if gross_loss
                else (round(gross_profit, 4) if gross_profit else 0.0),
                "max_intramonth_dd_pct": round(eq_trough.get(month, 0.0), 4),
                "skipped": skip_months.get(month, {}),
            }
        )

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
