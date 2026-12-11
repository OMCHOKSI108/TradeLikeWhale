from itertools import combinations
from typing import cast


def find_best_portfolio_combo(master_results):
    """
    Test all 2^N - 1 subsets of symbols and compute the combined profit
    for each subset. Returns a ranked list of portfolio combinations.

    Parameters
    ----------
    master_results : dict from run_master_optimization

    Returns
    -------
    ranked_combos : list of dicts sorted by combined_profit desc
        Each: {symbols, combined_profit, combined_win_rate,
               avg_drawdown, per_symbol_stats}
    """
    symbols = list(master_results.keys())
    n = len(symbols)
    ranked = []
    for size in range(1, n + 1):
        for combo in combinations(symbols, size):
            combo_profit = 0
            combo_trades = 0
            combo_wins = 0
            combo_dd_sum = 0
            per_symbol = {}
            for sym in combo:
                s = master_results[sym]["stats"]
                combo_profit += s["profit"]
                combo_trades += s["total_trades"]
                combo_wins += s["wins"]
                combo_dd_sum += s["max_drawdown"]
                per_symbol[sym] = {
                    "timeframe": master_results[sym]["best_timeframe"],
                    "profit": s["profit"],
                    "win_rate": s["win_rate"],
                    "drawdown": s["max_drawdown"],
                }
            combo_wr = combo_wins / combo_trades * 100 if combo_trades > 0 else 0
            ranked.append(
                {
                    "symbols": list(combo),
                    "n_symbols": len(combo),
                    "combined_profit": round(combo_profit, 2),
                    "combined_win_rate": round(combo_wr, 1),
                    "avg_drawdown": round(combo_dd_sum / len(combo), 1),
                    "total_trades": combo_trades,
                    "per_symbol": per_symbol,
                }
            )
    ranked.sort(key=lambda x: cast(float, x["combined_profit"]), reverse=True)
    return ranked
