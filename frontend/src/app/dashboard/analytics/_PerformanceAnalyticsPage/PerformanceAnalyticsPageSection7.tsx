'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { usePerformanceAnalyticsPageState } from './usePerformanceAnalyticsPageState';

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;

export function PerformanceAnalyticsPageSection7({ context }: { context: Context }) {
  const { formatCurrency, formatPercentage, strategy_breakdown } = context;
  return (
    <Card className="glass-card border-0">
      <CardHeader><CardTitle className="text-[var(--terminal-gray-900)]">Performance by Strategy</CardTitle></CardHeader>
      <CardContent>
        {strategy_breakdown.length === 0 ? <p className="text-sm text-[var(--terminal-gray-600)]">No strategy-attributed trades in this period.</p> : (
          <div className="overflow-x-auto"><table className="w-full text-sm">
            <thead><tr className="border-b border-[var(--terminal-gray-200)] text-left text-[var(--terminal-gray-600)]"><th className="py-2">Strategy</th><th>Trades</th><th>Net P&amp;L</th><th>Win Rate</th><th>PF</th></tr></thead>
            <tbody>{strategy_breakdown.map((item) => <tr key={item.strategy} className="border-b border-[var(--terminal-gray-200)] text-[var(--terminal-gray-900)]"><td className="py-2 font-medium">{item.strategy}</td><td>{item.trades}</td><td>{formatCurrency(item.profit)}</td><td>{formatPercentage(item.win_rate)}</td><td>{item.profit_factor === null ? 'N/A' : item.profit_factor.toFixed(2)}</td></tr>)}</tbody>
          </table></div>
        )}
      </CardContent>
    </Card>
  );
}
