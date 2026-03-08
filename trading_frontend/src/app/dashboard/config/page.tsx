'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { useConfig, useUpdateConfig } from '@/hooks/useTradeData';
import { SearchSelect } from '@/components/ui/search-select';
import { StrategyParamsEditor } from '@/components/StrategyParamsEditor';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import TimeDisplay from '@/components/TimeDisplay';
import { MT5_SYMBOLS, SYMBOL_COUNT, getSymbolCategories } from '@/lib/symbols';
import { Settings, TrendingUp, Shield, Search, BarChart3 } from 'lucide-react';

export default function ConfigPage() {
  const { data: currentConfig, isLoading } = useConfig();

  // State for selected trading symbols
  const [selectedSymbols, setSelectedSymbols] = useState<string[]>([
    'EURUSD', 'GBPUSD', 'USDJPY', 'BTCUSD#', 'ETHUSD#'
  ]);

  const [riskConfig, setRiskConfig] = useState({
    dailyLossLimit: 100,
    dailySlEnabled: true,
    lotSize: 0.01,
  });

  const [strategyParams, setStrategyParams] = useState<Record<string, any>>({});
  const [paramsScope, setParamsScope] = useState<string>('global');

  const updateConfigMutation = useUpdateConfig();

  // Update local state when config loads
  React.useEffect(() => {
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
  }, [currentConfig]);

  const getScopedParams = () => {
    if (paramsScope === 'global') return strategyParams;
    const scoped = strategyParams?.[paramsScope];
    return scoped && typeof scoped === 'object' ? scoped : {};
  };

  const setScopedParams = (newParams: Record<string, any>) => {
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

  if (!currentConfig) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent"></div>
      </div>
    );
  }

  return (
    <div className="w-full h-full overflow-x-hidden">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
        <div className="bg-white border-b border-[var(--aws-gray-200)] px-6 py-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-[var(--aws-gray-900)] flex items-center gap-3">
                <Settings className="w-8 h-8 text-[var(--aws-orange)]" />
                Bot Configuration
              </h1>
              <p className="text-[var(--aws-gray-600)] mt-1">Symbols, risk settings, and strategy parameters</p>
            </div>
            <div className="aws-card px-4 py-3">
              <div className="text-xs text-[var(--aws-gray-600)]">Available Symbols</div>
              <div className="text-sm font-mono text-[var(--aws-light-blue)]">{SYMBOL_COUNT.toLocaleString()}</div>
            </div>
          </div>
        </div>

        <div className="px-6 pb-6">

          {/* Advanced Symbol Selection */}
          <div className="aws-card p-6 mt-6">
            <div className="flex items-center gap-3 mb-6">
              <Search className="w-6 h-6 text-[var(--aws-light-blue)]" />
              <h2 className="text-xl font-semibold text-[var(--aws-gray-900)]">Symbol Selection</h2>
              <div className="flex-1 flex justify-end">
                <div className="text-sm text-[var(--aws-gray-600)]">
                  {selectedSymbols.length} symbols selected
                </div>
              </div>
            </div>

            <div className="space-y-4">
              <div className="text-sm text-[var(--aws-gray-700)]">
                Select trading symbols from {SYMBOL_COUNT.toLocaleString()} available MT5 instruments
              </div>

              <SearchSelect
                options={MT5_SYMBOLS}
                selectedOptions={selectedSymbols}
                onAdd={handleSymbolAdd}
                onRemove={handleSymbolRemove}
                placeholder="Search and select trading symbols..."
              />

              {/* Quick Category Stats */}
              {selectedSymbols.length > 0 && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-4 border-t border-[var(--aws-gray-200)]">
                  {Object.entries(getSymbolCategories()).map(([category, symbols]) => {
                    const selectedInCategory = symbols.filter(s => selectedSymbols.includes(s));
                    if (selectedInCategory.length === 0) return null;
                    return (
                      <div key={category} className="text-center p-3 bg-[var(--aws-gray-50)] rounded-lg border border-[var(--aws-gray-200)]">
                        <div className="text-xs text-[var(--aws-gray-600)] uppercase">{category}</div>
                        <div className="text-sm font-medium text-[var(--aws-gray-900)]">{selectedInCategory.length}</div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Risk Controls */}
          <div className="aws-card p-6 mt-6">
            <div className="flex items-center gap-3 mb-6">
              <Shield className="w-6 h-6 text-[var(--aws-red)]" />
              <h2 className="text-xl font-semibold text-[var(--aws-gray-900)]">Risk Management</h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-2">
                <Label htmlFor="dailyLossLimit" className="text-[var(--aws-gray-700)]">
                  Daily Loss Limit ($)
                </Label>
                <Input
                  id="dailyLossLimit"
                  type="number"
                  value={riskConfig.dailyLossLimit}
                  onChange={(e) => setRiskConfig(prev => ({
                    ...prev,
                    dailyLossLimit: parseFloat(e.target.value) || 0
                  }))}
                  className="bg-white border-[var(--aws-gray-300)] text-[var(--aws-gray-900)]"
                  min="0"
                  step="10"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="lotSize" className="text-[var(--aws-gray-700)]">
                  Lot Size
                </Label>
                <Input
                  id="lotSize"
                  type="number"
                  value={riskConfig.lotSize}
                  onChange={(e) => setRiskConfig(prev => ({
                    ...prev,
                    lotSize: parseFloat(e.target.value) || 0.01
                  }))}
                  className="bg-white border-[var(--aws-gray-300)] text-[var(--aws-gray-900)]"
                  min="0.001"
                  max="10"
                  step="0.01"
                />
              </div>
              <div className="space-y-2">
                <Label className="text-[var(--aws-gray-700)]">Daily Stop Loss</Label>
                <button
                  type="button"
                  onClick={() => setRiskConfig(prev => ({ ...prev, dailySlEnabled: !prev.dailySlEnabled }))}
                  className={`mt-2 relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                    riskConfig.dailySlEnabled ? 'bg-[var(--aws-orange)]' : 'bg-[var(--aws-gray-300)]'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                      riskConfig.dailySlEnabled ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
                <p className="text-xs text-[var(--aws-gray-600)] mt-1">
                  {riskConfig.dailySlEnabled ? 'Enabled' : 'Disabled'}
                </p>
              </div>
            </div>
            <div className="mt-6">
              <Button
                onClick={handleRiskUpdate}
                disabled={updateConfigMutation.isPending}
                variant="aws-danger"
              >
                {updateConfigMutation.isPending ? 'Saving...' : 'Update Risk Settings'}
              </Button>
            </div>
          </div>

          {/* Strategy Parameters */}
          <div className="aws-card p-6 mt-6">
            <h2 className="text-xl font-semibold text-[var(--aws-gray-900)] mb-6">Advanced Strategy Parameters</h2>
            <p className="text-[var(--aws-yellow)] text-sm mb-4">
              ⚠️ Warning: Changes apply immediately while bot is running. Only modify if you understand technical analysis.
            </p>

            <div className="mb-6">
              <Label className="text-[var(--aws-gray-700)]">Edit Parameters For</Label>
              <div className="mt-2 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setParamsScope('global')}
                  className={`px-3 py-2 rounded border text-sm transition-colors ${
                    paramsScope === 'global'
                      ? 'bg-[var(--aws-orange)]/10 border-[var(--aws-orange)]/20 text-[var(--aws-orange)]'
                      : 'bg-white border-[var(--aws-gray-200)] text-[var(--aws-gray-700)] hover:bg-[var(--aws-gray-50)]'
                  }`}
                >
                  Global
                </button>

                {selectedSymbols.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => setParamsScope(s)}
                    className={`px-3 py-2 rounded border text-sm transition-colors ${
                      paramsScope === s
                        ? 'bg-[var(--aws-orange)]/10 border-[var(--aws-orange)]/20 text-[var(--aws-orange)]'
                        : 'bg-white border-[var(--aws-gray-200)] text-[var(--aws-gray-700)] hover:bg-[var(--aws-gray-50)]'
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <p className="mt-2 text-xs text-[var(--aws-gray-600)]">
                Global params apply to all symbols. Symbol-specific params override global values for that symbol.
              </p>
            </div>

            <StrategyParamsEditor
              params={getScopedParams()}
              onChange={setScopedParams}
              onSave={handleStrategyUpdate}
              isLoading={updateConfigMutation.isPending}
            />
          </div>

          {/* System Status and Performance */}
          <div className="aws-card p-6 mt-6">
            <div className="flex items-center gap-3 mb-6">
              <BarChart3 className="w-6 h-6 text-[var(--aws-light-blue)]" />
              <h2 className="text-xl font-semibold text-[var(--aws-gray-900)]">System Status</h2>
            </div>
            <div className="space-y-4">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="p-4 bg-green-50 border border-green-200 rounded-lg"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-[var(--aws-green)] font-medium">System Online</p>
                    <p className="text-[var(--aws-gray-700)] text-sm">All systems operational • {selectedSymbols.length} symbols active</p>
                  </div>
                  <span className="text-xs text-[var(--aws-gray-600)]">
                    <TimeDisplay />
                  </span>
                </div>
              </motion.div>

              {/* Configuration Status */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="p-4 bg-blue-50 border border-blue-200 rounded-lg"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-[var(--aws-light-blue)] font-medium">Configuration Status</p>
                    <p className="text-[var(--aws-gray-700)] text-sm">
                      Trading {selectedSymbols.length} symbols • Risk limit: ${riskConfig.dailyLossLimit}
                    </p>
                  </div>
                  <span className="text-xs text-[var(--aws-gray-600)]">
                    Updated
                  </span>
                </div>
              </motion.div>
            </div>
          </div>
        </div>
      </motion.div>
    </div>
  );
}