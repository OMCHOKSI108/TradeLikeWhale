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
  const [symbolSelection, setSymbolSelection] = useState<Record<string, string[]>>({});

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
    strategiesData,
    isLoading,
    bestStrategyData,
    activateStrategyMutation,
    strategies,
    deployment,
    deployMutation,
    stopMutation,
    flattenMutation,
    symbolsFor,
    toggleSymbol,
    handleDeploy,
    handleActivateStrategy,
  };
}
