'use client';

/**
 * Shape of the older backtest contracts that are not served by the simple
 * engine. Kept out of `definitions.ts` so the main type module stays within
 * the repository's file-size limit.
 */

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
  metrics: {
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
  };
}
