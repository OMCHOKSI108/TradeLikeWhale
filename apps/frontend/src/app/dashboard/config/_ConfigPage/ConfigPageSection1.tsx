'use client';


import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

import type { useConfigPageState } from "./useConfigPageState";

type Context = ReturnType<typeof useConfigPageState>;
export function ConfigPageSection1({context}: {context: Context}) {
const { riskConfig, setRiskConfig } = context;
return (<div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-2">
                <Label>Account Mode</Label>
                <select
                  aria-label="Execution provider"
                  value={riskConfig.tradingProvider}
                  onChange={(event) => setRiskConfig(prev => ({ ...prev, tradingProvider: event.target.value as 'mt5' | 'delta' }))}
                  className="h-10 w-full border border-[var(--border-strong)] bg-[var(--bg-canvas)] px-3 text-sm font-semibold uppercase tracking-wide"
                >
                  <option value="mt5">MT5 account</option>
                  <option value="delta">Delta account</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label>Execution mode</Label>
                <select
                  aria-label="Execution mode"
                  value={riskConfig.tradingMode}
                  onChange={(event) => setRiskConfig(prev => ({ ...prev, tradingMode: event.target.value as 'paper' | 'live' }))}
                  className="h-10 w-full border border-[var(--border-strong)] bg-[var(--bg-canvas)] px-3 text-sm font-semibold uppercase tracking-wide"
                >
                  <option value="paper">Paper / simulated</option>
                  <option value="live">Live / real broker</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="riskPerTrade">Risk Per Trade</Label>
                <Input id="riskPerTrade" type="number" value={riskConfig.riskPerTrade} onChange={(e) => setRiskConfig(prev => ({ ...prev, riskPerTrade: parseFloat(e.target.value) || 0.01 }))} min="0.001" max="1" step="0.001" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="maxPositions">Maximum Positions</Label>
                <Input id="maxPositions" type="number" value={riskConfig.maxPositions} onChange={(e) => setRiskConfig(prev => ({ ...prev, maxPositions: parseInt(e.target.value, 10) || 1 }))} min="1" max="100" step="1" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="dailyLossLimit" className="text-[var(--terminal-gray-700)]">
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
                  className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  min="0"
                  step="10"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="maxDrawdownPercent">Maximum Drawdown (%)</Label>
                <Input id="maxDrawdownPercent" type="number" value={riskConfig.maxDrawdownPercent} onChange={(e) => setRiskConfig(prev => ({ ...prev, maxDrawdownPercent: parseFloat(e.target.value) || 1 }))} min="0.1" max="100" step="0.1" />
              </div>
              <div className="space-y-2">
                <Label>Trade</Label>
                <button type="button" aria-pressed={riskConfig.tradingEnabled} onClick={() => setRiskConfig(prev => ({ ...prev, tradingEnabled: !prev.tradingEnabled }))} className="block border border-[var(--border-strong)] px-3 py-2 text-xs font-semibold uppercase tracking-wide">{riskConfig.tradingEnabled ? '▪ ENABLED' : '▫ DISABLED'}</button>
              </div>
              <div className="space-y-2">
                <Label>MT5 Trading</Label>
                <button
                  type="button"
                  aria-pressed={riskConfig.mt5TradingEnabled}
                  onClick={() => setRiskConfig(prev => ({ ...prev, mt5TradingEnabled: !prev.mt5TradingEnabled }))}
                  className="block border border-[var(--border-strong)] px-3 py-2 text-xs font-semibold uppercase tracking-wide"
                >
                  {riskConfig.mt5TradingEnabled ? '▪ ENABLED' : '▫ DISABLED'}
                </button>
              </div>
              <div className="space-y-2">
                <Label>Delta Trading</Label>
                <button
                  type="button"
                  aria-pressed={riskConfig.deltaTradingEnabled}
                  onClick={() => setRiskConfig(prev => ({ ...prev, deltaTradingEnabled: !prev.deltaTradingEnabled }))}
                  className="block border border-[var(--border-strong)] px-3 py-2 text-xs font-semibold uppercase tracking-wide"
                >
                  {riskConfig.deltaTradingEnabled ? '▪ ENABLED' : '▫ DISABLED'}
                </button>
              </div>
              <div className="space-y-2">
                <Label>Live Trading Authorization</Label>
                <button type="button" aria-pressed={riskConfig.allowLiveTrading} onClick={() => setRiskConfig(prev => ({ ...prev, allowLiveTrading: !prev.allowLiveTrading }))} className="block border border-[var(--trade-short)] px-3 py-2 text-xs font-semibold uppercase tracking-wide text-[var(--trade-short)]">{riskConfig.allowLiveTrading ? '▪ AUTHORIZED' : '▫ BLOCKED'}</button>
              </div>
              <div className="space-y-2">
                <Label htmlFor="lotSize" className="text-[var(--terminal-gray-700)]">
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
                  className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  min="0.001"
                  max="10"
                  step="0.01"
                />
              </div>
              <div className="space-y-2">
                <Label className="text-[var(--terminal-gray-700)]">Daily Stop Loss</Label>
                <button
                  type="button"
                  onClick={() => setRiskConfig(prev => ({ ...prev, dailySlEnabled: !prev.dailySlEnabled }))}
                  className={`mt-2 relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                    riskConfig.dailySlEnabled ? 'bg-[var(--terminal-orange)]' : 'bg-[var(--terminal-gray-300)]'
                  }`}
                >
                  <span
                    className={`inline-block h-4 w-4 transform rounded-full bg-[var(--card)] transition-transform ${
                      riskConfig.dailySlEnabled ? 'translate-x-6' : 'translate-x-1'
                    }`}
                  />
                </button>
                <p className="text-xs text-[var(--terminal-gray-600)] mt-1">
                  {riskConfig.dailySlEnabled ? 'Enabled' : 'Disabled'}
                </p>
              </div>
            </div>);
}
