'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { FileText, FlaskConical } from 'lucide-react';

import api from '@/lib/api';
import type { BacktestDetail, BacktestManifest } from './definitions';

interface ReportFile {
  name: string;
  bytes: number;
}

function money(value: number | null | undefined) {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 2,
  }).format(value);
}

export default function BacktestsPage() {
  const [selectedId, setSelectedId] = useState('');
  const runs = useQuery({
    queryKey: ['backtest-runs'],
    queryFn: async () =>
      (await api.get<{ runs: BacktestManifest[] }>('/api/research/backtests')).data.runs,
  });
  const reports = useQuery({
    queryKey: ['backtest-markdown-reports'],
    queryFn: async () => (await api.get<{ reports: ReportFile[] }>('/api/reports')).data.reports,
  });
  const stored = runs.data ?? [];
  const activeId = selectedId || stored[0]?.id || '';
  const detail = useQuery({
    queryKey: ['backtest-detail', activeId],
    enabled: Boolean(activeId),
    queryFn: async () =>
      (await api.get<BacktestDetail>(`/api/research/backtests/${encodeURIComponent(activeId)}`)).data,
  });
  const active = stored.find(run => run.id === activeId);

  return (
    <div className="mx-auto max-w-7xl space-y-6 p-4 sm:p-8">
      <div>
        <p className="text-xs tracking-widest text-[var(--primary)]">BACKTESTS</p>
        <h1 className="mt-2 flex items-center gap-2 text-2xl font-semibold">
          <FlaskConical className="h-6 w-6" /> Stored runs
        </h1>
        <p className="mt-2 text-sm text-[var(--muted-foreground)]">
          Browse reproducible simulations and their Markdown report artifacts.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(280px,380px)_1fr]">
        <section className="terminal-card p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-medium">Stored runs</h2>
            <span className="text-xs text-[var(--muted-foreground)]">{stored.length}</span>
          </div>
          <div className="mt-4 divide-y divide-[var(--border)]">
            {stored.map(run => (
              <button
                key={run.id}
                type="button"
                onClick={() => setSelectedId(run.id)}
                className={`block w-full py-3 text-left ${run.id === activeId ? 'bg-[var(--muted)]' : ''}`}
              >
                <span className="block text-sm font-medium">{run.strategy}</span>
                <span className="mt-1 block text-xs text-[var(--muted-foreground)]">
                  {run.symbol} · {run.timeframe} · {money(run.metrics?.net_profit)}
                </span>
              </button>
            ))}
            {!runs.isLoading && stored.length === 0 && (
              <p className="py-3 text-sm text-[var(--muted-foreground)]">No stored runs yet.</p>
            )}
          </div>
        </section>

        <section className="terminal-card min-w-0 p-5">
          {active ? (
            <>
              <h2 className="font-medium">{active.strategy}</h2>
              <p className="mt-1 text-xs text-[var(--muted-foreground)]">
                {active.symbol} · {active.timeframe} · {active.start ?? '—'} → {active.end ?? '—'}
              </p>
              <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {[
                  ['Net P&L', money(active.metrics?.net_profit)],
                  ['Return', `${active.metrics?.return_pct?.toFixed(2) ?? '—'}%`],
                  ['Trades', String(active.metrics?.total_trades ?? '—')],
                  ['Max DD', `${active.metrics?.max_drawdown_pct?.toFixed(2) ?? '—'}%`],
                ].map(([label, value]) => (
                  <div key={label} className="border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                    <div className="text-[10px] uppercase tracking-[0.06em] text-[var(--text-muted)]">{label}</div>
                    <div className="numeric mt-1 text-sm font-semibold">{value}</div>
                  </div>
                ))}
              </div>
              {detail.data && 'summary' in detail.data && (
                <pre className="mt-5 max-h-96 overflow-auto rounded-md bg-[var(--background)] p-4 text-xs">
                  {JSON.stringify(detail.data.summary, null, 2)}
                </pre>
              )}
            </>
          ) : (
            <p className="text-sm text-[var(--muted-foreground)]">Select a stored run to inspect it.</p>
          )}
          <div className="mt-6 border-t border-[var(--border)] pt-4">
            <h3 className="flex items-center gap-2 text-sm font-medium"><FileText className="h-4 w-4" /> Markdown report</h3>
            <div className="mt-2 space-y-1">
              {(reports.data ?? []).filter(report => report.name.endsWith('.md')).map(report => (
                <a
                  key={report.name}
                  href={`/api/reports/${encodeURIComponent(report.name)}`}
                  target="_blank"
                  rel="noreferrer"
                  className="block truncate text-xs text-[var(--primary)] hover:underline"
                >
                  {report.name}
                </a>
              ))}
              {reports.data?.every(report => !report.name.endsWith('.md')) && (
                <p className="text-xs text-[var(--muted-foreground)]">No Markdown reports available.</p>
              )}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
