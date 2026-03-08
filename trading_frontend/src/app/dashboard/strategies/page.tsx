'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Play, Square, Target, TrendingUp, AlertTriangle, CheckCircle, Settings, Activity, BarChart3, Zap, TrendingDown, Info } from 'lucide-react';

export default function StrategiesPage() {
  const queryClient = useQueryClient();
  const [selectedStrategy, setSelectedStrategy] = useState<string | null>(null);

  const { data: strategiesData, isLoading } = useQuery({
    queryKey: ['strategies'],
    queryFn: () => api.get('/api/strategies').then(res => res.data),
  });

  const { data: bestStrategyData } = useQuery({
    queryKey: ['best-strategy'],
    queryFn: () => api.get('/api/strategies/best').then(res => res.data),
  });

  const activateStrategyMutation = useMutation({
    mutationFn: (strategyName: string) =>
      api.post(`/api/strategies/${strategyName}/activate`).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['config'] });
      alert('Strategy activated successfully!');
    },
  });

  const strategies = strategiesData?.strategies || [];

  const handleActivateStrategy = (strategyName: string) => {
    if (confirm(`Activate strategy "${strategyName}"? This will apply its configuration.`)) {
      activateStrategyMutation.mutate(strategyName);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent"></div>
      </div>
    );
  }

  return (
    <div className="w-full h-full overflow-x-hidden p-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full space-y-6">

        <div className="flex flex-col md:flex-row items-start justify-between gap-6 bg-white p-6 rounded-lg shadow-sm border border-[var(--aws-gray-200)]">
          <div>
            <h1 className="text-3xl font-bold text-[var(--aws-gray-900)] flex items-center gap-3">
              <Settings className="w-8 h-8 text-[var(--aws-orange)]" />
              Strategy Management
            </h1>
            <p className="text-[var(--aws-gray-600)] mt-2 max-w-2xl">
              Select and activate trading strategies. Real-time performance metrics are tracked automatically for active strategies.
            </p>
          </div>

          {bestStrategyData && (
            <Card className="aws-card w-full md:w-auto md:min-w-[300px] bg-gradient-to-br from-[var(--aws-gray-50)] to-white">
              <CardContent className="pt-6">
                <div className="flex items-center gap-2 text-[var(--aws-light-blue)] mb-2">
                  <Target className="w-4 h-4" />
                  <span className="text-sm font-bold uppercase tracking-wider">AI Recommendation</span>
                </div>
                <div className="text-[var(--aws-gray-900)] font-semibold text-lg">{bestStrategyData.best_strategy}</div>
                <div className="text-[var(--aws-green)] font-medium mt-1 flex items-center gap-1">
                  <TrendingUp className="w-4 h-4" />
                  Expected Profit: ${bestStrategyData.best_profit?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {strategies.map((strategy: any) => {
            const isActive = strategy.is_active;
            const isRealData = strategy.real_performance && strategy.real_performance.total_trades > 0;
            const performance = isRealData ? strategy.real_performance : strategy.performance;

            return (
              <motion.div key={strategy.name} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
                <Card className={`aws-card h-full flex flex-col transition-all duration-200 ${isActive ? 'ring-2 ring-[var(--aws-green)] shadow-md bg-[var(--aws-gray-50)]/50' : 'hover:shadow-md'}`}>
                  <CardHeader className="pb-3">
                    <div className="flex justify-between items-start gap-4">
                      <div>
                        <CardTitle className="text-[var(--aws-gray-900)] text-xl mb-1 flex items-center gap-2">
                          {strategy.name}
                          {isActive && (
                            <span className="px-2 py-0.5 rounded-full bg-[var(--aws-green)]/10 text-[var(--aws-green)] text-xs font-bold uppercase tracking-wide border border-[var(--aws-green)]/20">
                              Active
                            </span>
                          )}
                        </CardTitle>
                        <div className="text-sm text-[var(--aws-gray-500)] line-clamp-2 h-10">
                          {strategy.description}
                        </div>
                      </div>
                      <div className="text-xs font-medium px-2 py-1 rounded bg-[var(--aws-gray-100)] text-[var(--aws-gray-600)] whitespace-nowrap">
                        {strategy.enabled_symbols}/{strategy.symbols_count} symbols
                      </div>
                    </div>
                  </CardHeader>

                  <CardContent className="flex-1 flex flex-col gap-4">
                    {/* Real Performance Data (Priority) */}
                    {isRealData && (
                      <div className="bg-[var(--aws-light-blue)]/5 border border-[var(--aws-light-blue)]/20 rounded-lg p-3 space-y-2">
                        <div className="flex items-center gap-2 text-xs font-bold text-[var(--aws-light-blue)] uppercase tracking-wide">
                          <Activity className="w-3 h-3" />
                          Live Performance
                        </div>
                        <div className="grid grid-cols-3 gap-2">
                          <div>
                            <div className="text-[10px] text-[var(--aws-gray-500)]">Win Rate</div>
                            <div className={`text-sm font-bold ${strategy.real_performance.win_rate >= 50 ? 'text-[var(--aws-green)]' : 'text-[var(--aws-red)]'}`}>
                              {strategy.real_performance.win_rate.toFixed(1)}%
                            </div>
                          </div>
                          <div>
                            <div className="text-[10px] text-[var(--aws-gray-500)]">Profit</div>
                            <div className={`text-sm font-bold ${strategy.real_performance.total_profit >= 0 ? 'text-[var(--aws-green)]' : 'text-[var(--aws-red)]'}`}>
                              ${strategy.real_performance.total_profit.toFixed(2)}
                            </div>
                          </div>
                          <div>
                            <div className="text-[10px] text-[var(--aws-gray-500)]">Trades</div>
                            <div className="text-sm font-bold text-[var(--aws-gray-900)]">
                              {strategy.real_performance.total_trades}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Backtest Data (Reference) */}
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-xs font-bold text-[var(--aws-gray-500)] uppercase tracking-wide">
                        <Square className="w-3 h-3" />
                        Backtest Expectations
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-2 bg-[var(--aws-gray-50)] rounded border border-[var(--aws-gray-200)]">
                          <div className="text-[10px] text-[var(--aws-gray-500)]">Exp. Win Rate</div>
                          <div className="text-sm font-medium text-[var(--aws-gray-900)]">
                            {strategy.performance?.expected_win_rate?.toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--aws-gray-50)] rounded border border-[var(--aws-gray-200)]">
                          <div className="text-[10px] text-[var(--aws-gray-500)]">Exp. Profit</div>
                          <div className="text-sm font-medium text-[var(--aws-light-blue)]">
                            ${strategy.performance?.expected_profit?.toFixed(0)}
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--aws-gray-50)] rounded border border-[var(--aws-gray-200)]">
                          <div className="text-[10px] text-[var(--aws-gray-500)]">Max DD</div>
                          <div className="text-sm font-medium text-[var(--aws-red)]">
                            {strategy.performance?.max_drawdown?.toFixed(1)}%
                          </div>
                        </div>
                        <div className="p-2 bg-[var(--aws-gray-50)] rounded border border-[var(--aws-gray-200)]">
                          <div className="text-[10px] text-[var(--aws-gray-500)]">Total Trades</div>
                          <div className="text-sm font-medium text-[var(--aws-gray-900)]">
                            {strategy.performance?.total_trades}
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="mt-auto pt-2">
                      <Button
                        variant={isActive ? "outline" : "aws-primary"}
                        onClick={() => handleActivateStrategy(strategy.name)}
                        disabled={isActive || activateStrategyMutation.isPending}
                        className={`w-full ${isActive ? 'border-[var(--aws-green)] text-[var(--aws-green)] hover:bg-[var(--aws-green)]/5 hover:text-[var(--aws-green)]' : ''}`}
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
        </div>
      </motion.div>
    </div>
  );
}
