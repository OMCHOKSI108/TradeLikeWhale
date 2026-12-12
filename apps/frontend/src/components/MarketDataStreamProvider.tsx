'use client';

import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useConfig } from '@/hooks/useTradeData';
import { getToken } from '@/lib/auth';
import api from '@/lib/api';

type StreamStatus = 'CONNECTING' | 'LIVE' | 'RECONNECTING' | 'STALE' | 'DISCONNECTED' | 'ERROR';

export interface StreamMarketItem {
  symbol: string;
  available: boolean;
  last_price?: number | string | null;
  day_change?: number | string | null;
  day_change_percent?: number | string | null;
  status?: string;
  bid?: number;
  ask?: number;
  price?: number;
  spread?: number;
  change?: number;
  change_percent?: number;
  high_24h?: number;
  low_24h?: number;
  volume?: number;
  market_open?: boolean;
  updated_at?: string;
  market_data_status?: StreamStatus;
}

interface MarketDataStreamContextValue {
  status: StreamStatus;
  items: Record<string, StreamMarketItem>;
}

const MarketDataStreamContext = createContext<MarketDataStreamContextValue>({
  status: 'DISCONNECTED',
  items: {},
});

export function MarketDataStreamProvider({ children }: { children: React.ReactNode }) {
  const { data: config } = useConfig();
  const source = config?.trading_provider ?? 'mt5';
  const { data: watchlist } = useQuery<{ symbols: string[] }>({
    queryKey: ['watchlist', source],
    queryFn: async () => (await api.get('/api/watchlist', { params: { source } })).data,
    enabled: source === 'delta',
    staleTime: 0,
    refetchInterval: false,
  });
  const symbols = watchlist?.symbols ?? [];
  const symbolKey = symbols.join('\u0000');
  const [status, setStatus] = useState<StreamStatus>('DISCONNECTED');
  const [items, setItems] = useState<Record<string, StreamMarketItem>>({});

  useEffect(() => {
    if (source !== 'delta') {
      return;
    }
    const subscribedSymbols = symbolKey ? symbolKey.split('\u0000') : [];
    let socket: WebSocket | null = null;
    let reconnectTimer: number | undefined;
    let stopped = false;
    let attempts = 0;

    const connect = () => {
      if (stopped) return;
      setStatus(attempts ? 'RECONNECTING' : 'CONNECTING');
      const base = process.env.NEXT_PUBLIC_WS_URL || `ws://${window.location.hostname}:8000/api/ws/market-data`;
      const url = new URL(base);
      url.searchParams.set('source', 'delta');
      const token = getToken();
      if (token) url.searchParams.set('token', token);
      socket = new WebSocket(url.toString());
      socket.onopen = () => {
        attempts = 0;
        setStatus('LIVE');
        socket?.send(JSON.stringify({ action: 'subscribe', symbols: subscribedSymbols }));
      };
      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as { type?: string; items?: StreamMarketItem[]; item?: StreamMarketItem };
          if (message.type === 'snapshot' && message.items) {
            setItems(Object.fromEntries(message.items.map((item) => [item.symbol, normalizeItem(item)])));
          } else if (message.type === 'update' && message.item) {
            const item = normalizeItem(message.item);
            setItems((previous) => ({ ...previous, [item.symbol]: item }));
          }
        } catch {
          setStatus('ERROR');
        }
      };
      socket.onerror = () => setStatus('ERROR');
      socket.onclose = () => {
        if (stopped) return;
        attempts += 1;
        setStatus('RECONNECTING');
        const delay = Math.min(30000, 1000 * 2 ** Math.min(attempts, 5)) + Math.random() * 250;
        reconnectTimer = window.setTimeout(connect, delay);
      };
    };

    connect();
    return () => {
      stopped = true;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, [source, symbolKey]);

  const value = useMemo(
    () => ({ status: source === 'delta' ? status : 'DISCONNECTED', items: source === 'delta' ? items : {} }),
    [source, status, items],
  );
  return <MarketDataStreamContext.Provider value={value}>{children}</MarketDataStreamContext.Provider>;
}

export function useMarketDataStream() {
  return useContext(MarketDataStreamContext);
}

function normalizeItem(item: StreamMarketItem): StreamMarketItem {
  const normalized: StreamMarketItem = {
    ...item,
    price: toNumber(item.price ?? item.last_price),
    change: toNumber(item.change ?? item.day_change),
    change_percent: toNumber(item.change_percent ?? item.day_change_percent),
    market_data_status: item.market_data_status ?? (item.status as StreamStatus | undefined),
  };
  const numeric = ['bid', 'ask', 'price', 'spread', 'change', 'change_percent', 'high_24h', 'low_24h', 'volume'] as const;
  normalized.available = normalized.market_data_status === 'LIVE' || normalized.available;
  for (const key of numeric) {
    const value = normalized[key];
    if (typeof value === 'string') normalized[key] = Number(value) as never;
  }
  normalized.market_open = normalized.market_data_status === 'LIVE';
  return normalized;
}

function toNumber(value: number | string | null | undefined): number | undefined {
  if (value === null || value === undefined) return undefined;
  return typeof value === 'number' ? value : Number(value);
}
