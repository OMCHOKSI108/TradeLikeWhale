"""
Master Backtest Script - Fresh Comprehensive Analysis
=====================================================
Runs ALL methods across ALL symbols × ALL timeframes:
  1. Optimized Ensemble (28+ params, Optuna)
  2. LSTM Neural Network (train + backtest)
  3. RL Agent PPO (train + backtest)
  4. Statistical Baseline (Buy & Hold)
Then generates:
  - reports/final_model_params.json (best ensemble per symbol)
  - reports/master_backtest_report.json (all methods, all symbols)
  - reports/portfolio_equity.csv (combined equity)
  - reports/portfolio_trades.csv (all trades)
"""

import sys
import os
import json
import time
import logging
import warnings
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime

# Suppress TF and Optuna noise
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
warnings.filterwarnings('ignore')

# --- Path Setup ---
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from trading_bot.utils import setup_logging
from trading_bot.data import load_pair_data
from trading_bot.indicators import add_all_indicators
from trading_bot.backtest import (
    prepare_backtest_df, run_backtest, run_optimization,
    run_master_optimization, find_best_portfolio_combo,
)

# --- Optional Imports ---
try:
    from trading_bot.ml.pipeline import DataPipeline
    from trading_bot.ml.models import create_lstm_model
    LSTM_AVAILABLE = True
except ImportError:
    LSTM_AVAILABLE = False

try:
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
    from trading_bot.rl.env import TradingEnv
    RL_AVAILABLE = True
except ImportError:
    RL_AVAILABLE = False

logger = setup_logging("master_backtest")

# --- Config ---
SYMBOLS    = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
TIMEFRAMES = ["15min", "1hr", "4hr"]
N_CANDLES  = 5000
N_TRIALS   = 60   # Optuna trials per symbol/timeframe combo

REPORTS_DIR = PROJECT_ROOT / "reports"
MODELS_DIR  = PROJECT_ROOT / "models"
REPORTS_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)


# ═══════════════════════════════════════════════════════════════
# METHOD 1: OPTIMIZED ENSEMBLE (Optuna)
# ═══════════════════════════════════════════════════════════════

def run_ensemble_optimization():
    """Optimize each symbol across all timeframes. Returns master_results dict."""
    logger.info("=" * 70)
    logger.info("PHASE 1: OPTIMIZED ENSEMBLE (28+ Params, Optuna)")
    logger.info("=" * 70)

    total = len(SYMBOLS) * len(TIMEFRAMES)
    combo = 0

    def _progress(phase, sym, tf, trial_num, total_t, best_val, combo_idx, total_combos):
        if trial_num % 10 == 0 or trial_num == total_t:
            logger.info(f"  [{combo_idx}/{total_combos}] {sym}@{tf} -> Trial {trial_num}/{total_t} | Best: {best_val:,.0f}")

    results = run_master_optimization(
        load_data_fn=load_pair_data,
        add_indicators_fn=add_all_indicators,
        symbols=SYMBOLS,
        timeframes=TIMEFRAMES,
        n_trials=N_TRIALS,
        n_candles=N_CANDLES,
        progress_callback=_progress,
    )

    logger.info(f"Ensemble optimization complete. {len(results)} symbols optimized.")
    return results


# ═══════════════════════════════════════════════════════════════
# METHOD 2: LSTM NEURAL NETWORK
# ═══════════════════════════════════════════════════════════════

