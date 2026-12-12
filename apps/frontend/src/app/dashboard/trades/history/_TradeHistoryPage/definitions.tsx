'use client';


export interface TradeHistory {
  id: number;
  ticket: number;
  symbol: string;
  trade_type: 'buy' | 'sell';
  volume: number;
  open_price: number;
  close_price?: number;
  sl?: number;
  tp?: number;
  profit: number;
  commission?: number;
  swap?: number;
  comment: string;
  strategy?: string;
  execution_source: string;
  open_time: string;
  close_time?: string;
  duration?: number;
  status: 'open' | 'closed' | 'cancelled';
}

export interface PaginationInfo {
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface TradeHistoryResponse {
  trades: TradeHistory[];
  pagination: PaginationInfo;
  filters: {
    symbol?: string;
    trade_type?: string;
    status?: string;
    start_date?: string;
    end_date?: string;
    min_profit?: number;
    max_profit?: number;
  };
}
