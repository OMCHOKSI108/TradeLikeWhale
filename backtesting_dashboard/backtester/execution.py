import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple

from ..config.seed_manager import seed_mgr


# --------------------------------------------------------------------------------------
# Execution model: realistic trade cost and latency simulation
# --------------------------------------------------------------------------------------
class ExecutionModel:
    """Model trade execution with spread, commission, slippage, and latency."""
    def __init__(self, spread: float, commission: float, slippage: float, latency_ms: int):
        self.spread = spread
        self.commission = commission
        self.slippage = slippage
        self.latency_ms = latency_ms

    def apply_costs(self, entry_price: float, exit_price: float, position: int, size: float) -> Tuple[float, float, float]:
        """
        Apply execution costs.
        Returns: (adjusted_entry_price, adjusted_exit_price, total_cost)
        position: +1 for long, -1 for short
        size: position size in units of base currency
        """
        # Spread: assume worst-of (add half spread to entry, subtract half from exit for long)
        spread_entry = self.spread / 2
        spread_exit = self.spread / 2
        # Slippage: random adverse move (deterministic)
        rng = np.random.default_rng(seed_mgr.next_seed())
        slip_entry = rng.normal(0, self.slippage)
        slip_exit = rng.normal(0, self.slippage)
        # Adjust prices
        if position == 1:  # Long
            adj_entry = entry_price + spread_entry + slip_entry
            adj_exit = exit_price - spread_exit + slip_exit
        else:  # Short
            adj_entry = entry_price - spread_entry + slip_entry
            adj_exit = exit_price + spread_exit + slip_exit
        # Commission: per unit
        total_commission = self.commission * size * 2  # entry + exit
        # Total cost in price terms
        total_cost = (adj_entry - entry_price) * size + (exit_price - adj_exit) * size + total_commission
        return adj_entry, adj_exit, total_cost

    def simulate_fill(self, signal_time: pd.Timestamp, data: pd.DataFrame) -> pd.Timestamp:
        """Simulate fill time based on latency."""
        # Simple model: add latency bars
        # For 1min data, 1 bar = 1 minute
        latency_bars = max(1, int(self.latency_ms / 60000))
        # Find next available bar after latency
        idx = data.index.get_loc(signal_time) + latency_bars
        if idx >= len(data):
            return data.index[-1]
        return data.index[idx]


# --------------------------------------------------------------------------------------
# Position sizing
# --------------------------------------------------------------------------------------
def compute_position_size(
    equity: float,
    risk_per_trade: float,
    atr: float,
    atr_multiplier: float,
    max_position_size: float = 1.0,
) -> float:
    """Compute position size based on risk and ATR."""
    risk_amount = equity * risk_per_trade
    stop_distance = atr * atr_multiplier
    if stop_distance == 0:
        return 0.0
    size = risk_amount / stop_distance
    return min(size, max_position_size)


# --------------------------------------------------------------------------------------
# Trade cost summary
# --------------------------------------------------------------------------------------
def summarize_costs(trades: pd.DataFrame, exec_model: ExecutionModel) -> Dict[str, float]:
    """Summarize execution costs for a set of trades."""
    # Placeholder: recompute costs per trade if not stored
    total_spread = trades["spread_cost"].sum() if "spread_cost" in trades else 0.0
    total_slippage = trades["slippage_cost"].sum() if "slippage_cost" in trades else 0.0
    total_commission = trades["commission_cost"].sum() if "commission_cost" in trades else 0.0
    total_cost = total_spread + total_slippage + total_commission
    return {
        "total_spread": total_spread,
        "total_slippage": total_slippage,
        "total_commission": total_commission,
        "total_cost": total_cost,
        "cost_per_trade": total_cost / len(trades) if len(trades) else 0.0,
    }


# --------------------------------------------------------------------------------------
# Example usage
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    exec_model = ExecutionModel(spread=0.0002, commission=0.00007, slippage=0.0001, latency_ms=50)
    adj_entry, adj_exit, cost = exec_model.apply_costs(1.1000, 1.1050, 1, 10000)
    print(f"Adjusted entry: {adj_entry}, exit: {adj_exit}, total cost: {cost}")
