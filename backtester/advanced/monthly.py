"""Monthly reset accounting for Advanced backtests."""

from __future__ import annotations


def settle_month(*, ending_balance: float, reset_balance: float) -> dict[str, float]:
    """Settle one month and calculate the external reset cash flow.

    Positive monthly P&L is withdrawn; negative monthly P&L is replenished by
    a deposit. The next month starts at exactly ``reset_balance``.
    """
    if ending_balance < 0 or reset_balance <= 0:
        raise ValueError("month balances must be non-negative and reset positive")
    profit_loss = ending_balance - reset_balance
    withdrawal = max(profit_loss, 0.0)
    deposit = max(-profit_loss, 0.0)
    return {
        "profit_loss": profit_loss,
        "withdrawal": withdrawal,
        "deposit": deposit,
        "next_balance": reset_balance,
    }


__all__ = ["settle_month"]
