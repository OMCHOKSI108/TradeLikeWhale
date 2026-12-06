import math
from datetime import UTC, datetime

import pandas as pd

from apps.worker.trading.submit import execute
from core.strategies.ensemble.implementation import EnsembleStrategy
from core.strategies.parameters import TIMEFRAMES
from core.strategies.resolution import resolve
from shared.persistence.state import read_state


def evaluate(runtime, config, symbol):
    document = read_state(f"strategy:{config.active_strategy_name}")
    parameters, timeframe = resolve(config, symbol, document)
    if runtime.settings.trading_mode == "paper":
        frame, quote = runtime.feed.next(symbol, timeframe)
        runtime.broker.quote(symbol, bid=quote["bid"], ask=quote["ask"])
        metadata = {
            "symbol": symbol,
            "volume_min": 0.01,
            "volume_max": 100,
            "volume_step": 0.01,
            "tick_size": 0.00001,
            "tick_value": 1 if not symbol.startswith(("BTC", "ETH")) else 0.00001,
        }
    else:
        metadata = runtime.broker.metadata(symbol)
        symbol = metadata["symbol"]
        quote = runtime.broker.candles(symbol, timeframe)
        frame = pd.DataFrame(quote["bars"]).rename(columns={"tick_volume": "volume"})
        frame["time"] = pd.to_datetime(frame["time"], unit="s", utc=True)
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
    if not runtime.gate.active:
        return
    hour = datetime.fromtimestamp(quote["server_time"], UTC)
    if runtime.settings.trading_mode == "live" and (
        hour.hour == 23 and hour.minute >= 55 or hour.hour == 0 and hour.minute <= 5
    ):
        return
    strategy = EnsembleStrategy(config=parameters)
    bar = strategy.prepare_data(frame).iloc[-2]
    action, _ = strategy.generate_signal(bar)
    atr = float(bar.get("atr", 0))
    if action == "HOLD" or not math.isfinite(atr) or atr <= 0:
        return
    if len(runtime.broker.positions()) >= runtime.max_positions and not any(
        position["symbol"] == symbol for position in runtime.broker.positions()
    ):
        return
    execute(
        runtime.broker,
        runtime.gate,
        symbol,
        action,
        stamp,
        parameters,
        config,
        quote,
        atr,
        metadata,
    )
