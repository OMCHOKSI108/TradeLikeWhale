'use client';

import { useMemo } from 'react';

import type { BacktestTrade } from '../definitions';
import { BacktestsMonthlyHeatmap } from './BacktestsMonthlyHeatmap';
import { BacktestsPeriodCard } from './BacktestsPeriodCard';
import { byMonth, byWeekday, byYear } from './analytics';

export function BacktestsBreakdownCards({ trades }: { trades: BacktestTrade[] }) {
  const months = useMemo(() => byMonth(trades), [trades]);
  const years = useMemo(() => byYear(trades), [trades]);
  const weekdays = useMemo(() => byWeekday(trades), [trades]);

  return (
    <div className="space-y-6">
      <BacktestsMonthlyHeatmap matrix={months} />
      <div className="grid gap-6 lg:grid-cols-2">
        <BacktestsPeriodCard
          title="Year-wise performance"
          description="Net P&L and captured points per calendar year."
          firstColumn="Year"
          rows={years}
        />
        <BacktestsPeriodCard
          title="Day-of-week performance"
          description="Closed trades grouped by weekday of exit."
          firstColumn="Day"
          rows={weekdays}
        />
      </div>
    </div>
  );
}
