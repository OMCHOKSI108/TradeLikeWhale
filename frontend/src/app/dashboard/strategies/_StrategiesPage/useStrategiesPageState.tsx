'use client';

import { useState } from 'react';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import type { StrategySummary } from '@/lib/domain';

function errorMessage(error: unknown): string {
  if (error && typeof error === 'object' && 'message' in error) {
    return String((error as { message: unknown }).message);
  }
  return 'Strategy activation request failed';
}

export function useStrategiesPageState() {
  const queryClient = useQueryClient();
  const [focusedStrategy, setFocusedStrategy] = useState<string | null>(null);
  const [symbolSelection, setSymbolSelection] = useState<Record<string, string[]>>({});
  const [backtestCommandId, setBacktestCommandId] = useState<string | null>(null);

  const { data: strategiesData, isLoading } = useQuery({
    queryKey: ['strategies'],
    queryFn: () => api.get('/api/strategies').then(res => res.data),
  });
  const { data: bestStrategyData } = useQuery({
    queryKey: ['best-strategy'],
    queryFn: () => api.get('/api/strategies/best').then(res => res.data),
  });
  const backtestJob = useQuery({
    queryKey: ['strategy-backtest-job', backtestCommandId],
    enabled: Boolean(backtestCommandId),
    queryFn: async () => (await api.get(`/api/commands/${backtestCommandId}`)).data,
    refetchInterval: query =>
      ['pending', 'processing', 'running', 'queued'].includes(query.state.data?.status ?? '')
        ? 1500
        : false,
    refetchOnWindowFocus: false,
  });

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['config'] });
    queryClient.invalidateQueries({ queryKey: ['strategies'] });
    queryClient.invalidateQueries({ queryKey: ['stats'] });
  };

  const toggleLiveMutation = useMutation({
    mutationFn: ({ strategy, enabled, symbols }: { strategy: string; enabled: boolean; symbols: string[] }) =>
      api.post(`/api/strategies/${encodeURIComponent(strategy)}/live`, { enabled, symbols }).then(res => res.data),
    onSuccess: refresh,
    onError: (error: unknown) => alert(errorMessage(error)),
  });

  const runBacktestMutation = useMutation({
    mutationFn: (input: {
      strategy: string;
      symbol: string;
      timeframe: string;
      start: string;
      end: string;
      initial_balance: number;
    }) =>
      api.post('/api/research/jobs', {
        kind: input.strategy === 'TrendlineBreakTrendVol' ? 'trendline' : 'strategy_backtest',
        preset: input.strategy === 'TrendlineBreakTrendVol' ? 'trend_vol' : 'trend_vol',
        strategy: input.strategy,
        symbol: input.symbol,
        timeframe: input.timeframe,
        start: input.start || null,
        end: input.end || null,
        initial_balance: input.initial_balance,
        sizing_mode: 'risk_percent',
        risk_percent: 1,
      }).then(res => res.data),
    onSuccess: data => {
      setBacktestCommandId(data.command_id);
      queryClient.invalidateQueries({ queryKey: ['strategies'] });
    },
  });

  const strategies: StrategySummary[] = strategiesData?.strategies || [];

  const symbolsFor = (strategy: StrategySummary): string[] => {
    const chosen = symbolSelection[strategy.name];
    if (chosen) return chosen;
    if (strategy.live_symbols?.length) return strategy.live_symbols;
    if (strategy.enabled_symbol_names?.length) return strategy.enabled_symbol_names;
    return strategy.symbols ?? [];
  };

  const toggleSymbol = (strategy: StrategySummary, symbol: string) => {
    const current = symbolsFor(strategy);
    const next = current.includes(symbol)
      ? current.filter(item => item !== symbol)
      : [...current, symbol];
    setSymbolSelection(previous => ({ ...previous, [strategy.name]: next }));
  };

  const handleToggleLive = (strategy: StrategySummary, enabled: boolean) => {
    const symbols = symbolsFor(strategy);
    if (enabled && !symbols.length) {
      alert('Enable at least one symbol before starting a strategy.');
      return;
    }
    toggleLiveMutation.mutate({ strategy: strategy.name, enabled, symbols });
  };

  return {
    queryClient,
    focusedStrategy,
    setFocusedStrategy,
    strategiesData,
    isLoading,
    bestStrategyData,
    toggleLiveMutation,
    strategies,
    runBacktestMutation,
    backtestJob,
    symbolsFor,
    toggleSymbol,
    handleToggleLive,
  };
}
