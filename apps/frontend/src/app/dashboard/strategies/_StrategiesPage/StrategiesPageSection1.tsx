'use client';
import type { StrategySummary } from '@/lib/domain';


import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import { Button } from '@/components/ui/button';
import { Play, Square, CheckCircle, Activity } from 'lucide-react';

import type { useStrategiesPageState } from "./useStrategiesPageState";

type Context = ReturnType<typeof useStrategiesPageState>;
export function StrategiesPageSection1({context}: {context: Context}) {
const { selectedStrategy, activateStrategyMutation, strategies, handleActivateStrategy } = context;
return (<div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {strategies.map((strategy: StrategySummary) => {
            const isActive = strategy.is_active;
            const isRealData = strategy.real_performance && strategy.real_performance.total_trades > 0;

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
                        </CardTitle>
                        <div className="text-sm text-[var(--terminal-gray-500)] line-clamp-2 h-10">
                          {strategy.description}
                        </div>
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

                    <div className="mt-auto pt-2">
                      <Button
                        variant={isActive ? "outline" : "terminal-primary"}
                        onClick={() => handleActivateStrategy(strategy.name)}
                        disabled={isActive || activateStrategyMutation.isPending}
                        className={`w-full ${isActive ? 'border-[var(--terminal-green)] text-[var(--terminal-green)] hover:bg-[var(--terminal-green)]/5 hover:text-[var(--terminal-green)]' : ''}`}
                      >
                        {activateStrategyMutation.isPending && selectedStrategy === strategy.name ? (
                          <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                        ) : isActive ? (
                          <>
                            <CheckCircle className="w-4 h-4 mr-2" />
                            Active Strategy
                          </>
                        ) : (
                          <>
                            <Play className="w-4 h-4 mr-2" />
                            Activate Strategy
                          </>
                        )}
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )
          })}
        </div>);
}
