'use client';

import { useMemo, useState } from 'react';

import type { BacktestTrade } from '../definitions';
import { BacktestsMonthlyHeatmap } from './BacktestsMonthlyHeatmap';
import { BacktestsMonthDetail } from './BacktestsMonthDetail';
import { BacktestsPeriodCard } from './BacktestsPeriodCard';
import { byMonth, byWeekday, byYear, monthKey } from './analytics';

export function BacktestsBreakdownCards({
  trades,
  onExportMonth,
}: {
  trades: BacktestTrade[];
  onExportMonth: (month: string) => void;
}) {
  const months = useMemo(() => byMonth(trades), [trades]);
  const years = useMemo(() => byYear(trades), [trades]);
  const weekdays = useMemo(() => byWeekday(trades), [trades]);
  const [selectedMonth, setSelectedMonth] = useState<string | null>(null);
  const monthTrades = useMemo(
    () =>
      selectedMonth
        ? trades.filter(trade => monthKey(trade) === selectedMonth)
        : [],
    [selectedMonth, trades],
  );

  return (
    <div className="space-y-6">
      <BacktestsMonthlyHeatmap
        matrix={months}
        selectedMonth={selectedMonth}
        onSelectMonth={setSelectedMonth}
      />
      {selectedMonth && (
        <BacktestsMonthDetail
          month={selectedMonth}
          trades={monthTrades}
          onClose={() => setSelectedMonth(null)}
          onExport={() => onExportMonth(selectedMonth)}
        />
      )}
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
