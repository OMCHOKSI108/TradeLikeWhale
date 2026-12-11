"""Canonical bundle implementation for EnsembleBestStrategy."""

import logging
import math

import pandas as pd

from core.market_data.indicators import (
    add_all_indicators,
    calculate_bollinger_bands,
    calculate_macd,
    calculate_rsi,
)


class EnsembleStrategy:
    """Combine configured technical signals into a BUY/SELL/HOLD decision."""

    def __init__(self, logger=None, config=None):
        self.logger = logger or logging.getLogger(__name__)
        self.config = config or {
            "rsi_lower": 30,
            "rsi_upper": 70,
            "stoch_lower": 20,
            "stoch_upper": 80,
            "adx_threshold": 25,
            "w_trend": 1.0,
            "w_rsi": 1.0,
            "w_stoch": 1.0,
            "w_macd": 1.0,
            "w_bb": 1.0,
            "w_lstm": 0.0,
            "w_rl": 0.0,
        }

    def update_config(self, new_config):
        """Update strategy parameters dynamically."""
        if new_config:
            self.config.update(new_config)

    def prepare_data(self, df):
        """Calculate indicators using the configured parameters."""
        df = df.copy()
        params = self.config
        ema_f = int(params.get("ema_fast", 50))
        ema_s = int(params.get("ema_slow", 200))
        df["ema_fast_opt"] = df["close"].ewm(span=ema_f, adjust=False).mean()
        df["ema_slow_opt"] = df["close"].ewm(span=ema_s, adjust=False).mean()
        rsi_p = int(params.get("rsi_period", 14))
        df["rsi_opt"] = calculate_rsi(df, rsi_p)
        m_f = int(params.get("macd_fast", 12))
        m_s = int(params.get("macd_slow", 26))
        m_sign = int(params.get("macd_sig", 9))
        df["macd_opt"], df["macd_signal_opt"], _ = calculate_macd(df, m_f, m_s, m_sign)
        bb_p = int(params.get("bb_period", 20))
        bb_std = float(params.get("bb_std", 2.0))
        df["bb_upper_opt"], _, df["bb_lower_opt"] = calculate_bollinger_bands(df, bb_p, bb_std)
        return add_all_indicators(df)

    def generate_signal(self, row, lstm_pred=None, rl_action=None):
        """Combine technical and optional AI signals."""
        config = self.config
        adx_val = row.get("adx", 0)
        if adx_val < config.get("adx_threshold", 25):
            return "HOLD", 0.0

        ema_fast = row.get("ema_fast_opt", row.get("ema50", 0))
        ema_slow = row.get("ema_slow_opt", row.get("ema200", 0))
        sig_trend = 1 if ema_fast > ema_slow and row["close"] > ema_fast else 0
        if ema_fast < ema_slow and row["close"] < ema_fast:
            sig_trend = -1

        rsi_val = row.get("rsi_opt", row.get("rsi", 50))
        sig_rsi = 1 if rsi_val < config.get("rsi_lower", 30) else 0
        if rsi_val > config.get("rsi_upper", 70):
            sig_rsi = -1

        stoch_k = row.get("stoch_k", 50)
        sig_stoch = 1 if stoch_k < config.get("stoch_lower", 20) else 0
        if stoch_k > config.get("stoch_upper", 80):
            sig_stoch = -1

        macd = row.get("macd_opt", row.get("macd", 0))
        signal = row.get("macd_signal_opt", row.get("macd_signal", 0))
        sig_macd = 1 if macd > signal else 0
        if macd < signal:
            sig_macd = -1

        bb_lower = row.get("bb_lower_opt", row.get("bb_lower", -99999))
        bb_upper = row.get("bb_upper_opt", row.get("bb_upper", 99999))
        sig_bb = 1 if row["close"] < bb_lower else 0
        if row["close"] > bb_upper:
            sig_bb = -1

        mom = row.get("momentum", 0)
        threshold = config.get("momentum_threshold", 0)
        sig_mom = 1 if mom > threshold else 0
        if mom < -threshold:
            sig_mom = -1

        sig_vol = 1 if row.get("volume_ratio", 1.0) > config.get("volume_threshold", 1.2) else 0
        sig_lstm = 1.0 if lstm_pred is not None and lstm_pred > 0.6 else 0.0
        if lstm_pred is not None and lstm_pred < 0.4:
            sig_lstm = -1.0
        sig_rl = 1.0 if rl_action == 1 else 0.0
        if rl_action == 2:
            sig_rl = -1.0

        score = sum(
            signal * config.get(weight, default)
            for signal, weight, default in (
                (sig_trend, "w_trend", 1.0),
                (sig_rsi, "w_rsi", 1.0),
                (sig_stoch, "w_stoch", 1.0),
                (sig_macd, "w_macd", 1.0),
                (sig_bb, "w_bb", 1.0),
                (sig_mom, "w_momentum", 0.0),
                (sig_vol, "w_volume", 0.0),
                (sig_lstm, "w_lstm", 0.0),
                (sig_rl, "w_rl", 0.0),
            )
        )
        limit = config.get("signal_threshold", 0.5)
        if score > limit:
            return "BUY", score
        if score < -limit:
            return "SELL", score
        return "HOLD", score


class EnsembleLiveStrategy:
    """Closed-bar adapter implementing the shared runtime protocol."""

    def __init__(self, parameters: dict) -> None:
        self.parameters = parameters or {}
        self.strategy = EnsembleStrategy(config=self.parameters)

    def signal(self, row) -> tuple[str, float]:
        return self.strategy.generate_signal(row)

    def prepare(self, frame: pd.DataFrame) -> pd.DataFrame:
        return self.strategy.prepare_data(frame)

    def decide(self, frame: pd.DataFrame) -> dict:
        if len(frame) < 3:
            return {"action": "HOLD"}
        bar = self.prepare(frame).iloc[-2]
        action, _ = self.signal(bar)
        atr = float(bar.get("atr", 0))
        if action == "HOLD" or not math.isfinite(atr) or atr <= 0:
            return {"action": "HOLD"}
        return {
            "action": action,
            "atr": atr,
            "sl_distance": float(self.parameters.get("sl_atr", 1.5)) * atr,
            "tp_distance": float(self.parameters.get("tp_atr", 2.0)) * atr,
            "bar_time": int(pd.Timestamp(bar["time"]).timestamp()) if "time" in bar else None,
        }


Strategy = EnsembleLiveStrategy

__all__ = ["EnsembleLiveStrategy", "EnsembleStrategy", "Strategy"]
