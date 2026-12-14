'use client';


export interface StrategyParams {
  // Technical Indicator Parameters
  ema_fast?: number;
  ema_slow?: number;
  rsi_period?: number;
  rsi_lower?: number;
  rsi_upper?: number;
  stoch_lower?: number;
  stoch_upper?: number;
  macd_fast?: number;
  macd_slow?: number;
  macd_sig?: number;
  bb_period?: number;
  bb_std?: number;
  adx_threshold?: number;

  // Risk Management Parameters
  sl_atr?: number;
  tp_atr?: number;
  max_risk_per_trade?: number;
  max_daily_trades?: number;
  max_concurrent_trades?: number;

  // Signal Weights
  w_trend?: number;
  w_rsi?: number;
  w_stoch?: number;
  w_macd?: number;
  w_bb?: number;
  w_momentum?: number;
  w_volume?: number;
  signal_threshold?: number;

  // Advanced Parameters
  atr_period?: number;
  volume_sma_period?: number;
  momentum_period?: number;
  correlation_threshold?: number;
  volatility_threshold?: number;

  // ML Model Parameters
  model_confidence_threshold?: number;
  ensemble_weight?: number;
  prediction_horizon?: number;
  feature_importance_threshold?: number;

  // Time-based Parameters
  trading_start_hour?: number;
  trading_end_hour?: number;
  max_spread?: number;
  min_volume?: number;
}

export interface Props {
  params: StrategyParams;
  onChange: (params: StrategyParams) => void;
  onSave: () => void;
  isLoading?: boolean;
}

export const PARAMETER_DEFINITIONS = {
  // Technical Indicators
  ema_fast: {
    name: "EMA Fast Period",
    description: "Fast Exponential Moving Average period for trend detection",
    category: "trend",
    range: "5-50",
    default: 50,
    impact: "Higher values = smoother trend detection, less noise"
  },
  ema_slow: {
    name: "EMA Slow Period",
    description: "Slow Exponential Moving Average period for trend confirmation",
    category: "trend",
    range: "50-200",
    default: 200,
    impact: "Higher values = longer-term trend focus"
  },
  rsi_period: {
    name: "RSI Period",
    description: "Relative Strength Index calculation period",
    category: "momentum",
    range: "7-21",
    default: 14,
    impact: "Lower values = more sensitive to price changes"
  },
  rsi_lower: {
    name: "RSI Oversold",
    description: "RSI oversold threshold for buy signals",
    category: "momentum",
    range: "20-35",
    default: 30,
    impact: "Lower values = stricter oversold conditions"
  },
  rsi_upper: {
    name: "RSI Overbought",
    description: "RSI overbought threshold for sell signals",
    category: "momentum",
    range: "65-80",
    default: 70,
    impact: "Higher values = stricter overbought conditions"
  },
  adx_threshold: {
    name: "ADX Trend Strength",
    description: "Average Directional Index minimum for trend validity",
    category: "trend",
    range: "15-35",
    default: 25,
    impact: "Higher values = stronger trend requirement"
  },
  sl_atr: {
    name: "Stop Loss ATR",
    description: "Stop loss distance as ATR multiple",
    category: "risk",
    range: "0.5-3.0",
    default: 1.5,
    impact: "Higher values = wider stop losses, less frequent stops"
  },
  tp_atr: {
    name: "Take Profit ATR",
    description: "Take profit distance as ATR multiple",
    category: "risk",
    range: "1.0-5.0",
    default: 2.0,
    impact: "Higher values = larger profit targets"
  },
  signal_threshold: {
    name: "Signal Threshold",
    description: "Minimum confidence score required for trade execution",
    category: "ml",
    range: "0.3-0.8",
    default: 0.5,
    impact: "Higher values = fewer but higher quality signals"
  },
  max_risk_per_trade: {
    name: "Max Risk Per Trade",
    description: "Maximum percentage of account to risk per trade",
    category: "risk",
    range: "0.5-5.0",
    default: 2.0,
    impact: "Higher values = more aggressive position sizing"
  },
  model_confidence_threshold: {
    name: "ML Confidence",
    description: "Minimum machine learning model confidence required",
    category: "ml",
    range: "0.6-0.9",
    default: 0.75,
    impact: "Higher values = more selective ML predictions"
  },
  volatility_threshold: {
    name: "Volatility Filter",
    description: "Maximum ATR volatility to allow trading",
    category: "filter",
    range: "0.001-0.01",
    default: 0.005,
    impact: "Lower values = avoid high volatility periods"
  }
};