def run_lstm_backtest():
    """Train LSTM per symbol, generate predictions, backtest."""
    logger.info("=" * 70)
    logger.info("PHASE 2: LSTM NEURAL NETWORK")
    logger.info("=" * 70)

    lstm_results = {}

    if not LSTM_AVAILABLE:
        logger.warning("LSTM dependencies missing. Skipping.")
        return lstm_results

    for sym in SYMBOLS:
        best_profit = -99999
        best_config = None

        raw = load_pair_data(sym, logger)

        for tf in TIMEFRAMES:
            if tf not in raw:
                continue

            try:
                df = raw[tf].copy()
                if len(df) > N_CANDLES:
                    df = df.iloc[-N_CANDLES:].reset_index(drop=True)
                df = add_all_indicators(df)
                df = df.dropna().reset_index(drop=True)

                if len(df) < 200:
                    continue

                # Features for LSTM
                features = ['open', 'high', 'low', 'close', 'volume', 'rsi', 'macd', 'atr']
                available = [f for f in features if f in df.columns]
                if len(available) < 5:
                    continue

                pipeline = DataPipeline(feature_cols=available, target_col='close',
                                        sequence_length=60, prediction_horizon=1)

                # 80/20 split
                split = int(len(df) * 0.8)
                train_df = df.iloc[:split]
                test_df  = df.iloc[split:]

                if len(train_df) < 120 or len(test_df) < 60:
                    continue

                X_train, y_train, _ = pipeline.prepare_data(train_df, is_training=True)
                X_test, y_test, _   = pipeline.prepare_data(test_df, is_training=False)

                if len(X_train) < 30 or len(X_test) < 10:
                    continue

                # Train
                logger.info(f"  Training LSTM for {sym}@{tf}...")
                model = create_lstm_model((X_train.shape[1], X_train.shape[2]))
                model.fit(X_train, y_train, epochs=10, batch_size=32, verbose=0,
                          validation_data=(X_test, y_test))

                # Evaluate
                loss, accuracy = model.evaluate(X_test, y_test, verbose=0)

                # Predict on test
                predictions = model.predict(X_test, verbose=0).flatten()

                # Simple LSTM-only backtest
                initial_cap = 10000.0
                capital = initial_cap
                position = 0
                entry_price = 0
                wins = 0
                losses = 0
                peak = initial_cap
                max_dd = 0
                equity_curve = []

                # Map predictions back to test_df indices
                pred_start = 60  # sequence_length
                test_slice = test_df.iloc[pred_start:pred_start + len(predictions)]

                has_time = 'ts' in test_slice.columns
                for j in range(len(predictions)):
                    if j >= len(test_slice):
                        break
                    row = test_slice.iloc[j]
                    pred = predictions[j]
                    price = row['close']
                    t_val = str(row['ts']) if has_time else j

                    if position == 0:
                        if pred > 0.6:
                            position = 1
                            entry_price = price
                        elif pred < 0.4:
                            position = -1
                            entry_price = price
                    elif position == 1:
                        if pred < 0.4:
                            pnl = (price - entry_price) / entry_price * capital * 0.01
                            capital += pnl
                            position = 0
                            if pnl > 0: wins += 1
                            else: losses += 1
                    elif position == -1:
                        if pred > 0.6:
                            pnl = (entry_price - price) / entry_price * capital * 0.01
                            capital += pnl
                            position = 0
                            if pnl > 0: wins += 1
                            else: losses += 1

                    equity_curve.append(dict(step=j, time=t_val, equity=round(capital, 2)))
                    if capital > peak: peak = capital
                    dd = ((peak - capital) / peak * 100) if peak > 0 else 0
                    if dd > max_dd: max_dd = dd

                total_trades = wins + losses
                win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
                profit = capital - initial_cap

                logger.info(f"    {sym}@{tf}: Profit=${profit:.2f}, WR={win_rate:.1f}%, Acc={accuracy:.3f}")

                if profit > best_profit:
                    best_profit = profit
                    best_config = {
                        'best_timeframe': tf,
                        'method': 'LSTM',
                        'stats': {
                            'profit': round(profit, 2),
                            'win_rate': round(win_rate, 2),
                            'total_trades': total_trades,
                            'wins': wins, 'losses': losses,
                            'max_drawdown': round(max_dd, 2),
                            'accuracy': round(accuracy, 4),
                        },
                        'equity': equity_curve,
                    }

                # Save model
                model.save(str(MODELS_DIR / f"{sym}_{tf}_lstm.h5"))
                pipeline.save_scaler(str(MODELS_DIR / f"{sym}_{tf}_scaler.joblib"))

            except Exception as e:
                logger.warning(f"  LSTM failed for {sym}@{tf}: {e}")

        if best_config:
            lstm_results[sym] = best_config

    return lstm_results


# ═══════════════════════════════════════════════════════════════
# METHOD 3: RL AGENT (PPO)
# ═══════════════════════════════════════════════════════════════

