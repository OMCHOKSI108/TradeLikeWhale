'use client';

import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import { useConfig } from '@/hooks/useTradeData';
import { useMarketDataStream } from '@/components/MarketDataStreamProvider';

export interface WatchlistQuoteItem {
  symbol: string;
  broker_symbol?: string;
  available: boolean;
  bid?: number;
  ask?: number;
  price?: number;
  spread?: number;
  digits?: number;
  description?: string;
  day_open?: number | null;
  prev_close?: number | null;
  change?: number | null;
  change_percent?: number | null;
  server_time?: number;
  market_open?: boolean;
}

export interface WatchlistResponse {
  source: 'mt5' | 'delta';
  symbols: string[];
  items: WatchlistQuoteItem[];
  stale: boolean;
  updated_at: string | null;
  mode: string | null;
  error: string | null;
}

export interface SymbolSearchResponse {
  symbols: string[];
  count: number;
  total_available?: number;
}

export function useWatchlist() {
  const { data: config } = useConfig();
  const source = config?.trading_provider ?? 'mt5';
  const stream = useMarketDataStream();
  const query = useQuery<WatchlistResponse>({
    queryKey: ['watchlist', source],
    queryFn: async () => (await api.get<WatchlistResponse>('/api/watchlist', { params: { source } })).data,
    refetchInterval: source === 'delta' ? false : 1000,
    refetchIntervalInBackground: true,
    staleTime: 0,
  });
  const liveItems = source === 'delta'
    ? query.data?.items.map((item) => stream.items[item.symbol] ? { ...item, ...stream.items[item.symbol] } : item)
    : query.data?.items;
  const data = query.data && liveItems ? { ...query.data, items: liveItems, stale: source === 'delta' ? stream.status !== 'LIVE' : query.data.stale } : query.data;
  return { ...query, data, source, streamStatus: stream.status };
}

export function useSymbolSearch(query: string, source: 'mt5' | 'delta') {
  const [debounced, setDebounced] = useState(query);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(query), 180);
    return () => clearTimeout(timer);
  }, [query]);

  return useQuery<SymbolSearchResponse>({
    queryKey: ['symbols-search', source, debounced],
    queryFn: async () =>
      (await api.get<SymbolSearchResponse>('/api/symbols/search', { params: { q: debounced, limit: 40, source } })).data,
  });
}

export function useAddWatchlistSymbol(source: 'mt5' | 'delta') {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (symbol: string) =>
      (await api.post<WatchlistResponse>('/api/watchlist/symbols', { symbol }, { params: { source } })).data,
    onSuccess: (data) => {
      queryClient.setQueryData(['watchlist', source], data);
    },
  });
}

export function useRemoveWatchlistSymbol(source: 'mt5' | 'delta') {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (symbol: string) =>
      (await api.delete<WatchlistResponse>('/api/watchlist/symbols', { params: { symbol, source } })).data,
    onSuccess: (data) => {
      queryClient.setQueryData(['watchlist', source], data);
    },
  });
}
