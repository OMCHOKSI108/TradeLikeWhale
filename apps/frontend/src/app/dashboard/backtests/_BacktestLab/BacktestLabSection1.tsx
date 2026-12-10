'use client';

import { useMemo, useState } from 'react';
import { CalendarClock, Play, RefreshCw } from 'lucide-react';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

import type { useBacktests } from '../useBacktests';
import { money, pct, stamp, tone } from '../format';

type Context = ReturnType<typeof useBacktests>;

const PRESET_LABEL: Record<string, string> = {
  pdhl: 'BoomingBulls PDHL — PDH/PDL sweep, 1:3, 50% trail',
  ea_default: 'EA default — ADX + EMA, 2.5R',
  trend_vol: 'Trend + volatility floor — H4 EMA, 5R, best return',
  trend_vol_balanced: 'Trend + volatility floor — H4 EMA, 3.5R, lower risk',
  raw_pine: 'Raw LuxAlgo breaks — no filter, 3.5R',
  swing: 'Swing stop — low frequency, long holds',
};

const STATUS_LABEL: Record<string, string> = {
  idle: 'Ready',
  queued: 'Queued…',
  running: 'Running simulation…',
  done: 'Finished',
  failed: 'Failed',
};

export function BacktestLabSection1({ context }: { context: Context }) {
  const { runs, launch, status, error, selectedId, select, setError } = context;
  const [symbol, setSymbol] = useState('XAUUSD');
  const [timeframe, setTimeframe] = useState('15min');
  const [preset, setPreset] = useState('pdhl');
  const [start, setStart] = useState('2023-01-01');
  const [end, setEnd] = useState(new Date().toISOString().slice(0, 10));
  const [balance, setBalance] = useState(10000);

  const datasets = useMemo(() => context.datasets.data?.datasets ?? [], [context.datasets.data]);
  const supported = useMemo(() => datasets.filter(row => row.supported), [datasets]);
  const symbols = useMemo(
    () => [...new Set(supported.map(row => row.symbol))].sort(),
    [supported],
  );
  const timeframes = useMemo(
    () => [...new Set(supported.filter(row => row.symbol === symbol).map(row => row.timeframe))].sort(),
    [supported, symbol],
  );
  const activeTimeframe = timeframes.includes(timeframe) ? timeframe : (timeframes[0] ?? timeframe);
  const askSource = supported.find(
    row => row.symbol === symbol && row.timeframe === activeTimeframe,
  )?.ask_source;
  const presets =
    context.datasets.data?.presets ??
    ['pdhl', 'trend_vol', 'trend_vol_balanced', 'raw_pine', 'ea_default', 'swing'];
  const stored = runs.data ?? [];
  const selected = stored.find(run => run.id === selectedId) ?? null;
  const busy = status === 'queued' || status === 'running';

  return (
    <Card className="terminal-card">
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle className="flex items-center gap-2 text-lg text-[var(--terminal-gray-900)]">
            <CalendarClock className="h-5 w-5" />
            Backtest lab
          </CardTitle>
          <div className="flex items-center gap-2">
            <Badge
              className={`border-current bg-transparent ${
                status === 'failed'
                  ? 'text-[var(--terminal-red)]'
                  : status === 'done'
                    ? 'text-[var(--terminal-green)]'
                    : 'text-[var(--text-secondary)]'
              }`}
            >
              {STATUS_LABEL[status]}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setError('');
                runs.refetch();
              }}
            >
              <RefreshCw className={`mr-1 h-4 w-4 ${runs.isFetching ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-6">
        {error ? (
          <p className="border border-[var(--terminal-red)] bg-[var(--bg-canvas)] px-3 py-2 text-xs text-[var(--terminal-red)]">
            {error}
          </p>
        ) : null}

        {/* Stored results dropdown */}
        <div className="grid gap-2">
          <Label className="text-[11px] uppercase tracking-[0.06em]">
            Stored backtests
          </Label>
          {stored.length === 0 ? (
            <p className="border border-dashed border-[var(--border-subtle)] px-3 py-6 text-center text-xs text-[var(--text-muted)]">
              No stored runs yet. A run is written to <code>reports/&lt;engine&gt;/&lt;id&gt;/</code>
              the first time you submit one below.
            </p>
          ) : (
            <Select
              value={selectedId ?? undefined}
              onValueChange={value => select(value)}
            >
              <SelectTrigger className="h-auto min-h-11 w-full border-[var(--border-subtle)] bg-[var(--card)] py-2 text-left text-[var(--terminal-gray-900)]">
                <SelectValue placeholder="Pick a backtest to open the full breakdown" />
              </SelectTrigger>
              <SelectContent className="border-[var(--border-subtle)] bg-[var(--card)]">
                {stored.map(run => (
                  <SelectItem key={run.id} value={run.id} className="py-2">
                    <div className="flex w-full flex-col gap-0.5 text-left">
                      <span className="text-[13px] font-medium">
                        {run.strategy} · {run.symbol} {run.timeframe} · {run.preset}
                      </span>
                      <span className="text-[11px] text-[var(--text-secondary)]">
                        Run {stamp(run.created_at)}
                        {run.metrics
                          ? ` · ${money(run.metrics.net_profit)} (${pct(run.metrics.return_pct)}) · ${run.metrics.total_trades} trades`
                          : ''}
                      </span>
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          )}
        </div>

        {selected ? (
          <div className="grid grid-cols-2 gap-3 border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 sm:grid-cols-4 lg:grid-cols-6">
            {[
              ['Net', money(selected.metrics.net_profit), selected.metrics.net_profit],
              ['Return', pct(selected.metrics.return_pct), selected.metrics.return_pct],
              ['Profit factor', selected.metrics.profit_factor?.toFixed(2) ?? '—', selected.metrics.profit_factor - 1],
              ['Trades', String(selected.metrics.total_trades), null],
              ['Win rate', pct(selected.metrics.win_rate), null],
              ['Max DD', pct(selected.metrics.max_drawdown_pct), null],
            ].map(([label, value, sign]) => (
              <div key={String(label)}>
                <div className="text-[10px] uppercase tracking-[0.06em] text-[var(--text-muted)]">
                  {label}
                </div>
                <div className={`numeric text-sm font-semibold ${tone(sign as number | null)}`}>
                  {value}
                </div>
              </div>
            ))}
          </div>
        ) : null}

        {/* New run */}
        <div className="border-t border-[var(--border-subtle)] pt-4">
          <p className="mb-3 text-[11px] uppercase tracking-[0.06em] text-[var(--text-muted)]">
            New run — writes actual simulation results to disk
          </p>
          <form
            className="grid gap-3 md:grid-cols-2 lg:grid-cols-6"
            onSubmit={event => {
              event.preventDefault();
              launch.mutate({
                symbol,
                timeframe: activeTimeframe,
                preset,
                start,
                end,
                initial_balance: balance,
              });
            }}
          >
            <div className="grid gap-1">
              <Label htmlFor="bt-symbol">Symbol</Label>
              <Select
                value={symbol}
                onValueChange={next => {
                  setSymbol(next);
                  const nextFrames = supported
                    .filter(row => row.symbol === next)
                    .map(row => row.timeframe);
                  if (!nextFrames.includes(timeframe)) setTimeframe(nextFrames[0] ?? '15min');
                }}
              >
                <SelectTrigger id="bt-symbol" className="bg-[var(--card)]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)]">
                  {(symbols.length ? symbols : ['XAUUSD']).map(name => (
                    <SelectItem key={name} value={name}>
                      {name.replace('#', '')}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-1">
              <Label htmlFor="bt-tf">Timeframe</Label>
              <Select
                value={activeTimeframe}
                onValueChange={setTimeframe}
              >
                <SelectTrigger id="bt-tf" className="bg-[var(--card)]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)]">
                  {(timeframes.length ? timeframes : ['15min']).map(name => (
                    <SelectItem key={name} value={name}>
                      {name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-1 lg:col-span-2">
              <Label htmlFor="bt-preset">Strategy</Label>
              <Select value={preset} onValueChange={setPreset}>
                <SelectTrigger id="bt-preset" className="bg-[var(--card)]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)]">
                  {presets.map(name => (
                    <SelectItem key={name} value={name}>
                      {PRESET_LABEL[name] ?? name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid gap-1">
              <Label htmlFor="bt-start">Start</Label>
              <Input
                id="bt-start"
                type="date"
                value={start}
                onChange={event => setStart(event.target.value)}
                className="bg-[var(--card)] py-2 text-[var(--terminal-gray-900)]"
              />
            </div>

            <div className="grid gap-1">
              <Label htmlFor="bt-end">End</Label>
              <Input
                id="bt-end"
                type="date"
                value={end}
                onChange={event => setEnd(event.target.value)}
                className="bg-[var(--card)] py-2 text-[var(--terminal-gray-900)]"
              />
            </div>

            <div className="grid gap-1">
              <Label htmlFor="bt-balance">Start balance</Label>
              <Input
                id="bt-balance"
                type="number"
                min={100}
                step={100}
                value={balance}
                onChange={event => setBalance(Number(event.target.value) || 10000)}
                className="bg-[var(--card)] py-2 text-[var(--terminal-gray-900)]"
              />
            </div>

            <div className="flex items-end">
              <Button
                type="submit"
                variant="terminal-primary"
                className="w-full"
                disabled={busy || launch.isPending}
              >
                {busy ? (
                  <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <Play className="mr-2 h-4 w-4" />
                )}
                {busy ? 'Running…' : 'Run backtest'}
              </Button>
            </div>
          </form>
          <p className="mt-2 text-[11px] text-[var(--text-secondary)]">
            Simulation only — reads the local CSV, never the broker.
            {askSource === 'synthetic'
              ? ' This feed is bid-only, so the ask is rebuilt from the fixed fractional spread recorded in contract_specs.py.'
              : ' This feed carries real ask columns.'}{' '}
            Symbols without a verified contract spec are hidden rather than guessed.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
