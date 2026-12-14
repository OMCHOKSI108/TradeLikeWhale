'use client';

import { useMemo, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';

import api from '@/lib/api';
import type { BacktestDetail, BacktestManifest, BacktestTrade } from '../definitions';
import type { BacktestFilters } from './BacktestsFilters';

export type TradeSort = 'entry_time' | 'net_pnl' | 'bars_held' | 'balance_after';

function sortValue(trade: BacktestTrade, key: TradeSort): string | number {
  if (key === 'entry_time') return trade.entry_time ?? '';
  if (key === 'balance_after') return trade.balance_after ?? 0;
  return trade[key] ?? 0;
}

export function useBacktestsPageState() {
  const params = useSearchParams();
  const requested = params.get('run') ?? '';
  const [selectedId, setSelectedId] = useState('');
  const [tradePage, setTradePage] = useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [sortKey, setSortKey] = useState<TradeSort>('entry_time');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc');
  const [showCsv, setShowCsv] = useState(false);
  const [filters, setFilters] = useState<BacktestFilters>({
    strategy: '',
    symbol: '',
    timeframe: '',
    engine: '',
    start: '',
    end: '',
  });

  const catalog = useQuery({
    queryKey: ['backtest-runs-catalog'],
    queryFn: async () =>
      (await api.get<{ runs: BacktestManifest[] }>('/api/research/backtests')).data.runs,
  });

  const runs = useQuery({
    queryKey: ['backtest-runs', filters],
    queryFn: async () => {
      const params = Object.fromEntries(
        Object.entries(filters).filter(([, value]) => Boolean(value)),
      );
      return (await api.get<{ runs: BacktestManifest[] }>('/api/research/backtests', { params }))
        .data.runs;
    },
  });
  const stored = runs.data ?? [];
  const activeId =
    (selectedId && stored.some(run => run.id === selectedId) ? selectedId : '') ||
    (requested && stored.some(run => run.id === requested) ? requested : '') ||
    stored[0]?.id ||
    '';
  const active = stored.find(run => run.id === activeId);

  const detail = useQuery({
    queryKey: ['backtest-detail', activeId],
    enabled: Boolean(activeId),
    queryFn: async () =>
      (
        await api.get<BacktestDetail>(
          `/api/research/backtests/${encodeURIComponent(activeId)}`,
          { params: Object.fromEntries(Object.entries(filters).filter(([, value]) => Boolean(value))) },
        )
      ).data,
  });

  const report = useQuery({
    queryKey: ['backtest-report', activeId],
    enabled: Boolean(active?.files?.report),
    retry: false,
    queryFn: async () =>
      (
        await api.get<string>(
          `/api/research/backtests/${encodeURIComponent(activeId)}/files/report.md`,
          { responseType: 'text' },
        )
      ).data,
  });

  const csv = useQuery({
    queryKey: ['backtest-csv', activeId],
    enabled: Boolean(showCsv && activeId && active?.files?.trades),
    retry: false,
    queryFn: async () =>
      (
        await api.get<string>(
          `/api/research/backtests/${encodeURIComponent(activeId)}/files/trades.csv`,
          {
            responseType: 'text',
            params: Object.fromEntries(
              Object.entries(filters).filter(([key, value]) =>
                (key === 'start' || key === 'end') && Boolean(value),
              ),
            ),
          },
        )
      ).data,
  });

  const select = (id: string) => {
    setSelectedId(id);
    setTradePage(0);
    setShowCsv(false);
  };

  const sortedTrades = useMemo(() => {
    const rows = [...(detail.data?.trades ?? [])];
    rows.sort((left, right) => {
      const a = sortValue(left, sortKey);
      const b = sortValue(right, sortKey);
      const comparison =
        typeof a === 'string' || typeof b === 'string'
          ? String(a).localeCompare(String(b))
          : a - b;
      return comparison * (sortDir === 'asc' ? 1 : -1);
    });
    return rows;
  }, [detail.data?.trades, sortKey, sortDir]);

  const pageCount = Math.max(1, Math.ceil(sortedTrades.length / pageSize));
  const currentPage = Math.min(tradePage, pageCount - 1);
  const pageTrades = sortedTrades.slice(currentPage * pageSize, (currentPage + 1) * pageSize);

  const toggleSort = (key: TradeSort) => {
    if (key === sortKey) {
      setSortDir(direction => (direction === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir(key === 'net_pnl' || key === 'balance_after' ? 'desc' : 'asc');
    }
    setTradePage(0);
  };

  const changePageSize = (size: number) => {
    setPageSize(size);
    setTradePage(0);
  };

  const setFilter = (key: keyof BacktestFilters, value: string) => {
    setFilters(current => ({ ...current, [key]: value }));
    setSelectedId('');
    setTradePage(0);
  };

  const download = async (
    name: string,
    range: Pick<BacktestFilters, 'start' | 'end'> = filters,
  ) => {
    const params =
      name === 'trades.csv'
        ? Object.fromEntries(Object.entries(range).filter(([, value]) => Boolean(value)))
        : undefined;
    const response = await api.get(
      `/api/research/backtests/${encodeURIComponent(activeId)}/files/${name}`,
      { responseType: 'blob', params },
    );
    const url = URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.download = `${activeId}-${name}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  return {
    runs,
    catalog,
    filters,
    setFilter,
    clearFilters: () => setFilters({ strategy: '', symbol: '', timeframe: '', engine: '', start: '', end: '' }),
    stored,
    active,
    activeId,
    detail,
    report,
    csv,
    showCsv,
    setShowCsv,
    select,
    sortedTrades,
    pageTrades,
    pageCount,
    currentPage,
    pageSize,
    changePageSize,
    setTradePage,
    sortKey,
    sortDir,
    toggleSort,
    download,
  };
}
