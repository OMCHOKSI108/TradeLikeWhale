# Generated from research/notebooks/export_sources/backend__brokers__mt5__gateway__diagnostics__optimize_all.ipynb
# Run: python backend/scripts/export_notebooks.py
import json
import logging
import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd

# Add project root to sys.path
current_file = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_file))
sys.path.insert(0, project_root)

# Try imports
try:
    import MetaTrader5 as mt5
    from strategies.EnsembleBestStrategy.python.optimization import prepare_backtest_df, run_master_optimization
    from strategies.EnsembleBestStrategy.python.optimization import run_backtest as run_tech_backtest
    from research.optimization.ml.models import create_lstm_model
    from research.optimization.ml.pipeline import DataPipeline
    from src.trading_bot.rl.env import TradingEnv
    from stable_baselines3 import PPO
    from stable_baselines3.common.vec_env import DummyVecEnv
except ImportError as e:
    print(f"Import Error: {e}. Please install dependencies.")
    sys.exit(1)

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("Optimizer")

# Settings
REPORTS_DIR = os.path.join(project_root, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)
ACTIVE_STRATEGY_FILE = os.path.join(project_root, "metatrader", "active_strategy.json")
SYMBOLS_DEFAULT = [
    "EURUSD",
    "GBPUSD",
    "USDJPY",
    "BTCUSD",
    "ETHUSD",
    "XAUUSD",
    "US30",
]  # Fallback if MT5 fails
TIMEFRAMES = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "H1": mt5.TIMEFRAME_H1,
}
LOOKBACK = 5000  # Candles


def load_data(symbol, timeframe):
    """Fetch recent data from MT5"""
    if not mt5.initialize():
        logger.error("MT5 Initialize Failed")
        return None

    # Check symbol availability
    if not mt5.symbol_select(symbol, True):
        # Try appending suffix
        suffixes = ["#", ".a", ".m", "r", "c"]
        found = False
        for s in suffixes:
            if mt5.symbol_select(symbol + s, True):
                symbol = symbol + s
                found = True
                break
        if not found:
            logger.warning(f"Symbol {symbol} not found")
            return None

    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, LOOKBACK)
    if rates is None or len(rates) == 0:
        return None

    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s")

    # Rename tick_volume to volume if needed
    if "tick_volume" in df.columns and "volume" not in df.columns:
        df.rename(columns={"tick_volume": "volume"}, inplace=True)

    return df


