
import numpy as np

class RiskManager:
    """
    Manages position sizing and portfolio risk.
    Implements Volatility Targeting and Fixed Fractional risk.
    """
    def __init__(self, total_capital=10000, max_risk_per_trade=0.01, target_volatility=0.20):
        self.total_capital = total_capital
        self.current_capital = total_capital
        self.max_risk_per_trade = max_risk_per_trade # 1% standard risk
        self.target_volatility = target_volatility # Annualized vol target
        self.open_positions = {}
    
    def calculate_position_size(self, stop_loss_dist, price, atr_value=None):
        """
        Calculate position size based on risk percentage and stop loss distance.
        If ATR is provided, can use volatility targeting logic.
        """
        # 1. Fixed Fractional Risk (Risk 1% of equity)
        risk_amount = self.current_capital * self.max_risk_per_trade
        
        if stop_loss_dist <= 0:
            return 0
            
        units_risk_based = risk_amount / stop_loss_dist
        
        # 2. Volatility Targeting (optional check)
        # If position is too volatile, reduce size
        if atr_value and atr_value > 0:
             # Daily dollar vol target = Equity * (TargetVol / sqrt(252))
             daily_vol_target = self.current_capital * (self.target_volatility / np.sqrt(252))
             # Units = DailyVolTarget / (ATR)
             units_vol_based = daily_vol_target / atr_value
             
             # Take the smaller of the two for safety
             units = min(units_risk_based, units_vol_based)
        else:
             units = units_risk_based
             
        return units

    def update_capital(self, realized_pnl):
        self.current_capital += realized_pnl
        
    def check_portfolio_heat(self):
        """
        Check total risk exposure across all open positions.
        """
        total_risk = sum([p['risk_amount'] for p in self.open_positions.values()])
        risk_pct = total_risk / self.current_capital
        return risk_pct
