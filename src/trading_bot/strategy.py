
import pandas as pd
import numpy as np
import logging

class EnsembleStrategy:
    """
    Combines signals from multiple sources/models to make a robust trading decision.
    Now supports dynamic configuration from optimization results.
    """
    def __init__(self, logger=None, config=None):
        self.logger = logger or logging.getLogger(__name__)
        
        # Default Config (Overridden by optimization results)
        self.config = config or {
            'rsi_lower': 30, 'rsi_upper': 70,
            'stoch_lower': 20, 'stoch_upper': 80,
            'adx_threshold': 25,
            'w_trend': 1.0, 'w_rsi': 1.0, 'w_stoch': 1.0, 'w_macd': 1.0, 'w_bb': 1.0,
            'w_lstm': 0.0, 'w_rl': 0.0
        }
        
    def update_config(self, new_config):
        """Update strategy parameters dynamically."""
        if new_config:
            self.config.update(new_config)

    def generate_signal(self, row, lstm_pred=None, rl_action=None):
        """
        Combine signals. Now includes ADX filter and Stoch.
        """
        score = 0.0
        
        # 0. ADX Filter (Trend Strength)
        # If ADX < Threshold, market is chopping, reduce weights or return HOLD?
        # For this ensemble, we'll just treat it as another signal contribution
        # OR specifically filter Trend-Following components. 
        # Let's add it as a weighted signal: High ADX = Supports Trend, Low ADX = Supports Mean Reversion?
        # Simpler approach for optimization: 
        # If ADX > Threshold, Trend signal is valid. If ADX < Threshold, Trend signal is ignored/weakened.
        adx = row.get('adx', 0)
        adx_ok = adx > self.config.get('adx_threshold', 25)
        
        # 1. Trend Signal (EMA Cross)
        # Dynamic Optimization: Use 'ema_fast_opt' and 'ema_slow_opt' if available
        # Otherwise fallback to hardcoded 50/200
        ema_fast = row.get('ema_fast_opt', row.get('ema50', 0))
        ema_slow = row.get('ema_slow_opt', row.get('ema200', 0))
        
        sig_trend = 0.0
        if adx_ok: # Only count trend signal if ADX says we are trending
            if ema_fast > ema_slow and row.get('close') > ema_fast:
                sig_trend = 1.0
            elif ema_fast < ema_slow and row.get('close') < ema_fast:
                sig_trend = -1.0
            
        # 2. RSI Signal (Mean Reversion)
        rsi_val = row.get('rsi', 50)
        sig_rsi = 0.0
        if rsi_val < self.config.get('rsi_lower', 30):
            sig_rsi = 1.0
        elif rsi_val > self.config.get('rsi_upper', 70):
            sig_rsi = -1.0
            
        # 3. Stochastic Signal (Momentum)
        stoch_k = row.get('stoch_k', 50)
        sig_stoch = 0.0
        if stoch_k < self.config.get('stoch_lower', 20):
            sig_stoch = 1.0
        elif stoch_k > self.config.get('stoch_upper', 80):
            sig_stoch = -1.0

        # 4. MACD Signal (Trend/Momentum)
        macd_line = row.get('macd', 0)
        macd_sig_line = row.get('macd_signal', 0)
        sig_macd = 0.0
        if macd_line > macd_sig_line:
            sig_macd = 1.0
        elif macd_line < macd_sig_line:
            sig_macd = -1.0
            
        # 5. Bollinger Bands Signal (Mean Reversion)
        close = row.get('close', 0)
        sig_bb = 0.0
        if close < row.get('bb_lower', -99999): 
            sig_bb = 1.0
        elif close > row.get('bb_upper', 99999):
            sig_bb = -1.0
            
        # 6. AI Signals
        sig_lstm = 0.0
        if lstm_pred is not None:
            if lstm_pred > 0.6: sig_lstm = 1.0
            elif lstm_pred < 0.4: sig_lstm = -1.0
            
        sig_rl = 0.0
        if rl_action is not None:
            if rl_action == 1: sig_rl = 1.0
            elif rl_action == 2: sig_rl = -1.0
            
        # Weighted Sum
        score += sig_trend * self.config.get('w_trend', 1.0)
        score += sig_rsi * self.config.get('w_rsi', 1.0)
        score += sig_stoch * self.config.get('w_stoch', 1.0)
        score += sig_macd * self.config.get('w_macd', 1.0)
        score += sig_bb * self.config.get('w_bb', 1.0)
        
        score += sig_lstm * self.config.get('w_lstm', 0.0)
        score += sig_rl * self.config.get('w_rl', 0.0)
        
        threshold = 0.5
        
        if score > threshold:
            return "BUY", score
        elif score < -threshold:
            return "SELL", score
        else:
            return "HOLD", score
