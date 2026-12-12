'use client';


import { Card, CardContent } from '@/components/ui/card';

import { DollarSign, Target, Calculator, AlertTriangle } from 'lucide-react';

import type { usePerformanceAnalyticsPageState } from "./usePerformanceAnalyticsPageState";

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;
export function PerformanceAnalyticsPageSection1({context}: {context: Context}) {
const { formatCurrency, formatPercentage, getPerformanceColor, metrics, drawdownRisk } = context;
return (<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card className="glass-card border-0">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--muted-foreground)]">Net Profit</p>
                    <p className={`text-2xl font-bold ${getPerformanceColor(metrics.net_profit)}`}>
                      {formatCurrency(metrics.net_profit)}
                    </p>
                    <p className="text-xs text-[var(--muted-foreground)]">
                      Avg: {formatCurrency(metrics.total_trades ? metrics.net_profit / metrics.total_trades : 0)}
                    </p>
                  </div>
                  <DollarSign className={`w-8 h-8 ${getPerformanceColor(metrics.net_profit)}`} />
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--muted-foreground)]">Win Rate</p>
                    <p className={`text-2xl font-bold ${getPerformanceColor(metrics.win_rate - 50, true)}`}>
                      {formatPercentage(metrics.win_rate)}
                    </p>
                    <p className="text-xs text-[var(--muted-foreground)]">
                      {metrics.winning_trades}W / {metrics.losing_trades}L
                    </p>
                  </div>
                  <Target className={`w-8 h-8 ${getPerformanceColor(metrics.win_rate - 50, true)}`} />
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--muted-foreground)]">Profit Factor</p>
                    <p className={`text-2xl font-bold ${getPerformanceColor((metrics.profit_factor ?? 0) - 1)}`}>
                      {metrics.profit_factor === null ? 'N/A' : metrics.profit_factor.toFixed(2)}
                    </p>
                    <p className="text-xs text-[var(--muted-foreground)]">
                      {metrics.profit_factor === null ? 'N/A' : metrics.profit_factor >= 1.2 ? 'Excellent' : metrics.profit_factor >= 1 ? 'Good' : 'Poor'}
                    </p>
                  </div>
                  <Calculator className={`w-8 h-8 ${getPerformanceColor((metrics.profit_factor ?? 0) - 1)}`} />
                </div>
              </CardContent>
            </Card>

            <Card className={`glass-card border-0 ${drawdownRisk.bg}`}>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--muted-foreground)]">Max Drawdown</p>
                    <p className={`text-2xl font-bold ${drawdownRisk.color}`}>
                      {metrics.max_drawdown.toFixed(2)}%
                    </p>
                    <p className="text-xs text-[var(--muted-foreground)]">
                      Risk: {drawdownRisk.level}
                    </p>
                  </div>
                  <AlertTriangle className={`w-8 h-8 ${drawdownRisk.color}`} />
                </div>
              </CardContent>
            </Card>
          </div>);
}
