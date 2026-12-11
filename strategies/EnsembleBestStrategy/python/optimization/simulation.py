import pandas as pd
import numpy as np
from itertools import combinations
from strategies.EnsembleBestStrategy.python.optimization.signals import simulate_real_ensemble

def run_backtest(df, params):
    """
    Run a full backtest on a prepared DataFrame.

    Returns
    -------
    stats : dict
    equity_curve : list of dicts {step, time, equity}
    trade_log : list of dicts
    """
    import random
    initial_capital = 10000.0
    capital = initial_capital
    peak = initial_capital
    max_dd = 0.0
    position = 0
    entry_price = 0.0
    entry_spread = 0.0
    entry_slippage = 0.0
    shares = 0.0
    wins = 0
    losses = 0
    equity_curve = []
    trade_log = []
    sl_mult = params.get('sl_atr', 1.5)
    tp_mult = params.get('tp_atr', 2.5)
    has_time = 'ts' in df.columns or 'time' in df.columns
    time_col = 'ts' if 'ts' in df.columns else 'time'
    symbol = params.get('symbol', '')
    for i in range(len(df) - 1):
        row = df.iloc[i]
        next_row = df.iloc[i + 1]
        signal = simulate_real_ensemble(row, params)
        atr = row['atr'] if row['atr'] > 0 else 0.0001
        t_val = str(row[time_col]) if has_time else i
        if position == 0:
            entry_price = next_row['open']
            is_crypto = any((token in symbol for token in ['BTC', 'ETH']))
            if is_crypto:
                spread = entry_price * 0.0002
            elif 'JPY' in symbol:
                spread = 0.01
            else:
                spread = 0.0001
            slippage = random.uniform(0, spread)
            if signal == 1:
                entry_price += spread / 2
                entry_price += slippage
                sl_level = entry_price - sl_mult * atr
                risk_per_share = abs(entry_price - sl_level)
                if risk_per_share <= 0:
                    risk_per_share = 0.0001
                shares = capital * 0.0185 / risk_per_share
                position = 1
                entry_spread = spread
                entry_slippage = slippage
                trade_log.append(dict(step=i, time=t_val, type='LONG_ENTRY', price=entry_price, pnl=0, equity=round(capital, 2)))
            elif signal == -1:
                entry_price -= spread / 2
                entry_price -= slippage
                sl_level = entry_price + sl_mult * atr
                risk_per_share = abs(entry_price - sl_level)
                if risk_per_share <= 0:
                    risk_per_share = 0.0001
                shares = capital * 0.0185 / risk_per_share
                position = -1
                entry_spread = spread
                entry_slippage = slippage
                trade_log.append(dict(step=i, time=t_val, type='SHORT_ENTRY', price=entry_price, pnl=0, equity=round(capital, 2)))
        elif position == 1:
            pnl = 0
            exit_flag = False
            reason = ''
            sl_level = entry_price - sl_mult * atr
            tp_level = entry_price + tp_mult * atr
            slippage = random.uniform(0, entry_spread if entry_spread else 1e-05)
            exit_price = row['close']
            if signal == -1:
                exit_price = next_row['open']
                pnl = (exit_price - entry_price) * shares
                exit_flag, reason = (True, 'REVERSAL')
            elif row['low'] <= sl_level:
                exit_price = sl_level - slippage
                pnl = (exit_price - entry_price) * shares
                exit_flag, reason = (True, 'SL')
            elif row['high'] >= tp_level:
                exit_price = tp_level - slippage
                pnl = (exit_price - entry_price) * shares
                exit_flag, reason = (True, 'TP')
            if exit_flag:
                capital += pnl
                position = 0
                if pnl > 0:
                    wins += 1
                else:
                    losses += 1
                trade_log.append(dict(step=i, time=t_val, type=f'LONG_EXIT ({reason})', price=round(exit_price, 6), pnl=round(pnl, 2), equity=round(capital, 2)))
        elif position == -1:
            pnl = 0
            exit_flag = False
            reason = ''
            sl_level = entry_price + sl_mult * atr
            tp_level = entry_price - tp_mult * atr
            slippage = random.uniform(0, entry_spread if entry_spread else 1e-05)
            exit_price = row['close']
            if signal == 1:
                exit_price = next_row['open']
                pnl = (entry_price - exit_price) * shares
                exit_flag, reason = (True, 'REVERSAL')
            elif row['high'] >= sl_level:
                exit_price = sl_level + slippage
                pnl = (entry_price - exit_price) * shares
                exit_flag, reason = (True, 'SL')
            elif row['low'] <= tp_level:
                exit_price = tp_level + slippage
                pnl = (entry_price - exit_price) * shares
                exit_flag, reason = (True, 'TP')
            if exit_flag:
                capital += pnl
                position = 0
                if pnl > 0:
                    wins += 1
                else:
                    losses += 1
                trade_log.append(dict(step=i, time=t_val, type=f'SHORT_EXIT ({reason})', price=round(exit_price, 6), pnl=round(pnl, 2), equity=round(capital, 2)))
        equity_curve.append(dict(step=i, time=t_val, equity=round(capital, 2)))
        if capital > peak:
            peak = capital
        dd = (peak - capital) / peak * 100 if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd
    total_trades = wins + losses
    win_rate = wins / total_trades * 100 if total_trades > 0 else 0
    net_profit = capital - initial_capital
    stats = dict(profit=round(net_profit, 2), win_rate=round(win_rate, 2), total_trades=total_trades, wins=wins, losses=losses, max_drawdown=round(max_dd, 2), final_equity=round(capital, 2))
    return (stats, equity_curve, trade_log)
