export interface UserConfiguration {
  daily_loss_limit: number;
  daily_sl_enabled?: boolean;
  lot_size?: number;
  symbols_enabled: string[];
  strategy_params: Record<string, unknown>;
  is_running: boolean;
  active_strategy_name?: string | null;
  trading_mode: 'paper' | 'live';
  trading_enabled: boolean;
  allow_live_trading: boolean;
  risk_per_trade: number;
  max_positions: number;
  max_drawdown_percent: number;
}

export interface StrategySummary {
  name: string;
  description: string;
  symbols_count: number;
  enabled_symbols: number;
  performance: Record<string, number>;
  real_performance: Record<string, number>;
  is_active: boolean;
}