def run_rl_backtest():
    """Train PPO RL agent per symbol, backtest."""
    logger.info("=" * 70)
    logger.info("PHASE 3: RL AGENT (PPO)")
    logger.info("=" * 70)

    rl_results = {}

    if not RL_AVAILABLE:
        logger.warning("RL dependencies missing. Skipping.")
        return rl_results

    for sym in SYMBOLS:
        best_profit = -99999
        best_config = None

        raw = load_pair_data(sym, logger)

        for tf in TIMEFRAMES:
            if tf not in raw:
                continue

            try:
                df = raw[tf].copy()
                if len(df) > N_CANDLES:
                    df = df.iloc[-N_CANDLES:].reset_index(drop=True)
                df = add_all_indicators(df)
                df = df.dropna().reset_index(drop=True)

                if len(df) < 200:
                    continue

                # 80/20 split
                split = int(len(df) * 0.8)
                train_df = df.iloc[:split].reset_index(drop=True)
                test_df  = df.iloc[split:].reset_index(drop=True)

                # Train
                logger.info(f"  Training PPO for {sym}@{tf}...")
                train_env = DummyVecEnv([lambda: TradingEnv(train_df)])
                model = PPO("MlpPolicy", train_env, verbose=0)
                model.learn(total_timesteps=min(len(train_df) * 3, 20000))

                # Test
                test_env = TradingEnv(test_df)
                obs, _ = test_env.reset()
                equity_curve = []
                has_time = 'ts' in test_df.columns

                while True:
                    action, _ = model.predict(obs, deterministic=True)
                    obs, reward, terminated, truncated, info = test_env.step(int(action))
                    t_val = str(test_df.iloc[min(test_env.current_step, len(test_df)-1)].get('ts', test_env.current_step)) if has_time else test_env.current_step
                    equity_curve.append(dict(
                        step=test_env.current_step,
                        time=t_val,
                        equity=round(info['net_worth'], 2)
                    ))
                    if terminated or truncated:
                        break

                profit = info['net_worth'] - 10000
                trades = len([e for i, e in enumerate(equity_curve[1:])
                              if abs(e['equity'] - equity_curve[i]['equity']) > 0.01])

                logger.info(f"    {sym}@{tf}: Profit=${profit:.2f}")

                if profit > best_profit:
                    best_profit = profit
                    best_config = {
                        'best_timeframe': tf,
                        'method': 'RL_PPO',
                        'stats': {
                            'profit': round(profit, 2),
                            'win_rate': 0,  # RL doesn't track individual W/L easily
                            'total_trades': trades,
                            'max_drawdown': 0,
                            'final_equity': round(info['net_worth'], 2),
                        },
                        'equity': equity_curve,
                    }

                model.save(str(MODELS_DIR / f"{sym}_{tf}_ppo"))

            except Exception as e:
                logger.warning(f"  RL failed for {sym}@{tf}: {e}")

        if best_config:
            rl_results[sym] = best_config

    return rl_results


# ═══════════════════════════════════════════════════════════════
# METHOD 4: STATISTICAL BASELINE (Buy & Hold)
# ═══════════════════════════════════════════════════════════════

def run_buy_hold_baseline():
    """Simple buy-and-hold baseline for comparison."""
    logger.info("=" * 70)
    logger.info("PHASE 4: BUY & HOLD BASELINE")
    logger.info("=" * 70)

    bh_results = {}

    for sym in SYMBOLS:
        best_profit = -99999
        best_config = None

        raw = load_pair_data(sym, logger)

        for tf in TIMEFRAMES:
            if tf not in raw:
                continue

            df = raw[tf].copy()
            if len(df) > N_CANDLES:
                df = df.iloc[-N_CANDLES:].reset_index(drop=True)

            if len(df) < 100:
                continue

            # 80/20 — test on last 20%
            split = int(len(df) * 0.8)
            test_df = df.iloc[split:].reset_index(drop=True)

            start_price = test_df.iloc[0]['close']
            end_price   = test_df.iloc[-1]['close']
            pct_change  = (end_price - start_price) / start_price

            initial = 10000
            final   = initial * (1 + pct_change)
            profit  = final - initial
            peak    = initial
            max_dd  = 0

            has_time = 'ts' in test_df.columns
            equity_curve = []
            for i in range(len(test_df)):
                price = test_df.iloc[i]['close']
                eq = initial * (1 + (price - start_price) / start_price)
                t_val = str(test_df.iloc[i]['ts']) if has_time else i
                equity_curve.append(dict(step=i, time=t_val, equity=round(eq, 2)))
                if eq > peak: peak = eq
                dd = ((peak - eq) / peak * 100) if peak > 0 else 0
                if dd > max_dd: max_dd = dd

            logger.info(f"  {sym}@{tf}: B&H Profit=${profit:.2f} ({pct_change*100:.2f}%)")

            if profit > best_profit:
                best_profit = profit
                best_config = {
                    'best_timeframe': tf,
                    'method': 'BUY_HOLD',
                    'stats': {
                        'profit': round(profit, 2),
                        'win_rate': 100 if profit > 0 else 0,
                        'total_trades': 1,
                        'max_drawdown': round(max_dd, 2),
                        'pct_return': round(pct_change * 100, 2),
                    },
                    'equity': equity_curve,
                }

        if best_config:
            bh_results[sym] = best_config

    return bh_results


