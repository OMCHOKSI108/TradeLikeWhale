'use client';

import { useMemo, useState } from 'react';
import { Download, FileCode2, TrendingDown, TrendingUp } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import type { useBacktests } from '../useBacktests';
import { day, money, num, pct, stamp, tone } from '../format';
import type { BacktestTrade } from '../definitions';

type Context = ReturnType<typeof useBacktests>;

const DOWNLOADS = ['manifest.json', 'summary.json', 'trades.csv', 'equity.csv', 'job.json', 'reproduce.sh'];

function Extreme({
  label,
  trade,
  icon,
}: {
  label: string;
  trade?: BacktestTrade;
  icon: React.ReactNode;
}) {
  if (!trade) return null;
  return (
    <div className="border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
      <div className="flex items-center justify-between">
        <span className="flex items-center gap-1 text-[10px] uppercase tracking-[0.06em] text-[var(--text-muted)]">
          {icon}
          {label}
        </span>
        <span className={`numeric text-sm font-semibold ${tone(trade.net_pnl)}`}>
          {money(trade.net_pnl)}
        </span>
      </div>
      <div className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-[11px] text-[var(--text-secondary)]">
        <span>Side</span>
        <span className="text-right uppercase">{trade.side}</span>
        <span>Entry</span>
        <span className="numeric text-right">{stamp(trade.entry_time)}</span>
        <span>Exit</span>
        <span className="numeric text-right">{stamp(trade.exit_time)}</span>
        <span>Price</span>
        <span className="numeric text-right">
          {num(trade.entry_price, 2)} → {num(trade.exit_price, 2)}
        </span>
        <span>R multiple</span>
        <span className={`numeric text-right ${tone(trade.r_multiple)}`}>
          {num(trade.r_multiple)}R
        </span>
        <span>Reason</span>
        <span className="text-right">{trade.exit_reason}</span>
        <span>Bars held</span>
        <span className="numeric text-right">{trade.bars_held}</span>
      </div>
    </div>
  );
}

