'use client';

import { useMemo, useState } from 'react';

import type { BacktestTrade, EquityPoint } from '../definitions';
import { byDay, compactValue, type BreakdownMetric, WEEKDAY_LABELS } from './analytics';
import { money, number, percent, tone } from '../format';
import { BacktestsEquityChart } from './BacktestsEquityChart';

function shade(value: number, peak: number): { backgroundColor: string } | undefined {
  if (!value) return undefined;
  const weight = 0.12 + 0.48 * Math.min(1, Math.abs(value) / peak);
  return {
    backgroundColor:
      value > 0 ? `rgba(34, 197, 94, ${weight})` : `rgba(239, 68, 68, ${weight})`,
  };
}

export function BacktestsMonthDetail({
  month,
  trades,
  onClose,
  onExport,
}: {
  month: string;
  trades: BacktestTrade[];
  onClose: () => void;
  onExport: () => void;
}) {
  const [metric, setMetric] = useState<BreakdownMetric>('net');
  const profits = trades.map(trade => Number(trade.net_pnl) || 0);
  const wins = profits.filter(value => value > 0);
  const losses = profits.filter(value => value < 0);
  const grossLoss = Math.abs(losses.reduce((sum, value) => sum + value, 0));
  const profitFactor = grossLoss ? wins.reduce((sum, value) => sum + value, 0) / grossLoss : null;
  const days = useMemo(() => byDay(trades, month), [month, trades]);
  const values = days.map(day => (metric === 'net' ? day.net : day.points));
  const positivePeak = Math.max(1, ...values.filter(value => value > 0));
  const negativePeak = Math.max(
    1,
    ...values.filter(value => value < 0).map(value => Math.abs(value)),
  );
  const [year, monthNumber] = month.split('-').map(Number);
  const leadingEmptyDays =
    year && monthNumber ? (new Date(year, monthNumber - 1, 1).getDay() + 6) % 7 : 0;
  const equity: EquityPoint[] = trades.map(trade => ({
    time: trade.exit_time,
    balance: trade.balance_after,
    equity: trade.balance_after,
    drawdown_pct: 0,
  }));

  return (
    <section className="terminal-card p-5" aria-label={`${month} monthly details`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-medium">Monthly detail: {month}</h2>
          <p className="mt-1 text-xs text-[var(--muted-foreground)]">
            Closed trades, realized P&amp;L and equity progression for this month.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onExport}
            className="rounded border border-[var(--border-subtle)] px-3 py-1.5 text-xs hover:bg-[var(--muted)]"
          >
            Export month CSV
          </button>
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-[var(--border-subtle)] px-3 py-1.5 text-xs hover:bg-[var(--muted)]"
          >
            Back to yearly heatmap
          </button>
        </div>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
        <span>P&amp;L: <strong className={tone(profits.reduce((a, b) => a + b, 0))}>{money(profits.reduce((a, b) => a + b, 0))}</strong></span>
        <span>Trades: <strong>{number(trades.length, 0)}</strong></span>
        <span>Win rate: <strong>{percent(trades.length ? (wins.length / trades.length) * 100 : 0)}</strong></span>
        <span>Wins / losses: <strong>{wins.length} / {losses.length}</strong></span>
        <span>Profit factor: <strong>{number(profitFactor, 3)}</strong></span>
      </div>
      <section className="mt-5 rounded border border-[var(--border-subtle)] p-4" aria-label={`${month} day-wise heatmap`}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h3 className="font-medium">Day-wise performance</h3>
            <p className="mt-1 text-xs text-[var(--muted-foreground)]">
              Closed-trade P&amp;L grouped by exit day for {month}.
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
        <div className="mt-4 grid grid-cols-7 gap-1 text-center text-[11px]">
          {WEEKDAY_LABELS.map(label => (
            <div key={label} className="px-1 py-1 font-medium text-[var(--text-secondary)]">
              {label}
            </div>
          ))}
          {Array.from({ length: leadingEmptyDays }, (_, index) => (
            <div key={`empty-${index}`} aria-hidden="true" />
          ))}
          {days.map(day => {
            const value = metric === 'net' ? day.net : day.points;
            return (
              <div
                key={day.key}
                title={`${day.key}: ${day.trades} trades, ${compactValue(day.net, 'net')}, ${compactValue(day.points, 'points')}`}
                aria-label={`${day.key}, ${day.trades} trades, ${compactValue(value, metric)}`}
                style={shade(value, value < 0 ? negativePeak : positivePeak)}
                className={`min-h-14 rounded border border-[var(--border-subtle)] px-1 py-2 ${
                  day.trades ? '' : 'text-[var(--text-muted)]'
                }`}
              >
                <div className="font-medium">{day.day}</div>
                <div className="mt-1 numeric">{day.trades ? compactValue(value, metric) : '·'}</div>
                <div className="mt-1 text-[10px] text-[var(--muted-foreground)]">
                  {day.trades ? `${day.trades} trade${day.trades === 1 ? '' : 's'}` : 'No trades'}
                </div>
              </div>
            );
          })}
        </div>
      </section>
      <div className="mt-4">
        <BacktestsEquityChart points={equity} />
      </div>
    </section>
  );
}
