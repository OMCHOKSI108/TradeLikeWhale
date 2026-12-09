'use client';

import { useMemo, useState } from 'react';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import type { useBacktests } from '../useBacktests';
import { money, pct, tone } from '../format';

type Context = ReturnType<typeof useBacktests>;
type Row = { key: string; net_pnl: number; trades: number; wins: number; losses: number; win_rate: number };

const TABS = ['Year', 'Month', 'Day'] as const;
type Tab = (typeof TABS)[number];

function Table({ rows, empty }: { rows: Row[]; empty: string }) {
  const peak = useMemo(
    () => Math.max(1, ...rows.map(row => Math.abs(row.net_pnl))),
    [rows],
  );
  if (rows.length === 0) {
    return (
      <p className="py-8 text-center text-xs text-[var(--text-muted)]">{empty}</p>
    );
  }
  return (
    <div className="max-h-[440px] overflow-auto">
      <table className="w-full border-collapse text-xs">
        <thead className="sticky top-0 bg-[var(--card)]">
          <tr className="border-b border-[var(--border-subtle)]">
            <th className="px-2 py-2 text-left">Period</th>
            <th className="px-2 py-2 text-right">Trades</th>
            <th className="px-2 py-2 text-right">Win %</th>
            <th className="px-2 py-2 text-right">Net</th>
            <th className="px-2 py-2 text-right">Avg / trade</th>
            <th className="w-40 px-2 py-2 text-left">Distribution</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => {
            const width = (Math.abs(row.net_pnl) / peak) * 100;
            return (
              <tr
                key={row.key}
                className="border-b border-[var(--border-subtle)] hover:bg-[var(--bg-hover)]"
              >
                <td className="px-2 py-1.5 whitespace-nowrap">{row.key}</td>
                <td className="numeric px-2 py-1.5 text-right">{row.trades}</td>
                <td className="numeric px-2 py-1.5 text-right">{pct(row.win_rate, 1)}</td>
                <td className={`numeric px-2 py-1.5 text-right font-medium ${tone(row.net_pnl)}`}>
                  {money(row.net_pnl)}
                </td>
                <td className={`numeric px-2 py-1.5 text-right ${tone(row.net_pnl)}`}>
                  {money(row.trades ? row.net_pnl / row.trades : 0)}
                </td>
                <td className="px-2 py-1.5">
                  <div className="h-2 w-full bg-[var(--bg-hover)]">
                    <div
                      className="h-2"
                      style={{
                        width: `${width}%`,
                        background: row.net_pnl >= 0 ? '#0f766e' : '#be123c',
                      }}
                    />
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function BacktestLabSection3({ context }: { context: Context }) {
  const { detail } = context;
  const [tab, setTab] = useState<Tab>('Year');
  const run = detail.data;
  if (!run) return null;

  const monthly: Row[] = run.summary.monthly.map(row => ({
    key: row.month,
    net_pnl: row.net_pnl,
    trades: row.trades,
    wins: row.wins,
    losses: row.losses,
    win_rate: row.win_rate,
  }));
  // Newest first reads better in a scroll box; the chart stays chronological.
  const daily = [...run.daily].reverse();
  const yearly = [...run.yearly].reverse();
  const rows = tab === 'Year' ? yearly : tab === 'Month' ? [...monthly].reverse() : daily;

  return (
    <Card className="terminal-card">
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="text-sm uppercase tracking-[0.06em] text-[var(--text-secondary)]">
            Period breakdown
          </CardTitle>
          <div className="flex gap-1">
            {TABS.map(name => (
              <button
                key={name}
                type="button"
                onClick={() => setTab(name)}
                className={`border px-3 py-1 text-[11px] font-medium transition-colors ${
                  tab === name
                    ? 'border-[var(--border-strong)] bg-[var(--text-primary)] text-white'
                    : 'border-[var(--border-subtle)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'
                }`}
              >
                {name}
              </button>
            ))}
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <Table
          rows={rows}
          empty={
            tab === 'Day'
              ? 'No day had a trade in this window.'
              : 'No closed trades in this window.'
          }
        />
      </CardContent>
    </Card>
  );
}
