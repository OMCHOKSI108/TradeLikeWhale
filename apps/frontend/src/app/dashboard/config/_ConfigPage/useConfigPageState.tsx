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
    tradingMode: 'live' as 'paper' | 'live',
    tradingProvider: 'mt5' as 'mt5' | 'delta',
    tradingEnabled: false,
    mt5TradingEnabled: true,
    deltaTradingEnabled: false,
    allowLiveTrading: false,
    riskPerTrade: 0.01,
    maxPositions: 5,
    maxDrawdownPercent: 10,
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
        tradingMode: currentConfig.trading_mode,
        tradingProvider: currentConfig.trading_provider,
        tradingEnabled: currentConfig.trading_enabled,
        mt5TradingEnabled: currentConfig.mt5_trading_enabled,
        deltaTradingEnabled: currentConfig.delta_trading_enabled,
        allowLiveTrading: currentConfig.allow_live_trading,
        riskPerTrade: currentConfig.risk_per_trade,
        maxPositions: currentConfig.max_positions,
        maxDrawdownPercent: currentConfig.max_drawdown_percent,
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
const configPayload = (symbols = selectedSymbols) => ({
  daily_loss_limit: riskConfig.dailyLossLimit,
  daily_sl_enabled: riskConfig.dailySlEnabled,
  lot_size: riskConfig.lotSize,
  symbols_enabled: symbols,
  strategy_params: strategyParams,
  is_running: currentConfig?.is_running ?? false,
  trading_mode: riskConfig.tradingMode,
  trading_provider: riskConfig.tradingProvider,
  trading_enabled: riskConfig.tradingEnabled,
  mt5_trading_enabled: riskConfig.mt5TradingEnabled,
  delta_trading_enabled: riskConfig.deltaTradingEnabled,
  allow_live_trading: riskConfig.allowLiveTrading,
  risk_per_trade: riskConfig.riskPerTrade,
  max_positions: riskConfig.maxPositions,
  max_drawdown_percent: riskConfig.maxDrawdownPercent,
});
const handleSymbolAdd = (symbol: string) => {
    const newSymbols = [...selectedSymbols, symbol];
    setSelectedSymbols(newSymbols);
    // Auto-save symbol configuration
    updateConfigMutation.mutate(configPayload(newSymbols));
  };
const handleSymbolRemove = (symbol: string) => {
    const newSymbols = selectedSymbols.filter(s => s !== symbol);
    setSelectedSymbols(newSymbols);
    // Auto-save symbol configuration
    updateConfigMutation.mutate(configPayload(newSymbols));
  };
const handleRiskUpdate = () => {
    updateConfigMutation.mutate(configPayload());
  };
const handleStrategyUpdate = () => {
    updateConfigMutation.mutate(configPayload());
  };
return { currentConfig, isLoading, selectedSymbols, setSelectedSymbols, riskConfig, setRiskConfig, strategyParams, setStrategyParams, paramsScope, setParamsScope, updateConfigMutation, getScopedParams, setScopedParams, handleSymbolAdd, handleSymbolRemove, handleRiskUpdate, handleStrategyUpdate };
}
