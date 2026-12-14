'use client';

export interface BacktestMetrics {
  initial_balance?: number;
  overall_balance?: number;
  total_deposits?: number;
  total_withdrawals?: number;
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
  contract?: {
    size?: number;
    point?: number;
    lot_min?: number;
    lot_step?: number;
    lot_max?: number;
    leverage?: number;
    quote_is_jpy?: boolean;
  };
  files: Record<string, string>;
  fee_regime?: {
    profile: string;
    key: string | null;
    label: string | null;
  };
  split?: unknown;
}

export interface BacktestTrade {
  id?: string;
  side: string;
  entry_time: string;
  exit_time: string;
  entry_price: number;
  exit_price: number;
  entry_fill_price?: number;
  exit_fill_price?: number;
  volume: number;
  quantity?: number;
  sl_initial: number | null;
  tp: number | null;
  exit_reason: string;
  bars_held: number;
  gross_pnl: number;
  commission: number;
  gst?: number;
  spread_cost?: number;
  slippage_cost?: number;
  funding?: number;
  costs?: number;
  net_pnl: number;
  points?: number | null;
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
  return_pct: number | null;
  net_pnl: number;
  deposit?: number | null;
  withdrawal?: number | null;
  trades: number;
  wins: number;
  losses: number;
  win_rate: number;
  profit_factor: number | null;
  costs?: number | null;
  points?: number | null;
  rejected_orders?: number | null;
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
  mode?: string;
  initial_balance: number;
  monthly_reset_balance?: number | null;
  final_balance: number;
  final_equity: number;
  overall_balance?: number;
  total_deposits?: number | null;
  total_withdrawals?: number | null;
  net_profit: number;
  return_pct: number;
  captured_points?: number | null;
  average_points?: number | null;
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
  total_r: number | null;
  avg_bars_held: number;
  max_drawdown: number;
  max_drawdown_pct: number;
  max_drawdown_peak: string | null;
  max_drawdown_trough: string | null;
  max_losing_streak: number | null;
  max_losing_streak_pnl: number | null;
  max_winning_streak: number | null;
  sharpe: number;
  exposure_pct: number;
  skipped: number;
  positive_months: number | null;
  total_months: number | null;
  monthly: MonthlyRow[];
  rules?: {
    no_trade_weekdays?: number[];
    weekend_handling?: string;
  };
  regime?: string;
  regime_label?: string | null;
  exit_reasons?: Record<string, number>;
  long_trades?: number;
  short_trades?: number;
  costs?: Record<string, unknown>;
  split?: unknown;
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

export type { Dataset, LaunchInput, StoredRun } from './legacy';