# ═══════════════════════════════════════════════════════════════
# MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════

def compile_master_report(ensemble_results, lstm_results, rl_results, bh_results):
    """Compile all results into a single JSON report."""
    logger.info("=" * 70)
    logger.info("COMPILING MASTER REPORT")
    logger.info("=" * 70)

    report = {
        'generated_at': datetime.now().isoformat(),
        'config': {
            'symbols': SYMBOLS,
            'timeframes': TIMEFRAMES,
            'n_candles': N_CANDLES,
            'n_optuna_trials': N_TRIALS,
        },
        'methods': {},
        'per_symbol': {},
        'portfolio_analysis': {},
        'leaderboard': [],
    }

    # Per-symbol comparison
    for sym in SYMBOLS:
        sym_data = {}

        if sym in ensemble_results:
            e = ensemble_results[sym]
            sym_data['ensemble'] = {
                'timeframe': e['best_timeframe'],
                'profit': e['stats']['profit'],
                'win_rate': e['stats']['win_rate'],
                'trades': e['stats']['total_trades'],
                'max_drawdown': e['stats']['max_drawdown'],
            }

        if sym in lstm_results:
            l = lstm_results[sym]
            sym_data['lstm'] = {
                'timeframe': l['best_timeframe'],
                'profit': l['stats']['profit'],
                'win_rate': l['stats'].get('win_rate', 0),
                'accuracy': l['stats'].get('accuracy', 0),
            }

        if sym in rl_results:
            r = rl_results[sym]
            sym_data['rl_ppo'] = {
                'timeframe': r['best_timeframe'],
                'profit': r['stats']['profit'],
            }

        if sym in bh_results:
            b = bh_results[sym]
            sym_data['buy_hold'] = {
                'timeframe': b['best_timeframe'],
                'profit': b['stats']['profit'],
                'pct_return': b['stats'].get('pct_return', 0),
            }

        # Determine best method for this symbol
        all_methods = {}
        for method, data in sym_data.items():
            all_methods[method] = data.get('profit', -99999)

        if all_methods:
            best_method = max(all_methods, key=all_methods.get)
            sym_data['best_method'] = best_method
            sym_data['best_profit'] = all_methods[best_method]

        report['per_symbol'][sym] = sym_data

    # Method-level summaries
    for method_name, results in [
        ('ensemble', ensemble_results),
        ('lstm', lstm_results),
        ('rl_ppo', rl_results),
        ('buy_hold', bh_results),
    ]:
        if results:
            profits = [r['stats']['profit'] for r in results.values()]
            report['methods'][method_name] = {
                'symbols_tested': len(results),
                'total_profit': round(sum(profits), 2),
                'avg_profit': round(np.mean(profits), 2) if profits else 0,
                'best_symbol': max(results, key=lambda s: results[s]['stats']['profit']),
            }

    # Leaderboard (all methods × symbols, ranked)
    for sym in SYMBOLS:
        for method_name, results in [
            ('Ensemble', ensemble_results),
            ('LSTM', lstm_results),
            ('RL_PPO', rl_results),
            ('Buy&Hold', bh_results),
        ]:
            if sym in results:
                r = results[sym]
                report['leaderboard'].append({
                    'symbol': sym,
                    'method': method_name,
                    'timeframe': r['best_timeframe'],
                    'profit': r['stats']['profit'],
                    'win_rate': r['stats'].get('win_rate', 0),
                    'trades': r['stats'].get('total_trades', 0),
                    'max_drawdown': r['stats'].get('max_drawdown', 0),
                })

    report['leaderboard'].sort(key=lambda x: x['profit'], reverse=True)

    # Portfolio combos (ensemble only)
    if ensemble_results:
        combos = find_best_portfolio_combo(ensemble_results)
        report['portfolio_analysis'] = {
            'best_combination': {
                'symbols': combos[0]['symbols'] if combos else [],
                'combined_profit': combos[0]['combined_profit'] if combos else 0,
                'win_rate': combos[0]['combined_win_rate'] if combos else 0,
            },
            'top_5_combos': combos[:5],
        }

    return report


