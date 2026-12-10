'use client';

export interface BacktestMetrics {
  net_profit: number | null;
  return_pct: number;
  profit_factor: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  total_trades: number;
  win_rate: number;
  expectancy: number;
  total_r: number;
  sharpe: number;
  exposure_pct: number;
  positive_months: number;
  total_months: number;
  max_losing_streak: number;
  best_trade: number;
  worst_trade: number;
}

export interface BacktestManifest {
  id: string;
  engine: string;
  strategy: string;
  preset: string;
  symbol: string;
  timeframe: string;
  start: string | null;
  end: string | null;
  created_at: string;
  window: { start: string; end: string; rows: number };
  metrics: BacktestMetrics;
  costs: Record<string, unknown>;
  files: Record<string, string>;
}

export interface BacktestTrade {
  side: string;
  entry_time: string;
  exit_time: string;
  entry_price: number;
  exit_price: number;
  volume: number;
  sl_initial: number;
  tp: number;
  exit_reason: string;
  bars_held: number;
  gross_pnl: number;
  commission: number;
  net_pnl: number;
  r_multiple: number;
  balance_after: number;
}

export interface PeriodBucket {
  key: string;
  net_pnl: number;
  trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  avg_pnl: number;
}

export interface MonthlyRow {
  month: string;
  start_balance: number | null;
  end_balance: number | null;
  return_pct: number;
  net_pnl: number;
  trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  profit_factor: number;
}

export interface EquityPoint {
  time: string;
  balance: number;
  equity: number;
  drawdown_pct: number;
}

export interface BacktestSummary {
  symbol: string;
  timeframe: string;
  data_start: string;
  data_end: string;
  rows: number;
  initial_balance: number;
  final_balance: number;
  final_equity: number;
  net_profit: number;
  return_pct: number;
  gross_profit: number;
  gross_loss: number;
  commission: number;
  profit_factor: number;
  total_trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  expectancy: number;
  avg_win: number;
  avg_loss: number;
  best_trade: number;
  worst_trade: number;
  total_r: number;
  avg_bars_held: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  max_drawdown_peak: string | null;
  max_drawdown_trough: string | null;
  max_losing_streak: number;
  max_losing_streak_pnl: number;
  max_winning_streak: number;
  sharpe: number;
  exposure_pct: number;
  skipped: number;
  positive_months: number;
  total_months: number;
  monthly: MonthlyRow[];
  rules?: {
    no_trade_weekdays?: number[];
    weekend_handling?: string;
  };
}

export interface BacktestExtremes {
  best_trade?: BacktestTrade;
  worst_trade?: BacktestTrade;
  best_r?: BacktestTrade;
  worst_r?: BacktestTrade;
  max_win?: number;
  max_loss?: number;
}

export interface BacktestDetail {
  manifest: BacktestManifest;
  summary: BacktestSummary;
  equity: EquityPoint[];
  yearly: PeriodBucket[];
  daily: PeriodBucket[];
  extremes: BacktestExtremes;
  trades: BacktestTrade[];
}

export interface Dataset {
  symbol: string;
  timeframe: string;
  bytes: number;
  supported: boolean;
  ask_source: 'feed' | 'synthetic' | null;
  derived_from?: string;
}

export interface LaunchInput {
  symbol: string;
  timeframe: string;
  preset: string;
  start: string;
  end: string;
  initial_balance: number;
}

export interface StoredRun {
  id: string;
  created_at: string;
  result: string;
  metrics: BacktestMetrics;
}
