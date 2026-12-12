'use client';


import { Card, CardContent } from '@/components/ui/card';

import type { usePerformanceAnalyticsPageState } from "./usePerformanceAnalyticsPageState";

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;
export function PerformanceAnalyticsPageSection2({context}: {context: Context}) {
const { formatCurrency, metrics } = context;
return (<div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-[var(--muted-foreground)]">Total Trades</div>
                  <div className="text-lg font-bold text-[var(--terminal-gray-900)]">{metrics.total_trades}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-[var(--muted-foreground)]">Largest Win</div>
                  <div className="text-lg font-bold text-green-400">{formatCurrency(metrics.largest_win)}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-[var(--muted-foreground)]">Largest Loss</div>
                  <div className="text-lg font-bold text-red-400">{formatCurrency(metrics.largest_loss)}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-[var(--muted-foreground)]">Consecutive Wins</div>
                  <div className="text-lg font-bold text-blue-400">{metrics.consecutive_wins}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-[var(--muted-foreground)]">Consecutive Losses</div>
                  <div className="text-lg font-bold text-orange-400">{metrics.consecutive_losses}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-[var(--muted-foreground)]">Sharpe Ratio</div>
                  <div className="text-lg font-bold text-purple-400">
                    {metrics.sharpe_ratio === null || metrics.sharpe_ratio === undefined ? 'N/A' : metrics.sharpe_ratio.toFixed(2)}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>);
}
