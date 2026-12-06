import logging

from core.market_data.indicators import (
    add_all_indicators,
    calculate_bollinger_bands,
    calculate_macd,
    calculate_rsi,
)


class EnsembleStrategy:
    """
    Combines signals from multiple sources/models to make a robust trading decision.
    Now supports dynamic configuration from optimization results.
    """

    def __init__(self, logger=None, config=None):
        self.logger = logger or logging.getLogger(__name__)

        # Default Config (Overridden by optimization results)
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
        """
        Calculate dynamic indicators based on current config.
        """
        df = df.copy()
        params = self.config

        # 1. EMAs
        ema_f = int(params.get("ema_fast", 50))
        ema_s = int(params.get("ema_slow", 200))
        df["ema_fast_opt"] = df["close"].ewm(span=ema_f, adjust=False).mean()
        df["ema_slow_opt"] = df["close"].ewm(span=ema_s, adjust=False).mean()

        # 2. RSI
        rsi_p = int(params.get("rsi_period", 14))
        df["rsi_opt"] = calculate_rsi(df, rsi_p)

        # 3. MACD
        m_f = int(params.get("macd_fast", 12))
        m_s = int(params.get("macd_slow", 26))
        m_sign = int(params.get("macd_sig", 9))
        df["macd_opt"], df["macd_signal_opt"], _ = calculate_macd(df, m_f, m_s, m_sign)

        # 4. Bollinger Bands
        bb_p = int(params.get("bb_period", 20))
        bb_std = float(params.get("bb_std", 2.0))
        df["bb_upper_opt"], _, df["bb_lower_opt"] = calculate_bollinger_bands(df, bb_p, bb_std)

        # 5. Full Indicators (ADX, Stoch, Momentum, Volume)
        # Note: add_all_indicators calculates 'adx', 'stoch_k' with default params.
        # If optimization targets those specifically, we should update this call or calc manually.
        # For now, we assume defaults for base indicators as per original bot_engine.py
        df = add_all_indicators(df)

        return df

    def generate_signal(self, row, lstm_pred=None, rl_action=None):
        """
        Combine signals. logic matches bot_engine.py _check_signal.
        """
        # Full Ensemble Logic
        w_trend = self.config.get("w_trend", 1.0)
        w_rsi = self.config.get("w_rsi", 1.0)
        w_stoch = self.config.get("w_stoch", 1.0)
        w_macd = self.config.get("w_macd", 1.0)
        w_bb = self.config.get("w_bb", 1.0)
        w_mom = self.config.get("w_momentum", 0.0)
        w_vol = self.config.get("w_volume", 0.0)

        # AI Weights
        w_lstm = self.config.get("w_lstm", 0.0)
        w_rl = self.config.get("w_rl", 0.0)

        # ADX Filter
        adx_val = row.get("adx", 0)
        if adx_val < self.config.get("adx_threshold", 25):
            return "HOLD", 0.0  # Weak trend, no trade

        # 1. Trend
        sig_trend = 0
        ema_fast = row.get("ema_fast_opt", row.get("ema50", 0))
        ema_slow = row.get("ema_slow_opt", row.get("ema200", 0))

        if ema_fast > ema_slow and row["close"] > ema_fast:
            sig_trend = 1
        elif ema_fast < ema_slow and row["close"] < ema_fast:
            sig_trend = -1

        # 2. RSI
        sig_rsi = 0
        rsi_val = row.get("rsi_opt", row.get("rsi", 50))
        if rsi_val < self.config.get("rsi_lower", 30):
            sig_rsi = 1
        elif rsi_val > self.config.get("rsi_upper", 70):
            sig_rsi = -1

        # 3. Stoch
        sig_stoch = 0
        stoch_k = row.get("stoch_k", 50)
        if stoch_k < self.config.get("stoch_lower", 20):
            sig_stoch = 1
        elif stoch_k > self.config.get("stoch_upper", 80):
            sig_stoch = -1

        # 4. MACD
        sig_macd = 0
        macd = row.get("macd_opt", row.get("macd", 0))
        signal = row.get("macd_signal_opt", row.get("macd_signal", 0))
        if macd > signal:
            sig_macd = 1
        elif macd < signal:
            sig_macd = -1

        # 5. BB
        sig_bb = 0
        bb_lower = row.get("bb_lower_opt", row.get("bb_lower", -99999))
        bb_upper = row.get("bb_upper_opt", row.get("bb_upper", 99999))
        if row["close"] < bb_lower:
            sig_bb = 1
        elif row["close"] > bb_upper:
            sig_bb = -1

        # 6. Momentum
        sig_mom = 0
        mom = row.get("momentum", 0)
        if mom > self.config.get("momentum_threshold", 0):
            sig_mom = 1
        elif mom < -self.config.get("momentum_threshold", 0):
            sig_mom = -1

        # 7. Volume
        sig_vol = 0
        if row.get("volume_ratio", 1.0) > self.config.get("volume_threshold", 1.2):
            sig_vol = 1

        # 8. AI Signals
        sig_lstm = 0.0
        if lstm_pred is not None:
            if lstm_pred > 0.6:
                sig_lstm = 1.0
            elif lstm_pred < 0.4:
                sig_lstm = -1.0

        sig_rl = 0.0
        if rl_action is not None:
            if rl_action == 1:
                sig_rl = 1.0
            elif rl_action == 2:
                sig_rl = -1.0

        score = (
            (sig_trend * w_trend)
            + (sig_rsi * w_rsi)
            + (sig_stoch * w_stoch)
            + (sig_macd * w_macd)
            + (sig_bb * w_bb)
            + (sig_mom * w_mom)
            + (sig_vol * w_vol)
            + (sig_lstm * w_lstm)
            + (sig_rl * w_rl)
        )

        threshold = self.config.get("signal_threshold", 0.5)

        if score > threshold:
            return "BUY", score
        if score < -threshold:
            return "SELL", score
        return "HOLD", score
