# 🤖 Autonomous Forex Trading Bot

An advanced, autonomous trading bot leveraging **Deep Statistical Analysis**, **Machine Learning (LSTM)**, and **Reinforcement Learning (PPO)** to trade Forex (EURUSD, GBPUSD, USDJPY) and Crypto (BTCUSD, ETHUSD) on MetaTrader 5.

## 🚀 Key Features
- **Multi-Timeframe Analysis**: Validates trends across 3+ timeframes.
- **Ensemble Strategy**: Combines Trend (EMA), Momentum (RSI/MACD), Volatility (BB), and AI signals.
- **AI-Powered**: Uses LSTM for price prediction and PPO Agents for execution logic.
- **Dynamic Optimization**: Parameters automatically adapted per symbol based on rigorous backtesting.

## 📊 Strategy & Performance (Optimized)
The bot uses a **Weighted Ensemble Strategy** with the following optimized performance:

| Symbol | Period | Profit (Sample) | Best Params (Highlights) |
|--------|--------|-----------------|--------------------------|
| **ETHUSD#** | 15min | **$7,142** | Trend-Neutral, Heavy Momentum/MeanRev (RSI w=1.97, BB w=1.97) |
| **USDJPY** | 15min | **$4,196** | Balanced Trend/Momentum (Trend w=0.97, RSI w=1.49) |
| **EURUSD** | 15min | **$2,967** | Strong RSI/Trend Focus (RSI w=1.44, Trend w=0.14) |
| **BTCUSD#** | 15min | **$975** | Trend Following (Trend w=1.79, MACD w=1.83) |
# Autonomous Forex Trading Bot

This project implements an advanced automated trading system using a weighted ensemble of technical indicators (ADX, Stochastic, RSI, MACD, Bollinger Bands) and Machine Learning models. The strategy has been rigorously tested using Walk-Forward Optimization (Train/Test Split) to ensure robustness and avoid overfitting.

## Strategy Performance

The following results were achieved using Walk-Forward Validation (70% Train / 30% Test) on the last 10,000 candles.

| Pair | Timeframe | Robustness | Train Profit ($) | Test Profit ($) | Win Rate (%) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **USDJPY** | **15 Min** | **High** | $5,456 | **$6,118** | 55.4% |
| **BTCUSD** | **15 Min** | **High** | $8,755 | **$3,261** | 61.2% |
| **EURUSD** | **4 Hour** | Moderate | $2,668 | $769 | 56.9% |
| **GBPUSD** | **4 Hour** | Moderate | $1,460 | $231 | 53.8% |

*Note: USDJPY and BTCUSD showed exceptional performance on the 15-minute timeframe, maintaining high profitability even on unseen test data.*

## Project Structure

*   `src/trading_bot/`: Core logic for data loading, indicators, and strategy.
*   `scripts/`: Utilities for optimization (`final_strategy_search.py`) and backtesting.
*   `dashboard.py`: Interactive Streamlit dashboard for visualizing results.
*   `reports/`: JSON files containing optimized parameters and backtest csv logs.
*   `screenshots/`: Folder containing TradingView chart verification images.

## Backtesting & Verification
![BTCUSD Strategy](screenshots/BTCUSD.png)

## Installation & Usage

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Run Dashboard:**
    ```bash
    streamlit run dashboard.py
    ```

3.  **Run Optimization:**
    ```bash
    python scripts/final_strategy_search.py
    ```

## TradingView Integration

This project generates a Pine Script based on the optimized Python parameters.
Copy the script from `pinescript_strategy.md` into TradingView to visualize the strategy.
