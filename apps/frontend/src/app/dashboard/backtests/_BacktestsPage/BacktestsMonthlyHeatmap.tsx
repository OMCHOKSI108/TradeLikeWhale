'use client';

import { useState } from 'react';

import { type BreakdownMetric, type MonthMatrix, MONTH_LABELS, compactValue } from './analytics';

function shade(value: number, peak: number): { backgroundColor: string } | undefined {
  if (!value) return undefined;
  const weight = 0.12 + 0.48 * Math.min(1, Math.abs(value) / peak);
  return {
    backgroundColor:
      value > 0 ? `rgba(34, 197, 94, ${weight})` : `rgba(239, 68, 68, ${weight})`,
  };
}

export function BacktestsMonthlyHeatmap({
  matrix,
  selectedMonth,
  onSelectMonth,
}: {
  matrix: MonthMatrix;
  selectedMonth: string | null;
  onSelectMonth: (month: string) => void;
}) {
  const [metric, setMetric] = useState<BreakdownMetric>('net');
  const values = matrix.years.flatMap(year => matrix.cells[year].map(cell => cell[metric]));
  // Scale the two sides independently so a strong positive year cannot wash
  // out negative months (and vice versa).  Negative values are never clamped.
  const positivePeak = Math.max(1, ...values.filter(value => value > 0));
  const negativePeak = Math.max(
    1,
    ...values.filter(value => value < 0).map(value => Math.abs(value)),
  );

  return (
    <section className="terminal-card min-w-0 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-medium">Month-wise performance</h2>
          <p className="mt-1 text-xs text-[var(--muted-foreground)]">
            Closed trades grouped by exit month. Colour scales with the selected metric.
          </p>
        </div>
        <div className="flex overflow-hidden rounded border border-[var(--border-subtle)] text-xs">
          {(['net', 'points'] as const).map(option => (
            <button
              key={option}
              type="button"
              onClick={() => setMetric(option)}
              className={`px-2 py-1 ${
                metric === option ? 'bg-[var(--muted)] font-semibold' : ''
              } ${option === 'points' ? 'border-l border-[var(--border-subtle)]' : ''}`}
            >
              {option === 'net' ? 'P&L' : 'Points'}
            </button>
          ))}
        </div>
      </div>

      {matrix.years.length === 0 ? (
        <p className="mt-4 text-xs text-[var(--muted-foreground)]">No closed trades yet.</p>
      ) : (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full border-separate border-spacing-1 text-xs">
            <caption className="sr-only">Monthly net P&L or captured points by year</caption>
            <thead>
              <tr className="text-[var(--text-secondary)]">
                <th scope="col" className="px-1 text-left font-medium">
                  Year
                </th>
                {MONTH_LABELS.map(month => (
                  <th key={month} scope="col" className="px-1 text-center font-medium">
                    {month}
                  </th>
                ))}
                <th scope="col" className="px-1 text-center font-medium">
                  Total
                </th>
              </tr>
            </thead>
            <tbody>
              {matrix.years.map(year => {
                const cells = matrix.cells[year];
                const total = cells.reduce(
                  (sum, cell) =>
                    sum +
                    (metric === 'net' ? Number(cell.net) : Number(cell.points)),
                  0,
                );
                return (
                  <tr key={year}>
                    <th scope="row" className="whitespace-nowrap px-1 text-left font-medium">
                      {year}
                    </th>
                    {cells.map((cell, index) => {
                      const value = metric === 'net' ? cell.net : cell.points;
                      const month = `${year}-${String(index + 1).padStart(2, '0')}`;
                      return (
                        <td
                          key={MONTH_LABELS[index]}
                          title={`${MONTH_LABELS[index]} ${year}: ${cell.trades} trades, ${compactValue(
                            cell.net,
                            'net',
                          )}, ${compactValue(cell.points, 'points')}`}
                          style={shade(value, value < 0 ? negativePeak : positivePeak)}
                          className={`numeric min-w-[48px] rounded px-1 py-0 text-center ${
                            cell.trades ? '' : 'text-[var(--text-muted)]'
                          }`}
                        >
                          {cell.trades ? (
                            <button
                              type="button"
                              onClick={() => onSelectMonth(month)}
                              className={`w-full rounded px-1 py-2 ${
                                selectedMonth === month ? 'ring-2 ring-[var(--terminal-orange)]' : ''
                              }`}
                              aria-label={`Open ${month} details`}
                            >
                              {compactValue(value, metric)}
                            </button>
                          ) : (
                            '·'
                          )}
                        </td>
                      );
                    })}
                    <td className="numeric px-1 py-2 text-center font-semibold">
                      {compactValue(total, metric)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
