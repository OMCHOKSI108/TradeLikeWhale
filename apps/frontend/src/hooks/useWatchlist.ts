'use client';

import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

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
}

export interface WatchlistResponse {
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
  return useQuery<WatchlistResponse>({
    queryKey: ['watchlist'],
    queryFn: async () => (await api.get<WatchlistResponse>('/api/watchlist')).data,
    refetchInterval: 1000,
  });
}

export function useSymbolSearch(query: string) {
  const [debounced, setDebounced] = useState(query);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(query), 180);
    return () => clearTimeout(timer);
  }, [query]);

  return useQuery<SymbolSearchResponse>({
    queryKey: ['symbols-search', debounced],
    queryFn: async () =>
      (await api.get<SymbolSearchResponse>('/api/symbols/search', { params: { q: debounced, limit: 40 } })).data,
  });
}

export function useAddWatchlistSymbol() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (symbol: string) =>
      (await api.post<WatchlistResponse>('/api/watchlist/symbols', { symbol })).data,
    onSuccess: (data) => {
      queryClient.setQueryData(['watchlist'], data);
    },
  });
}

export function useRemoveWatchlistSymbol() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (symbol: string) =>
      (await api.delete<WatchlistResponse>('/api/watchlist/symbols', { params: { symbol } })).data,
    onSuccess: (data) => {
      queryClient.setQueryData(['watchlist'], data);
    },
  });
}
