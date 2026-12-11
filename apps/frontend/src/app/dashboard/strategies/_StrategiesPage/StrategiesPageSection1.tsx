'use client';
import type { StrategySummary } from '@/lib/domain';


import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import { Square, Activity } from 'lucide-react';

import { StrategyDeployControls } from './StrategyDeployControls';
import type { useStrategiesPageState } from "./useStrategiesPageState";

type Context = ReturnType<typeof useStrategiesPageState>;
export function StrategiesPageSection1({context, onOpen}: {context: Context; onOpen: (name: string) => void}) {
const { selectedStrategy, activateStrategyMutation, strategies, handleActivateStrategy, deployment, deployMutation, stopMutation, flattenMutation, symbolsFor, toggleSymbol, handleDeploy } = context;
return (<div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {strategies.map((strategy: StrategySummary) => {
            const isActive = strategy.is_active;
            const isRealData = strategy.real_performance && strategy.real_performance.total_trades > 0;
            const isDeployed = deployment?.strategy === strategy.name && deployment?.trading_enabled === true;
            const isRunning = isDeployed && deployment?.is_running === true;
            const isAnotherRunning = Boolean(deployment?.is_running && deployment?.strategy !== strategy.name);
            const busy = (deployMutation.isPending || stopMutation.isPending) && selectedStrategy === strategy.name;
            const selectedSymbols = symbolsFor(strategy);

            return (
              <motion.div key={strategy.name} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
                <Card className={`terminal-card h-full flex flex-col transition-all duration-200 ${isActive ? 'ring-2 ring-[var(--terminal-green)] shadow-md bg-[var(--terminal-gray-50)]/50' : 'hover:shadow-md'}`}>
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start gap-4">
                      <div>
                        <CardTitle className="text-[var(--terminal-gray-900)] text-xl mb-1 flex items-center gap-2">
                          {strategy.name}
                          {isActive && (
                            <span className="px-2 py-0.5 rounded-full bg-[var(--terminal-green)]/10 text-[var(--terminal-green)] text-xs font-bold uppercase tracking-wide border border-[var(--terminal-green)]/20">
                              Active
                            </span>
                          )}
                          {isDeployed && (
                            <span className={`px-2 py-0.5 rounded-full text-xs font-bold uppercase tracking-wide border ${isRunning ? 'bg-[var(--terminal-red)]/10 text-[var(--terminal-red)] border-[var(--terminal-red)]/20' : 'bg-[var(--terminal-light-blue)]/10 text-[var(--terminal-light-blue)] border-[var(--terminal-light-blue)]/20'}`}>
                              {isRunning ? 'Live' : 'Arming'}
                            </span>
                          )}
                        </CardTitle>
                        <div className="text-sm text-[var(--terminal-gray-500)] line-clamp-2 h-10">
                          {strategy.description}
                        </div>
                        <button type="button" className="mt-2 text-xs font-semibold text-[var(--terminal-light-blue)] hover:underline" onClick={() => onOpen(strategy.name)}>
                          View full strategy, code & backtests →
                        </button>
                      </div>
                      <div className="text-xs font-medium px-2 py-1 rounded bg-[var(--terminal-gray-100)] text-[var(--terminal-gray-600)] whitespace-nowrap">
                        {strategy.enabled_symbols}/{strategy.symbols_count} symbols
                      </div>
                    </div>
                  </CardHeader>

                  <CardContent className="flex-1 flex flex-col gap-4">
                    {/* Real Performance Data (Priority) */}
                    {isRealData && (
                      <div className="bg-[var(--terminal-light-blue)]/5 border border-[var(--terminal-light-blue)]/20 rounded-lg p-3 space-y-2">
                        <div className="flex items-center gap-2 text-xs font-bold text-[var(--terminal-light-blue)] uppercase tracking-wide">
                          <Activity className="w-3 h-3" />
                          Live Performance
                        </div>
                        <div className="grid grid-cols-3 gap-2">
                          <div>
                            <div className="text-[10px] text-[var(--terminal-gray-500)]">Win Rate</div>
                            <div className={`text-sm font-bold ${strategy.real_performance.win_rate >= 50 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
                              {strategy.real_performance.win_rate.toFixed(1)}%
                            </div>
                          </div>
                          <div>
                            <div className="text-[10px] text-[var(--terminal-gray-500)]">Profit</div>
                            <div className={`text-sm font-bold ${strategy.real_performance.total_profit >= 0 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
                              ${strategy.real_performance.total_profit.toFixed(2)}
                            </div>
                          </div>
                          <div>
                            <div className="text-[10px] text-[var(--terminal-gray-500)]">Trades</div>
                            <div className="text-sm font-bold text-[var(--terminal-gray-900)]">
                              {strategy.real_performance.total_trades}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Backtest Data (Reference) */}
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-xs font-bold text-[var(--terminal-gray-500)] uppercase tracking-wide">
                        <Square className="w-3 h-3" />
                        Backtest Expectations
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-2 bg-[var(--terminal-gray-50)] rounded border border-[var(--terminal-gray-200)]">
                          <div className="text-[10px] text-[var(--terminal-gray-500)]">Exp. Win Rate</div>
                          <div className="text-sm font-medium text-[var(--terminal-gray-900)]">
                            {strategy.performance?.expected_win_rate?.toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--terminal-gray-50)] rounded border border-[var(--terminal-gray-200)]">
                          <div className="text-[10px] text-[var(--terminal-gray-500)]">Exp. Profit</div>
                          <div className="text-sm font-medium text-[var(--terminal-light-blue)]">
                            ${strategy.performance?.expected_profit?.toFixed(0)}
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--terminal-gray-50)] rounded border border-[var(--terminal-gray-200)]">
                          <div className="text-[10px] text-[var(--terminal-gray-500)]">Max DD</div>
                          <div className="text-sm font-medium text-[var(--terminal-red)]">
                            {strategy.performance?.max_drawdown?.toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--terminal-gray-50)] rounded border border-[var(--terminal-gray-200)]">
                          <div className="text-[10px] text-[var(--terminal-gray-500)]">Total Trades</div>
                          <div className="text-sm font-medium text-[var(--terminal-gray-900)]">
                            {strategy.performance?.total_trades}
                          </div>
                        </div>
                      </div>
                    </div>

                    <StrategyDeployControls
                      strategy={strategy}
                      symbols={selectedSymbols}
                      isActive={isActive}
                      isDeployed={isDeployed}
                      isRunning={isRunning}
                      isAnotherRunning={isAnotherRunning}
                      busy={busy}
                      selected={selectedStrategy === strategy.name}
                      showFlatten={isDeployed || deployment?.strategy === strategy.name}
                      flattenPending={flattenMutation.isPending}
                      activatePending={activateStrategyMutation.isPending}
                      onToggleSymbol={(symbol) => toggleSymbol(strategy, symbol)}
                      onDeploy={(enabled) => handleDeploy(strategy, enabled)}
                      onFlatten={() => {
                        if (confirm('Close every open position and stop trading?')) {
                          flattenMutation.mutate();
                        }
                      }}
                      onSelect={() => handleActivateStrategy(strategy.name)}
                    />
                  </CardContent>
                </Card>
              </motion.div>
            )
          })}
        </div>);
}
