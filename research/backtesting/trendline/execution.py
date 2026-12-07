"""Order entry/exit accounting for the trendline simulation."""

from research.backtesting.trendline.models import OpenPosition, Trade
from research.backtesting.trendline.params import TrendlineParams
from research.backtesting.trendline.sizing import size_position
from research.backtesting.trendline.stops import entry_stop


def open_position(
    side: str,
    index: int,
    entry_time: str,
    bar,
    pending: dict,
    balance: float,
    params: TrendlineParams,
    spread: float,
    skipped: list,
) -> OpenPosition | None:
    slip = params.slippage
    entry = bar.ask_open + slip if side == "BUY" else bar.bid_open - slip
    sl = entry_stop(entry, side, pending, params, spread)
    if sl is None:
        skipped.append({"time": entry_time, "side": side, "reason": "invalid stop"})
        return None
    sl = round(sl, params.digits)
    distance = abs(entry - sl)
    tp = entry + params.rr * distance if side == "BUY" else entry - params.rr * distance
    tp = round(tp, params.digits)
    if (side == "BUY" and not sl < entry < tp) or (side == "SELL" and not tp < entry < sl):
        skipped.append({"time": entry_time, "side": side, "reason": "invalid levels"})
        return None
    volume = size_position(entry, sl, balance, params)
    if volume <= 0:
        skipped.append({"time": entry_time, "side": side, "reason": "zero lot"})
        return None
    margin = volume * params.contract_size * entry / params.leverage
    if margin > balance * params.max_margin_usage:
        skipped.append({"time": entry_time, "side": side, "reason": "margin"})
        return None
    return OpenPosition(
        side=side,
        entry_time=entry_time,
        entry_price=entry,
        volume=volume,
        sl=sl,
        tp=tp,
        atr=pending["atr_trail"],
        entry_bar=index,
        initial_risk=distance,
        sl_initial=sl,
        risk_money=distance * params.contract_size * volume,
    )


def close_position(
    pos: OpenPosition,
    price: float,
    time: str,
    reason: str,
    bar_index: int,
    balance: float,
    params: TrendlineParams,
) -> tuple[Trade, float]:
    slip = params.slippage
    fill = price - slip if pos.side == "BUY" else price + slip
    direction = 1.0 if pos.side == "BUY" else -1.0
    gross = (fill - pos.entry_price) * direction * params.contract_size * pos.volume
    commission = params.commission_per_lot * pos.volume * 2.0
    net = gross - commission
    risk = abs(pos.entry_price - pos.sl_initial) * params.contract_size * pos.volume
    trade = Trade(
        side=pos.side,
        entry_time=pos.entry_time,
        exit_time=time,
        entry_price=pos.entry_price,
        exit_price=fill,
        volume=pos.volume,
        sl_initial=pos.sl_initial,
        tp=pos.tp,
        exit_reason=reason,
        bars_held=bar_index - pos.entry_bar,
        gross_pnl=gross,
        commission=commission,
        net_pnl=net,
        r_multiple=net / risk if risk > 0 else 0.0,
        balance_after=balance + net,
    )
    return trade, balance + net
