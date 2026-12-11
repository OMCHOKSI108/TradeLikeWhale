'use client';

import { useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { ArrowUpRight, FlaskConical } from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import api from '@/lib/api';

import type { BacktestManifest } from '../backtests/definitions';

function money(value: number | null | undefined) {
  if (value === null || value === undefined || !Number.isFinite(value)) return '—';
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 2,
  }).format(value);
}

function stamp(value: string | null | undefined) {
  if (!value) return '—';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function DashboardPageSection5() {
  const router = useRouter();
  const runs = useQuery({
    queryKey: ['backtest-runs'],
    queryFn: async () =>
      (await api.get<{ runs: BacktestManifest[] }>('/api/research/backtests')).data.runs,
    refetchInterval: 30000,
  });
  const stored = runs.data ?? [];
  const latest = stored[0];

  return (
    <Card className="terminal-card mt-6">
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="flex items-center gap-2 text-[var(--terminal-gray-900)]">
            <FlaskConical className="h-5 w-5" />
            Backtests
          </CardTitle>
          <Button variant="terminal-secondary" size="sm" onClick={() => router.push('/dashboard/strategies')}>
            Open strategies
            <ArrowUpRight className="ml-1 h-3.5 w-3.5" />
          </Button>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {stored.length === 0 ? (
          <p className="text-sm text-[var(--terminal-gray-600)]">
            No stored runs yet. Open Strategies to run a backtest for a configured symbol.
          </p>
        ) : (
          <>
            <Select
              onValueChange={value => router.push(`/dashboard/strategies?run=${value}`)}
            >
              <SelectTrigger className="h-auto min-h-11 w-full border-[var(--border-subtle)] bg-[var(--card)] py-2 text-left">
                <SelectValue placeholder="Pick a stored backtest…" />
              </SelectTrigger>
              <SelectContent className="border-[var(--border-subtle)] bg-[var(--card)]">
                {stored.map(run => (
                  <SelectItem key={run.id} value={run.id} className="py-2">
                    <div className="flex flex-col gap-0.5">
                      <span className="text-[13px] font-medium">
                        {run.strategy} · {run.symbol} {run.timeframe}
                      </span>
                      <span className="text-[11px] text-[var(--text-secondary)]">
                        {stamp(run.created_at)} · {run.preset} · {money(run.metrics?.net_profit)}{' '}
                        {run.metrics ? `(${run.metrics.return_pct.toFixed(1)}%)` : ''}
                      </span>
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            {latest ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {[
                  ['Net', money(latest.metrics?.net_profit)],
                  ['Return', `${latest.metrics?.return_pct?.toFixed(2) ?? '—'}%`],
                  ['Trades', String(latest.metrics?.total_trades ?? '—')],
                  ['Max DD', `${latest.metrics?.max_drawdown_pct?.toFixed(2) ?? '—'}%`],
                ].map(([label, value]) => (
                  <div key={label} className="border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-2">
                    <div className="text-[10px] uppercase tracking-[0.06em] text-[var(--text-muted)]">
                      {label}
                    </div>
                    <div className="numeric text-sm font-semibold text-[var(--terminal-gray-900)]">
                      {value}
                    </div>
                  </div>
                ))}
              </div>
            ) : null}
            <p className="text-[11px] text-[var(--terminal-gray-600)]">
              Latest run {stamp(latest?.created_at)} · {stored.length} stored run
              {stored.length === 1 ? '' : 's'}
            </p>
          </>
        )}
      </CardContent>
    </Card>
  );
}
