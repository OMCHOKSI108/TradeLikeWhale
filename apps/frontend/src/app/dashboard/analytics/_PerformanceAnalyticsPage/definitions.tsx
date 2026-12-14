'use client';


export interface PerformanceMetrics {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  total_profit: number;
  total_loss: number;
  net_profit: number;
  average_profit: number;
  average_loss: number;
  profit_factor: number | null;
  max_drawdown: number;
  max_drawdown_date: string;
  consecutive_wins: number;
  consecutive_losses: number;
  max_consecutive_winning_trades: number;
  max_consecutive_losing_trades: number;
  current_winning_trade_streak: number;
  current_losing_trade_streak: number;
  average_winning_streak: number;
  average_losing_streak: number;
  max_consecutive_winning_months: number;
  max_consecutive_losing_months: number;
  current_winning_month_streak: number;
  current_losing_month_streak: number;
  largest_win: number;
  largest_loss: number;
  sharpe_ratio?: number | null;
  breakeven_trades: number;
  calmar_ratio?: number;
  recovery_factor?: number;
}

export interface SymbolPerformance {
  symbol: string;
  trades: number;
  profit: number;
  win_rate: number;
  profit_factor?: number | null;
}

export interface EquityPoint {
  date: string;
  equity: number;
  balance: number;
  drawdown: number;
}

export interface DailyPerformance {
  date: string;
  profit: number;
  trades: number;
}

export interface StrategyPerformance {
  strategy: string;
  trades: number;
  winning: number;
  losing: number;
  profit: number;
  win_rate: number;
  profit_factor: number | null;
}

export interface MonthlyPerformance {
  month: string;
  profit: number;
  trades: number;
  winning: number;
  losing: number;
  win_rate: number;
  profit_factor: number | null;
  average_profit: number;
  average_loss: number;
  return_pct: number | null;
}

export interface PerformanceData {
  metrics: PerformanceMetrics;
  equity_curve: EquityPoint[];
  daily_performance: DailyPerformance[];
  symbol_breakdown: SymbolPerformance[];
  strategy_breakdown: StrategyPerformance[];
  monthly_performance: MonthlyPerformance[];
  drawdown_periods: Array<{
    start_date: string;
    end_date: string;
    max_drawdown: number;
    duration: number;
  }>;
}

export const COLORS = ['#00C4F4', '#00E6A3', '#FFB800', '#FF6B6B', '#8B5CF6', '#06FFA5'];
export const EMPTY_PERFORMANCE: PerformanceData = {
  "metrics": {
    "total_trades": 0,
    "winning_trades": 0,
    "losing_trades": 0,
    "win_rate": 0,
    "total_profit": 0,
    "total_loss": 0,
    "net_profit": 0,
    "average_profit": 0,
    "average_loss": 0,
    "profit_factor": null,
    "max_drawdown": 0,
    "max_drawdown_date": "",
    "consecutive_wins": 0,
    "consecutive_losses": 0,
    "max_consecutive_winning_trades": 0,
    "max_consecutive_losing_trades": 0,
    "current_winning_trade_streak": 0,
    "current_losing_trade_streak": 0,
    "average_winning_streak": 0,
    "average_losing_streak": 0,
    "max_consecutive_winning_months": 0,
    "max_consecutive_losing_months": 0,
    "current_winning_month_streak": 0,
    "current_losing_month_streak": 0,
    "largest_win": 0,
    "largest_loss": 0,
    "breakeven_trades": 0
  },
  "equity_curve": [],
  "daily_performance": [],
  "symbol_breakdown": [],
  "strategy_breakdown": [],
  "monthly_performance": [],
  "drawdown_periods": []
};