export function BacktestLabSection4({ context }: { context: Context }) {
  const { detail, download, loadCode, code, busyFile } = context;
  const [limit, setLimit] = useState(200);
  const run = detail.data;
  const trades = useMemo(() => run?.trades ?? [], [run]);
  const visible = useMemo(() => [...trades].reverse().slice(0, limit), [trades, limit]);
  if (!run) return null;

  return (
    <div className="space-y-4">
      <Card className="terminal-card">
        <CardHeader className="pb-2">
          <CardTitle className="text-sm uppercase tracking-[0.06em] text-[var(--text-secondary)]">
            Extremes
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-2">
            <Extreme
              label="Biggest win"
              trade={run.extremes.best_trade}
              icon={<TrendingUp className="h-3 w-3" />}
            />
            <Extreme
              label="Biggest loss"
              trade={run.extremes.worst_trade}
              icon={<TrendingDown className="h-3 w-3" />}
            />
          </div>
        </CardContent>
      </Card>

      <Card className="terminal-card">
        <CardHeader className="pb-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle className="text-sm uppercase tracking-[0.06em] text-[var(--text-secondary)]">
              Trade history — all {trades.length.toLocaleString()} trades
            </CardTitle>
            <span className="text-[11px] text-[var(--text-secondary)]">
              newest first, showing {visible.length}
            </span>
          </div>
        </CardHeader>
        <CardContent>
          {trades.length === 0 ? (
            <p className="py-8 text-center text-xs text-[var(--text-muted)]">
              This window produced no trades.
            </p>
          ) : (
            <>
              <div className="max-h-[520px] overflow-auto">
                <table className="w-full border-collapse text-xs">
                  <thead className="sticky top-0 bg-[var(--card)]">
                    <tr className="border-b border-[var(--border-subtle)]">
                      <th className="px-2 py-2 text-left">Exit</th>
                      <th className="px-2 py-2 text-left">Side</th>
                      <th className="px-2 py-2 text-right">Entry</th>
                      <th className="px-2 py-2 text-right">Exit px</th>
                      <th className="px-2 py-2 text-right">SL</th>
                      <th className="px-2 py-2 text-right">TP</th>
                      <th className="px-2 py-2 text-right">Lots</th>
                      <th className="px-2 py-2 text-right">R</th>
                      <th className="px-2 py-2 text-right">Net</th>
                      <th className="px-2 py-2 text-right">Balance</th>
                      <th className="px-2 py-2 text-left">Reason</th>
                      <th className="px-2 py-2 text-right">Bars</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visible.map((trade, index) => (
                      <tr
                        key={`${trade.exit_time}-${index}`}
                        className="border-b border-[var(--border-subtle)] hover:bg-[var(--bg-hover)]"
                      >
                        <td className="numeric px-2 py-1.5 whitespace-nowrap">
                          {stamp(trade.exit_time)}
                        </td>
                        <td
                          className={`px-2 py-1.5 uppercase ${
                            trade.side === 'BUY'
                              ? 'text-[var(--terminal-green)]'
                              : 'text-[var(--terminal-red)]'
                          }`}
                        >
                          {trade.side}
                        </td>
                        <td className="numeric px-2 py-1.5 text-right">
                          {num(trade.entry_price, 2)}
                        </td>
                        <td className="numeric px-2 py-1.5 text-right">
                          {num(trade.exit_price, 2)}
                        </td>
                        <td className="numeric px-2 py-1.5 text-right">
                          {num(trade.sl_initial, 2)}
                        </td>
                        <td className="numeric px-2 py-1.5 text-right">{num(trade.tp, 2)}</td>
                        <td className="numeric px-2 py-1.5 text-right">{num(trade.volume, 2)}</td>
                        <td className={`numeric px-2 py-1.5 text-right ${tone(trade.r_multiple)}`}>
                          {num(trade.r_multiple)}
                        </td>
                        <td className={`numeric px-2 py-1.5 text-right font-medium ${tone(trade.net_pnl)}`}>
                          {money(trade.net_pnl)}
                        </td>
                        <td className="numeric px-2 py-1.5 text-right">
                          {money(trade.balance_after, 0)}
                        </td>
                        <td className="px-2 py-1.5 text-[var(--text-secondary)]">
                          {trade.exit_reason}
                        </td>
                        <td className="numeric px-2 py-1.5 text-right">{trade.bars_held}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {limit < trades.length ? (
                <div className="mt-3 flex flex-wrap justify-center gap-2">
                  <Button variant="terminal-secondary" size="sm" onClick={() => setLimit(limit + 300)}>
                    Show more ({trades.length - limit} left)
                  </Button>
                  <Button variant="terminal-secondary" size="sm" onClick={() => setLimit(trades.length)}>
                    Show all {trades.length}
                  </Button>
                </div>
              ) : null}
            </>
          )}
        </CardContent>
      </Card>

      <Card className="terminal-card">
        <CardHeader className="pb-2">
          <CardTitle className="flex items-center gap-2 text-sm uppercase tracking-[0.06em] text-[var(--text-secondary)]">
            <FileCode2 className="h-4 w-4" />
            Stored files &amp; reproducible code
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-[11px] text-[var(--text-secondary)]">
            Everything lives in <code>reports/{run.manifest.engine}/{run.manifest.id}/</code>.{' '}
            <code>reproduce.sh</code> re-runs the exact CLI command; <code>job.json</code> holds the
            payload and every resolved parameter.
          </p>
          <div className="flex flex-wrap gap-2">
            {DOWNLOADS.map(name => (
              <Button
                key={name}
                variant="terminal-secondary"
                size="sm"
                disabled={busyFile === name}
                onClick={() => download(run.manifest.id, name)}
              >
                <Download className="mr-1 h-3.5 w-3.5" />
                {name}
              </Button>
            ))}
            <Button
              variant="terminal-secondary"
              size="sm"
              disabled={busyFile === 'reproduce.sh'}
              onClick={() => loadCode(run.manifest.id)}
            >
              <FileCode2 className="mr-1 h-3.5 w-3.5" />
              View reproduce.sh
            </Button>
          </div>
          {code ? (
            <pre className="max-h-56 overflow-auto border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 text-[11px] leading-relaxed text-[var(--text-primary)]">
              {code}
            </pre>
          ) : null}
          <p className="text-[11px] text-[var(--text-secondary)]">
            Window {day(run.summary.data_start)} → {day(run.summary.data_end)} ·{' '}
            {run.summary.rows.toLocaleString()} bars · slippage{' '}
            {String(run.manifest.costs.slippage_points ?? '—')} pts · commission{' '}
            {money(Number(run.manifest.costs.commission_per_lot ?? 0))}/lot ·{' '}
            {pct(run.summary.exposure_pct)} exposure.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
