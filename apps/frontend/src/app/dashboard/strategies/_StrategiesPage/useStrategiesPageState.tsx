'use client';

import { useState } from 'react';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import type { DeploymentState, StrategySummary } from '@/lib/domain';

function errorMessage(error: unknown): string {
  if (error && typeof error === 'object' && 'message' in error) {
    return String((error as { message: unknown }).message);
  }
  return 'Deployment request failed';
}

export function useStrategiesPageState() {
  const queryClient = useQueryClient();
  const [selectedStrategy, setSelectedStrategy] = useState<string | null>(null);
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
  const { data: deployment } = useQuery<DeploymentState>({
    queryKey: ['deployment'],
    queryFn: () => api.get('/api/deployment').then(res => res.data),
    refetchInterval: 2000,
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
    queryClient.invalidateQueries({ queryKey: ['deployment'] });
    queryClient.invalidateQueries({ queryKey: ['strategies'] });
    queryClient.invalidateQueries({ queryKey: ['stats'] });
  };

  const activateStrategyMutation = useMutation({
    mutationFn: (strategyName: string) =>
      api.post(`/api/strategies/${strategyName}/activate`).then(res => res.data),
    onSuccess: () => {
      refresh();
      alert('Strategy selected. Use the ON switch to deploy it live.');
    },
    onError: (error: unknown) => alert(errorMessage(error)),
  });

  const deployMutation = useMutation({
    mutationFn: ({ strategy, symbols }: { strategy: string; symbols: string[] }) =>
      api.post('/api/deployment/start', { strategy, symbols }).then(res => res.data),
    onSuccess: refresh,
    onError: (error: unknown) => alert(errorMessage(error)),
  });

  const stopMutation = useMutation({
    mutationFn: () => api.post('/api/deployment/stop').then(res => res.data),
    onSuccess: refresh,
    onError: (error: unknown) => alert(errorMessage(error)),
  });

  const flattenMutation = useMutation({
    mutationFn: () => api.post('/api/deployment/flatten').then(res => res.data),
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
    if (deployment?.strategy === strategy.name && deployment.symbols?.length) {
      return deployment.symbols;
    }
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

  const handleDeploy = (strategy: StrategySummary, enabled: boolean) => {
    if (enabled) {
      const symbols = symbolsFor(strategy);
      if (!symbols.length) {
        alert('Select at least one symbol before deploying.');
        return;
      }
      if (!deployment?.allow_live_trading) {
        alert('Live trading is not authorized. Enable live trading in settings first.');
        return;
      }
      if (
        confirm(
          `Deploy ${strategy.name} live on ${symbols.join(', ')}? This sends real MT5 orders.`
        )
      ) {
        setSelectedStrategy(strategy.name);
        deployMutation.mutate({ strategy: strategy.name, symbols });
      }
      return;
    }
    if (confirm('Stop new entries? Open positions stay protected by their SL/TP.')) {
      stopMutation.mutate();
    }
  };

  const handleActivateStrategy = (strategyName: string) => {
    if (confirm(`Select strategy "${strategyName}"? Deployment stays off until you switch it on.`)) {
      activateStrategyMutation.mutate(strategyName);
    }
  };

  return {
    queryClient,
    selectedStrategy,
    setSelectedStrategy,
    focusedStrategy,
    setFocusedStrategy,
    strategiesData,
    isLoading,
    bestStrategyData,
    activateStrategyMutation,
    strategies,
    deployment,
    deployMutation,
    stopMutation,
    flattenMutation,
    runBacktestMutation,
    backtestJob,
    symbolsFor,
    toggleSymbol,
    handleDeploy,
    handleActivateStrategy,
  };
}
