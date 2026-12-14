export interface UserConfiguration {
  daily_loss_limit: number;
  daily_sl_enabled?: boolean;
  lot_size?: number;
  symbols_enabled: string[];
  strategy_params: Record<string, unknown>;
  is_running: boolean;
  active_strategy_name?: string | null;
  trading_mode: 'paper' | 'live';
  trading_provider: 'mt5' | 'delta';
  trading_enabled: boolean;
  mt5_trading_enabled: boolean;
  delta_trading_enabled: boolean;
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
  symbols: string[];
  enabled_symbol_names: string[];
  performance: Record<string, number>;
  real_performance: Record<string, number>;
  is_active: boolean;
  live_enabled: boolean;
  live_status: 'running' | 'stopped' | 'starting' | 'stopping' | 'error';
  live_symbols: string[];
  live_error?: string | null;
  source_files?: StrategySourceFile[];
  backtests?: StrategyBacktestCatalog;
}

export interface StrategySourceFile {
  kind: 'python' | 'mql5' | 'pine' | 'documentation' | 'configuration' | 'schema';
  path: string;
}

export interface StrategyBacktestRun {
  id: string;
  engine: string;
  strategy: string;
  preset: string;
  symbol: string;
  timeframe: string;
  start: string | null;
  end: string | null;
  created_at: string | number;
  window?: { start: string | null; end: string | null; rows: number | null };
  metrics: Record<string, number | null>;
  fee_regime?: {
    profile: string;
    key: string | null;
    label: string | null;
  };
}

export interface StrategyBacktestCatalog {
  status: 'verified' | 'needs_run';
  required: Array<{ symbol: string; timeframe: string }>;
  runs: StrategyBacktestRun[];
}

export interface DeploymentState {
  strategy: string | null;
  symbols: string[];
  trading_enabled: boolean;
  is_running: boolean;
  trading_mode: 'paper' | 'live';
  allow_live_trading: boolean;
  last_error?: string | null;
}
