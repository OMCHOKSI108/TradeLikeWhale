'use client';


export interface DashboardStats {
  running: boolean;
  daily_pnl: number;
  active_trades: number;
  balance: number;
  equity: number;
  total_trades_today?: number;
  win_rate_today?: number;
}

export interface RiskStatus {
  daily_loss: number;
  daily_loss_limit: number;
  total_open_positions: number;
  total_margin_used: number;
  account_balance: number;
  account_equity: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
}