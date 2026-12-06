'use client';
import type { StrategyParams } from '@/components/_StrategyParamsEditor/definitions';

import { useState } from 'react';

import { useConfig, useUpdateConfig } from '@/hooks/useTradeData';

export function useConfigPageState() {
const { data: currentConfig, isLoading } = useConfig();
const [selectedSymbols, setSelectedSymbols] = useState<string[]>([
    'EURUSD', 'GBPUSD', 'USDJPY', 'BTCUSD#', 'ETHUSD#'
  ]);
const [riskConfig, setRiskConfig] = useState({
    dailyLossLimit: 100,
    dailySlEnabled: true,
    lotSize: 0.01,
  });
const [strategyParams, setStrategyParams] = useState<Record<string, unknown>>({});
const [paramsScope, setParamsScope] = useState<string>('global');
const updateConfigMutation = useUpdateConfig();
const [previousConfig, setPreviousConfig] = useState(currentConfig);
if (currentConfig && currentConfig !== previousConfig) {
    setPreviousConfig(currentConfig);
    if (currentConfig) {
      setSelectedSymbols(currentConfig.symbols_enabled || []);
      setRiskConfig({
        dailyLossLimit: currentConfig.daily_loss_limit,
        dailySlEnabled: currentConfig.daily_sl_enabled ?? true,
        lotSize: currentConfig.lot_size ?? 0.01,
      });
      setStrategyParams(currentConfig.strategy_params || {});
      setParamsScope('global');
    }
  }
const getScopedParams = () => {
    if (paramsScope === 'global') return strategyParams as StrategyParams;
    const scoped = strategyParams?.[paramsScope];
    return scoped && typeof scoped === 'object' ? scoped as StrategyParams : {};
  };
const setScopedParams = (newParams: StrategyParams) => {
    if (paramsScope === 'global') {
      // Merge so we don't blow away per-symbol dicts
      setStrategyParams((prev) => ({
        ...(prev || {}),
        ...(newParams || {}),
      }));
      return;
    }

    setStrategyParams((prev) => ({
      ...(prev || {}),
      [paramsScope]: newParams,
    }));
  };
const handleSymbolAdd = (symbol: string) => {
    const newSymbols = [...selectedSymbols, symbol];
    setSelectedSymbols(newSymbols);
    // Auto-save symbol configuration
    updateConfigMutation.mutate({
      daily_loss_limit: riskConfig.dailyLossLimit,
      daily_sl_enabled: riskConfig.dailySlEnabled,
      lot_size: riskConfig.lotSize,
      symbols_enabled: newSymbols,
      strategy_params: strategyParams,
      is_running: currentConfig?.is_running ?? false
    });
  };
const handleSymbolRemove = (symbol: string) => {
    const newSymbols = selectedSymbols.filter(s => s !== symbol);
    setSelectedSymbols(newSymbols);
    // Auto-save symbol configuration
    updateConfigMutation.mutate({
      daily_loss_limit: riskConfig.dailyLossLimit,
      daily_sl_enabled: riskConfig.dailySlEnabled,
      lot_size: riskConfig.lotSize,
      symbols_enabled: newSymbols,
      strategy_params: strategyParams,
      is_running: currentConfig?.is_running ?? false
    });
  };
const handleRiskUpdate = () => {
    updateConfigMutation.mutate({
      daily_loss_limit: riskConfig.dailyLossLimit,
      daily_sl_enabled: riskConfig.dailySlEnabled,
      lot_size: riskConfig.lotSize,
      symbols_enabled: selectedSymbols,
      strategy_params: strategyParams,
      is_running: currentConfig?.is_running ?? false
    });
  };
const handleStrategyUpdate = () => {
    updateConfigMutation.mutate({
      daily_loss_limit: riskConfig.dailyLossLimit,
      daily_sl_enabled: riskConfig.dailySlEnabled,
      lot_size: riskConfig.lotSize,
      symbols_enabled: selectedSymbols,
      strategy_params: strategyParams,
      is_running: currentConfig?.is_running ?? false
    });
  };
return { currentConfig, isLoading, selectedSymbols, setSelectedSymbols, riskConfig, setRiskConfig, strategyParams, setStrategyParams, paramsScope, setParamsScope, updateConfigMutation, getScopedParams, setScopedParams, handleSymbolAdd, handleSymbolRemove, handleRiskUpdate, handleStrategyUpdate };
}