def save_all_reports(ensemble_results, report):
    """Save all output files."""

    # 1. Master Backtest Report
    report_path = REPORTS_DIR / "master_backtest_report.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    logger.info(f"Saved {report_path}")

    # 2. Final Model Params (ensemble only — compatible with dashboard)
    if ensemble_results:
        final_params = {}
        for sym, res in ensemble_results.items():
            final_params[sym] = {
                'pair': sym,
                'best_timeframe': res['best_timeframe'],
                'params': res['params'],
                'metrics': res['stats'],
            }
        params_path = REPORTS_DIR / "final_model_params.json"
        with open(params_path, 'w') as f:
            json.dump(final_params, f, indent=4)
        logger.info(f"Saved {params_path}")

    # 3. Portfolio equity (combined from ensemble)
    if ensemble_results:
        all_eq = []
        for sym, res in ensemble_results.items():
            for pt in res.get('equity', []):
                all_eq.append({
                    'pair': sym,
                    'step': pt['step'],
                    'time': pt.get('time', pt['step']),
                    'equity': pt['equity'],
                })
        if all_eq:
            df_eq = pd.DataFrame(all_eq)
            df_eq.to_csv(REPORTS_DIR / "portfolio_equity.csv", index=False)
            logger.info("Saved portfolio_equity.csv")

        all_trades = []
        for sym, res in ensemble_results.items():
            for t in res.get('trades', []):
                t_copy = dict(t)
                t_copy['pair'] = sym
                all_trades.append(t_copy)
        if all_trades:
            df_trades = pd.DataFrame(all_trades)
            df_trades.to_csv(REPORTS_DIR / "portfolio_trades.csv", index=False)
            logger.info("Saved portfolio_trades.csv")


def main():
    start = time.time()

    logger.info("=" * 70)
    logger.info("MASTER BACKTEST - FRESH COMPREHENSIVE ANALYSIS")
    logger.info(f"Symbols:    {SYMBOLS}")
    logger.info(f"Timeframes: {TIMEFRAMES}")
    logger.info(f"Candles:    {N_CANDLES}")
    logger.info(f"Trials:     {N_TRIALS}")
    logger.info("=" * 70)

    # Phase 1: Optimized Ensemble
    ensemble_results = run_ensemble_optimization()

    # Phase 2: LSTM
    lstm_results = run_lstm_backtest()

    # Phase 3: RL Agent
    rl_results = run_rl_backtest()

    # Phase 4: Buy & Hold Baseline
    bh_results = run_buy_hold_baseline()

    # Compile
    report = compile_master_report(ensemble_results, lstm_results, rl_results, bh_results)

    # Save
    save_all_reports(ensemble_results, report)

    elapsed = time.time() - start
    logger.info("=" * 70)
    logger.info(f"COMPLETE in {elapsed:.0f}s ({elapsed/60:.1f} min)")
    logger.info("=" * 70)

    # Print summary
    print("\n" + "=" * 60)
    print("MASTER BACKTEST RESULTS")
    print("=" * 60)
    print(f"\nLeaderboard (Top 10):")
    for i, entry in enumerate(report['leaderboard'][:10], 1):
        print(f"  {i}. {entry['symbol']} ({entry['method']}) @ {entry['timeframe']}: "
              f"${entry['profit']:,.2f} | WR: {entry['win_rate']:.1f}%")

    if report['portfolio_analysis']:
        bc = report['portfolio_analysis'].get('best_combination', {})
        print(f"\nBest Portfolio: {' + '.join(bc.get('symbols', []))}")
        print(f"Combined Profit: ${bc.get('combined_profit', 0):,.2f}")

    print(f"\nReports saved to: {REPORTS_DIR}")
    print(f"Time elapsed: {elapsed:.0f}s")
    print("=" * 60)


if __name__ == "__main__":
    main()