def add_indicators(df):
    """Add basic indicators for ML/RL (Tech backtest adds its own)"""
    df = df.copy()

    # RSI
    delta = df["close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["rsi"] = 100 - (100 / (1 + rs))

    # MACD
    ema12 = df["close"].ewm(span=12).mean()
    ema26 = df["close"].ewm(span=26).mean()
    df["macd"] = ema12 - ema26

    # ATR
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - df["close"].shift())
    low_close = np.abs(df["low"] - df["close"].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df["atr"] = true_range.rolling(14).mean()

    return df.dropna().reset_index(drop=True)


# -------------------------------------------------------------------------
# STRATEGY RUNNERS
# -------------------------------------------------------------------------


def optimize_technical(df, symbol):
    """Run Optuna Optimization for Technical Ensemble"""
    if df is None or df.empty:
        return None

    logger.info(f"Optimizing Technical Strategies for {symbol}...")

    # Hack: Creating a dummy 'load_data_fn' to make run_master_optimization work
    # for a single df context, or just direct calls.
    # Actually, let's just use run_optimization directly for simplicity to get best params.

    # Ensure correct columns for backtest engine
    # It adds its own indicators inside prepare_backtest_df

    from strategies.EnsembleBestStrategy.python.optimization import run_optimization

    best_params, trials, study = run_optimization(df, n_trials=20)  # Keeping trials low for speed

    # Run final test
    df_final = prepare_backtest_df(df, best_params)
    stats, equity, trades = run_tech_backtest(df_final, best_params)

    return {
        "strategy": "Technical_Ensemble",
        "symbol": symbol,
        "params": best_params,
        "metrics": stats,
        "equity_curve": equity,
    }


def train_backtest_ml(df, symbol):
    """Train and Backtest LSTM Model"""
    if df is None or len(df) < 200:
        return None

    logger.info(f"Training ML Model for {symbol}...")

    # 1. Prep
    df = add_indicators(df)
    features = ["open", "high", "low", "close", "volume", "rsi", "macd", "atr"]
    pipeline = DataPipeline(feature_cols=features, target_col="close", sequence_length=60)

    # Split
    split = int(len(df) * 0.8)
    train_df = df.iloc[:split]
    test_df = df.iloc[split:]

    try:
        X_train, y_train, _ = pipeline.prepare_data(train_df, is_training=True)
        X_test, y_test, _ = pipeline.prepare_data(test_df, is_training=False)

        if len(X_train) == 0 or len(X_test) == 0:
            return None

        # 2. Train
        # Create LSTM
        model = create_lstm_model(input_shape=(X_train.shape[1], X_train.shape[2]))
        model.fit(X_train, y_train, epochs=5, batch_size=32, verbose=0)

        # 3. Backtest (Shifted Predictions vs Actuals)
        predictions = model.predict(X_test, verbose=0)

        # Simulate Trading on Test Set
        capital = 10000.0
        position = 0
        entry_price = 0
        peak = capital
        max_dd = 0

        # Align prediction index with test_df
        # Predictions valid from: split + sequence_length -> end - horizon
        start_idx = pipeline.sequence_length
        end_idx = len(test_df) - pipeline.prediction_horizon

        subset = test_df.iloc[start_idx:end_idx].reset_index(drop=True)

        if len(predictions) != len(subset):
            # Mismatch edge case
            logger.warning(f"ML Length Mismatch: Preds {len(predictions)} vs DF {len(subset)}")
            return None

        for i in range(len(subset)):
            price = subset.iloc[i]["close"]
            pred_prob = predictions[i][0]

            # Simple Threshold Strategy
            if pred_prob > 0.6 and position == 0:
                position = 1
                entry_price = price
                capital -= capital * 0.0001  # Spread/Comm
            elif pred_prob < 0.4 and position == 1:
                # Close
                pnl = (price - entry_price) * (capital / entry_price)  # Full equity exposure
                capital = capital  # Already tracked in equity... wait, simplified math:

                # Re-do simple stats
                # Assume 1 lot size equivalent relative to capital
                shares = capital / entry_price
                capital = shares * price
                position = 0

            # Track DD
            if capital > peak:
                peak = capital
            dd = (peak - capital) / peak * 100
            if dd > max_dd:
                max_dd = dd

        net_profit = capital - 10000.0

        return {
            "strategy": "ML_LSTM_Predictive",
            "symbol": symbol,
            "params": {"epochs": 5, "seq_len": 60, "threshold": 0.6},
            "metrics": {
                "profit": round(net_profit, 2),
                "max_drawdown": round(max_dd, 2),
                "total_trades": 0,  # Placeholder
                "win_rate": 0,  # Placeholder
            },
        }
    except Exception as e:
        logger.error(f"ML Error {symbol}: {e}")
        return None


def train_backtest_rl(df, symbol):
    """Train and Backtest PPO RL Agent"""
    if df is None or len(df) < 500:
        return None

    logger.info(f"Training RL Agent for {symbol}...")

    df = add_indicators(df)

    # Split
    split = int(len(df) * 0.8)
    train_df = df.iloc[:split]
    test_df = df.iloc[split:]

    train_env = DummyVecEnv([lambda: TradingEnv(train_df)])

    try:
        model = PPO("MlpPolicy", train_env, verbose=0)
        model.learn(total_timesteps=3000)

        # Test
        test_env = TradingEnv(test_df)
        obs, _ = test_env.reset()
        done = False

        while not done:
            action, _ = model.predict(obs)
            obs, reward, done, truncated, info = test_env.step(action)

        final_net_worth = test_env.net_worth
        profit = final_net_worth - 10000.0

        return {
            "strategy": "RL_PPO_Agent",
            "symbol": symbol,
            "params": {"timesteps": 3000, "policy": "MlpPolicy"},
            "metrics": {
                "profit": round(profit, 2),
                "max_drawdown": 0.0,  # Env needs to track this better
                "total_trades": 0,
                "win_rate": 0,
            },
        }
    except Exception as e:
        logger.error(f"RL Error {symbol}: {e}")
        return None


# -------------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------------


def main():
    if not mt5.initialize():
        print("MetaTrader5 Initialize Failed")
        return

    all_symbols = SYMBOLS_DEFAULT
    # Provide option to scan all market watch symbols if needed, but stick to default list for speed

    results = []

    for symbol in all_symbols:
        # Default to H1 for backtest comparison
        df = load_data(symbol, mt5.TIMEFRAME_H1)
        if df is None:
            continue

        # Add global indicators (ATR needed by Tech backtest too)
        df = add_indicators(df)

        # 1. Technical
        tech_res = optimize_technical(df, symbol)
        if tech_res:
            results.append(tech_res)

        # 2. ML
        ml_res = train_backtest_ml(df, symbol)
        if ml_res:
            results.append(ml_res)

        # 3. RL
        rl_res = train_backtest_rl(df, symbol)
        if rl_res:
            results.append(rl_res)

    mt5.shutdown()

    # Analyze Results
    if not results:
        print("No results generated.")
        return

    # Sort by Profit
    results.sort(key=lambda x: x["metrics"]["profit"], reverse=True)
    best_strategy = results[0]

    print("\n" + "=" * 50)
    print("OPTIMIZATION RESULTS")
    print("=" * 50)
    for res in results:
        m = res["metrics"]
        print(
            f"{res['symbol']} | {res['strategy']:<20} | Profit: ${m.get('profit', 0):<8} | DD: {m.get('max_drawdown', 0)}%"
        )

    print("\n" + "=" * 50)
    print(f"🏆 BEST STARTEGY: {best_strategy['strategy']} on {best_strategy['symbol']}")
    print(f"Profit: ${best_strategy['metrics']['profit']}")
    print("=" * 50)

    # Save Report
    report_path = os.path.join(REPORTS_DIR, "strategy_optimization_report.json")

    # Prune non-serializable objects (like equity curve if needed)
    for r in results:
        if "equity_curve" in r:
            # Convert timestamp/datetime to str in equity curve
            for p in r["equity_curve"]:
                if "time" in p:
                    p["time"] = str(p["time"])

    with open(report_path, "w") as f:
        # Custom serializer for numpy types
        def default(o):
            if isinstance(
                o,
                (
                    np.int_,
                    np.intc,
                    np.intp,
                    np.int8,
                    np.int16,
                    np.int32,
                    np.int64,
                    np.uint8,
                    np.uint16,
                    np.uint32,
                    np.uint64,
                ),
            ):
                return int(o)
            elif isinstance(o, (np.float_, np.float16, np.float32, np.float64)):
                return float(o)
            elif isinstance(o, (np.ndarray,)):
                return o.tolist()
            return str(o)

        json.dump(results, f, indent=4, default=default)

    print(f"Full report saved to {report_path}")

    # Save Active Strategy
    active_conf = {
        "active_strategy_name": best_strategy["strategy"],
        "symbol": best_strategy["symbol"],
        "params": best_strategy["params"],
        "last_optimized": str(datetime.now()),
    }

    with open(ACTIVE_STRATEGY_FILE, "w") as f:
        json.dump(active_conf, f, indent=4)

    print(f"Updated Active Strategy: {ACTIVE_STRATEGY_FILE}")

    # Update final_model_params.json for Bot Engine
    PARAMS_FILE = os.path.join(REPORTS_DIR, "final_model_params.json")
    with open(PARAMS_FILE, "w") as f:
        json.dump(best_strategy["params"], f, indent=4)
    print(f"Updated Bot Params: {PARAMS_FILE}")

    # Update Database for Frontend Visibility
    try:
        from server.db_models import AppConfig, SessionLocal

        db = SessionLocal()
        config = db.query(AppConfig).first()
        if not config:
            config = AppConfig(id=1, is_running=False, daily_loss_limit=50.0)
            db.add(config)

        config.active_strategy_name = best_strategy["strategy"]
        db.commit()
        db.close()
        print(f"Updated DB Active Strategy: {best_strategy['strategy']}")
    except Exception as e:
        print(f"DB Update Failed: {e}")


if __name__ == "__main__":
    main()
