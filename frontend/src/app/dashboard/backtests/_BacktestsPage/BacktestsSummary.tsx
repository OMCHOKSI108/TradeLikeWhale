'use client';

import { Download, FileText } from 'lucide-react';

import { Button } from '@/components/ui/button';
import type { BacktestManifest, BacktestSummary } from '../definitions';
import { money, number, percent, tone } from '../format';

interface Kpi {
  label: string;
  value: string;
  signed?: number | null;
}

function kpis(active: BacktestManifest, summary?: BacktestSummary): Kpi[] {
  const metrics = active.metrics;
  const netProfit = summary?.net_profit ?? metrics?.net_profit;
  const returnPct = summary?.return_pct ?? metrics?.return_pct;
  const initial = summary?.monthly_reset_balance ?? summary?.initial_balance ?? metrics?.initial_balance;
  const overall = summary?.overall_balance ?? summary?.final_balance ?? metrics?.overall_balance;
  const isAdvanced = summary?.mode === 'ADVANCED_MONTHLY_RESET' || active.engine === 'advanced';
  const rows: Kpi[] = [
    { label: isAdvanced ? 'Monthly reset' : 'Initial balance', value: money(initial) },
    { label: isAdvanced ? 'Final month ending' : 'Overall balance', value: money(overall) },
    { label: isAdvanced ? 'Overall P&L' : 'Net P&L', value: money(netProfit), signed: netProfit },
    { label: 'Return', value: percent(returnPct), signed: returnPct },
  ];
  if (isAdvanced || summary?.total_deposits != null) {
    rows.push(
      { label: 'Total deposits', value: money(summary?.total_deposits ?? metrics?.total_deposits) },
      {
        label: 'Total withdrawals',
        value: money(summary?.total_withdrawals ?? metrics?.total_withdrawals),
        signed: summary?.total_withdrawals ?? metrics?.total_withdrawals,
      },
    );
  }
  rows.push(
    { label: 'Trades', value: number(summary?.total_trades ?? metrics?.total_trades, 0) },
    { label: 'Win rate', value: percent(summary?.win_rate ?? metrics?.win_rate) },
    { label: 'Profit factor', value: number(summary?.profit_factor ?? metrics?.profit_factor, 3) },
    {
      label: 'Max drawdown',
      value: percent(summary?.max_drawdown_pct ?? metrics?.max_drawdown_pct),
    },
    { label: 'Sharpe', value: number(summary?.sharpe, 2) },
    { label: 'Exposure', value: percent(summary?.exposure_pct) },
    {
      label: 'Points captured',
      value: number(summary?.captured_points, 0),
      signed: summary?.captured_points,
    },
    {
      label: 'Avg points / trade',
      value: number(summary?.average_points, 1),
      signed: summary?.average_points,
    },
  );
  return rows;
}

export function BacktestsSummary({
  active,
  summary,
  reportText,
  reportLoading,
  onDownload,
}: {
  active: BacktestManifest;
  summary?: BacktestSummary;
  reportText?: string;
  reportLoading: boolean;
  onDownload: (name: string) => void;
}) {
  const downloads = [
    active.files?.trades ? ['trades.csv', 'Trades CSV'] : null,
    active.files?.equity ? ['equity.csv', 'Equity CSV'] : null,
    active.files?.report ? ['report.md', 'Report MD'] : null,
    active.files?.pdf ? ['report.pdf', 'Report PDF'] : null,
    active.files?.manifest ? ['manifest.json', 'Manifest'] : null,
    active.files?.detail ? ['detail.json', 'Detail JSON'] : null,
  ].filter((item): item is [string, string] => item !== null);

  return (
    <section className="terminal-card min-w-0 p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="font-medium">{active.strategy}</h2>
          <p className="mt-1 text-xs text-[var(--muted-foreground)]">
            {active.symbol} · {active.timeframe} · {active.start ?? '—'} → {active.end ?? '—'}
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-[10px] uppercase tracking-[0.06em]">
            <span className="rounded bg-[var(--terminal-gray-100)] px-2 py-0.5">
              engine: {active.engine}
            </span>
            {active.fee_regime?.label && (
              <span className="rounded bg-[var(--terminal-orange)]/10 px-2 py-0.5 text-[var(--terminal-orange)]">
                {active.fee_regime.label}
              </span>
            )}
            <span className="rounded bg-[var(--terminal-gray-100)] px-2 py-0.5">
              run: {active.id}
            </span>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {downloads.map(([file, label]) => (
            <Button
              key={file}
              variant="terminal-secondary"
              size="sm"
              onClick={() => onDownload(file)}
            >
              <Download className="mr-1.5 h-3.5 w-3.5" /> {label}
            </Button>
          ))}
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {kpis(active, summary).map(kpi => (
          <div
            key={kpi.label}
            className="border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3"
          >
            <div className="text-[10px] uppercase tracking-[0.06em] text-[var(--text-muted)]">
              {kpi.label}
            </div>
            <div
              className={`numeric mt-1 text-sm font-semibold ${
                kpi.signed !== undefined ? tone(kpi.signed) : ''
              }`}
            >
              {kpi.value}
            </div>
          </div>
        ))}
      </div>

      {summary && (
        <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-[var(--muted-foreground)] sm:grid-cols-4">
          <span>Initial: {money(summary.initial_balance)}</span>
          <span>Final: {money(summary.final_equity)}</span>
          <span>Bars: {number(summary.rows, 0)}</span>
          <span>Skipped: {number(summary.skipped, 0)}</span>
        </div>
      )}

      {reportLoading && (
        <p className="mt-4 text-xs text-[var(--muted-foreground)]">Loading report…</p>
      )}
      {reportText && (
        <details className="mt-5" open>
          <summary className="flex cursor-pointer items-center gap-2 text-sm font-medium">
            <FileText className="h-4 w-4" /> Markdown report
          </summary>
          <pre className="mt-2 max-h-96 overflow-auto rounded-md bg-[#101418] p-4 text-[11px] leading-5 text-[#d6deeb]">
            {reportText}
          </pre>
        </details>
      )}
    </section>
  );
}
