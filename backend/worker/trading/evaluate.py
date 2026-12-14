import math
from datetime import UTC, datetime

import pandas as pd

from backend.core.strategies.parameters import TIMEFRAMES
from backend.core.strategies.resolution import resolve
from backend.shared.persistence.state import read_state
from backend.worker.trading.manage import manage_positions
from backend.worker.trading.submit import execute
from strategies.runtime import build_strategy


def _paper_metadata(symbol):
    if symbol.startswith(("BTC", "ETH")):
        contract = 1
    elif symbol.startswith(("XAU", "GOLD")):
        contract = 100
    else:
        contract = 100000
    return {
        "symbol": symbol,
        "volume_min": 0.01,
        "volume_max": 100,
        "volume_step": 0.01,
        "tick_size": 0.00001,
        "tick_value": 1 if not symbol.startswith(("BTC", "ETH")) else 0.00001,
        "contract_size": contract,
        "digits": 5,
        "point": 0.00001,
    }


def _live_quote(runtime, symbol):
    items = runtime.broker.quotes([symbol])
    item = next((entry for entry in items if entry.get("available")), None)
    if item is None:
        raise RuntimeError(f"No live quote for {symbol}")
    return item


def _closed_bar_start(server_time, timeframe):
    """Start of the last *closed* bar, in broker server time seconds."""
    seconds = TIMEFRAMES[timeframe]
    return (int(server_time) // seconds) * seconds - seconds


def _live_frame(runtime, symbol, timeframe):
    payload = runtime.broker.candles(symbol, timeframe)
    frame = pd.DataFrame(payload["bars"]).rename(columns={"tick_volume": "volume"})
    # ``time`` is epoch seconds from MT5; ``ts`` is the same instant as a
    # timestamp for the research engine, whose indicators expect ``ts``.
    frame["time"] = pd.to_datetime(frame["time"], unit="s", utc=True)
    frame["ts"] = frame["time"]
    return frame, payload


def _risk_volume(runtime, decision, metadata):
    """Lots for ``risk_percent`` of equity at the signal's stop distance.

    Returns ``None`` to fall back to the configured fixed lot when the strategy
    has no risk model, and skips a trade whose ideal size is below the broker
    minimum rather than silently taking more risk than the strategy intends.
    """
    params = decision.get("params")
    risk_percent = getattr(params, "risk_percent", None)
    stop = decision.get("sl_distance")
    contract = float(metadata.get("contract_size") or 0)
    step = float(metadata.get("volume_step") or 0.01)
    minimum = float(metadata.get("volume_min") or step)
    maximum = float(metadata.get("volume_max") or 0)
    if not params or not risk_percent or not stop or stop <= 0 or contract <= 0:
        return None
    equity = float(runtime.broker.account()["equity"])
    risk_budget = equity * risk_percent / 100
    max_loss = float(getattr(params, "max_loss_per_trade", 0.0) or 0.0)
    if max_loss > 0:
        risk_budget = min(risk_budget, max_loss)
    raw = risk_budget / (stop * contract)
    if raw < minimum:
        return None
    volume = round(math.floor(raw / step + 1e-9) * step, 8)
    if maximum:
        volume = min(volume, maximum)
    return volume if volume >= minimum else None


def _spread_blocks_entry(decision, quote, metadata):
    params = decision.get("params")
    limit = getattr(params, "max_spread_points", 0) if params else 0
    point = float(metadata.get("point") or 0)
    if not limit or point <= 0:
        return False
    return (float(quote["ask"]) - float(quote["bid"])) > limit * point


def evaluate(runtime, config, symbol, gate=None):
    gate = gate or runtime.gate
    document = read_state(f"strategy:{config.active_strategy_name}")
    parameters, timeframe = resolve(config, symbol, document)
    live = runtime.settings.trading_mode != "paper"

    if live:
        # Cheap tick read first: only pull 1000 candles when a new closed bar
        # exists. This keeps a sub-second tick loop off the MT5 history API.
        tick = _live_quote(runtime, symbol)
        symbol = tick.get("broker_symbol") or symbol
        expected = _closed_bar_start(tick["server_time"], timeframe)
        key = f"{symbol}:{timeframe}"
        if key not in runtime.last_bars:
            runtime.last_bars[key] = expected
            return
        if expected <= runtime.last_bars[key]:
            return
        metadata = runtime.broker.metadata(symbol)
        symbol = metadata["symbol"]
        frame, quote = _live_frame(runtime, symbol, timeframe)
    else:
        frame, quote = runtime.feed.next(symbol, timeframe)
        runtime.broker.quote(symbol, bid=quote["bid"], ask=quote["ask"])
        metadata = _paper_metadata(symbol)

    runtime.metadata[symbol] = metadata
    if len(frame) < 3:
        return

    # Inspect time before expensive indicators; identical bars are never recalculated.
    stamp = int(frame.iloc[-2].time.timestamp())
    key = f"{symbol}:{timeframe}"
    if key not in runtime.last_bars:
        runtime.last_bars[key] = stamp
        return
    if (
        stamp <= runtime.last_bars[key]
        or abs(quote["server_time"] - stamp) > TIMEFRAMES[timeframe] * 2
    ):
        return
    runtime.last_bars[key] = stamp
    hour = datetime.fromtimestamp(quote["server_time"], UTC)
    if live and (hour.hour == 23 and hour.minute >= 55 or hour.hour == 0 and hour.minute <= 5):
        return

    positions = runtime.broker.positions()
    has_position = any(position["symbol"] == symbol for position in positions)
    if not gate.active and not has_position:
        return

    strategy = build_strategy(config.active_strategy_name, parameters)
    decision = strategy.decide(frame)
    if decision.get("params") is not None:
        # Protective stop maintenance runs even while deployment is off: OFF
        # stops new entries, it does not abandon open positions.
        manage_positions(runtime, symbol, decision, quote)

    action = decision.get("action")
    if action not in {"BUY", "SELL"} or not gate.active:
        return
    if _spread_blocks_entry(decision, quote, metadata):
        return
    if len(positions) >= runtime.max_positions and not has_position:
        return

    volume = _risk_volume(runtime, decision, metadata)
    if decision.get("params") is not None and volume is None:
        # Risk-based strategies do not fall back to a fixed lot: if the stop is
        # too wide for the account, the correct size is no trade.
        return
    execute(
        runtime.broker,
        gate,
        symbol,
        action,
        stamp,
        parameters,
        config,
        quote,
        decision.get("atr", 0),
        metadata,
        sl_distance=decision.get("sl_distance"),
        tp_distance=decision.get("tp_distance"),
        volume=volume,
    )
