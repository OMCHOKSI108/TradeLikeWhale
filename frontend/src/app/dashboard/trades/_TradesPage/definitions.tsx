'use client';


export interface Trade {
  ticket: number;
  symbol: string;
  type: 'buy' | 'sell';
  volume: number;
  price: number;
  sl: number;
  tp: number;
  profit: number;
  comment: string;
  time: string;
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