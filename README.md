# Autonomous Forex Trading Bot

An advanced, automated trading system utilizing a **Weighted Ensemble Strategy** of technical indicators (ADX, Stochastic, RSI, MACD, Bollinger Bands) and Machine Learning models. The strategy employs strict **Walk-Forward Optimization** (Train/Test Split) to ensure robustness.

## 1. System Architecture

```mermaid
graph TD
    A[Raw Market Data] --> B[Data Cleaning & normalization]
    B --> C{Indicator Engine}
    C --> D[Trend: Dynamic EMAs + ADX]
    C --> E[Momentum: RSI + Stochastic]
    C --> F[Volatility: Bollinger Bands]
    C --> G[Trend-Following: MACD]
    
    D --> H[Weighted Ensemble Voting]
    E --> H
    F --> H
    G --> H
    
    H --> I{Signal Generated?}
    I -- YES (Buy/Sell) --> J[Risk Management Check]
    J -- ATR Stop Loss / Take Profit --> K[Execute Trade]
    I -- NO --> L[Hold / Observe]
```

## 2. Strategy Performance (Validated)

The following results were achieved using **Walk-Forward Validation** (70% Train / 30% Test split) on the last 10,000 candles. This ensures the strategy performs well on unseen data.

| Pair | Timeframe | Robustness Status | Train Profit | Test Profit | Win Rate |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **USDJPY** | **15 Min** | **High (Recommended)** | $5,456 | **$6,118** | 55.4% |
| **BTCUSD** | **15 Min** | **High (Recommended)** | $8,755 | **$3,261** | 61.2% |
| **EURUSD** | **4 Hour** | Moderate | $2,668 | $769 | 56.9% |
| **GBPUSD** | **4 Hour** | Moderate | $1,460 | $231 | 53.8% |

> **Note:** USDJPY and BTCUSD showed exceptional performance on the 15-minute timeframe.

## 3. Project Structure

| Directory | Description |
| :--- | :--- |
| `src/trading_bot/` | Core logic for data loading, indicators, and strategy. |
| `scripts/` | Optimization scripts (`final_strategy_search.py`) and backtesting utilities. |
| `dashboard.py` | Interactive content dashboard for visualizing results. |
| `reports/` | Optimization results (`final_model_params.json`). |
| `screenshots/` | Folder containing TradingView verification images. |

## 4. Backtesting & Verification

Below is a visualization of the strategy in action on BTCUSD.

![BTCUSD Strategy](TradingView_Screenshots/BTCUSD.png)

## 5. Installation & Usage

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Run Dashboard
```bash
streamlit run dashboard.py
```

### Step 3: Run Optimization (Optional)
```bash
python scripts/final_strategy_search.py
```

## 6. TradingView Integration

This project generates a **Pine Script** based on the optimized Python parameters.
1. Open `pinescript_strategy.md`.
2. Copy the code.
3. Paste into TradingView Pine Editor.
4. The script automatically applies the best parameters for the detected symbol.
