'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Flame } from 'lucide-react';

import type { usePerformanceAnalyticsPageState } from './usePerformanceAnalyticsPageState';

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;

export function PerformanceAnalyticsPageSection9({ context }: { context: Context }) {
  const { metrics } = context;
  const values = [
    ['Max winning trades', metrics.max_consecutive_winning_trades],
    ['Max losing trades', metrics.max_consecutive_losing_trades],
    ['Current winning trades', metrics.current_winning_trade_streak],
    ['Current losing trades', metrics.current_losing_trade_streak],
    ['Max winning months', metrics.max_consecutive_winning_months],
    ['Max losing months', metrics.max_consecutive_losing_months],
    ['Current winning months', metrics.current_winning_month_streak],
    ['Current losing months', metrics.current_losing_month_streak],
  ];

  return (
    <Card className="glass-card border-0">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-[var(--terminal-gray-900)]">
          <Flame className="h-5 w-5" />
          Streak statistics
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {values.map(([label, value]) => (
            <div key={label} className="rounded border border-[var(--terminal-gray-200)] p-3">
              <p className="text-xs text-[var(--terminal-gray-600)]">{label}</p>
              <p className="mt-1 text-lg font-semibold text-[var(--terminal-gray-900)]">{value}</p>
            </div>
          ))}
        </div>
        <p className="mt-3 text-xs text-[var(--terminal-gray-600)]">
          Zero-P&amp;L calendar months break monthly streaks.
        </p>
      </CardContent>
    </Card>
  );
}
