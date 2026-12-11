'use client';

import { useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Code2, FileText, LoaderCircle, Play, X } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import api from '@/lib/api';
import type { StrategySourceFile } from '@/lib/domain';
import type { useStrategiesPageState } from './useStrategiesPageState';

type Context = ReturnType<typeof useStrategiesPageState>;

function metric(metrics: Record<string, number | null> | undefined, ...keys: string[]) {
  for (const key of keys) {
    const value = metrics?.[key];
    if (typeof value === 'number') return value;
  }
  return null;
}

function formatMetric(value: number | null, suffix = '') {
  return value === null ? '—' : `${value.toLocaleString(undefined, { maximumFractionDigits: 2 })}${suffix}`;
}

export function StrategyDetailsPanel({ context }: { context: Context }) {
  const { focusedStrategy, setFocusedStrategy, strategies, runBacktestMutation, backtestJob } = context;
  const strategy = strategies.find(item => item.name === focusedStrategy);
  const [source, setSource] = useState<{ file: StrategySourceFile; text: string } | null>(null);
  const [sourceLoading, setSourceLoading] = useState(false);
  const [symbol, setSymbol] = useState('');
  const [timeframe, setTimeframe] = useState('15min');
  const [start, setStart] = useState('2023-01-01');
  const [end, setEnd] = useState(new Date().toISOString().slice(0, 10));
  const [balance, setBalance] = useState(10000);

  const required = useMemo(() => strategy?.backtests?.required ?? [], [strategy?.backtests?.required]);
  const symbols = useMemo(
    () => [...new Set(required.length ? required.map(item => item.symbol) : strategy?.symbols ?? [])],
    [required, strategy?.symbols],
  );
  const selectedSymbol = symbol && symbols.includes(symbol) ? symbol : (symbols[0] ?? 'XAUUSD');
  const selectedRun = backtestJob.data?.status === 'completed' ? backtestJob.data.result : null;

  if (!strategy) return null;

  const files = strategy.source_files ?? [];
  const openSource = async (file: StrategySourceFile) => {
    setSourceLoading(true);
    try {
      const response = await api.get(`/api/strategies/${encodeURIComponent(strategy.name)}/source`, {
        params: { file: file.path },
        responseType: 'text',
      });
      setSource({ file, text: String(response.data) });
    } finally {
      setSourceLoading(false);
    }
  };

  return (
    <Card className="terminal-card border-[var(--terminal-orange)]/40">
      <CardHeader className="flex flex-row items-start justify-between gap-4 border-b border-[var(--border-subtle)]">
        <div>
          <CardTitle className="text-xl text-[var(--terminal-gray-900)]">{strategy.name}</CardTitle>
          <p className="mt-1 max-w-3xl text-sm text-[var(--text-secondary)]">{strategy.description}</p>
        </div>
        <Button variant="ghost" size="sm" aria-label="Close strategy details" onClick={() => setFocusedStrategy(null)}>
          <X className="h-4 w-4" />
        </Button>
      </CardHeader>
      <CardContent className="space-y-6 pt-5">
        <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wide text-[var(--text-secondary)]">
                <Code2 className="h-4 w-4" /> Linked implementation files
              </h3>
              {sourceLoading && <LoaderCircle className="h-4 w-4 animate-spin text-[var(--terminal-orange)]" />}
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {files.map(file => (
                <button
                  key={`${file.kind}-${file.path}`}
                  type="button"
                  onClick={() => openSource(file)}
                  className="border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 text-left transition hover:border-[var(--terminal-orange)]"
                >
                  <div className="flex items-center gap-2 text-sm font-medium text-[var(--terminal-gray-900)]">
                    <FileText className="h-4 w-4 text-[var(--terminal-orange)]" /> {file.kind.toUpperCase()}
                  </div>
                  <div className="mt-1 break-all font-mono text-[10px] text-[var(--text-secondary)]">{file.path}</div>
                </button>
              ))}
            </div>
            {source && (
              <div className="overflow-hidden border border-[var(--border-subtle)]">
                <div className="flex items-center justify-between bg-[var(--bg-canvas)] px-3 py-2 text-xs text-[var(--text-secondary)]">
                  <span className="font-mono">{source.file.path}</span>
                  <Button variant="ghost" size="sm" onClick={() => setSource(null)}>Close</Button>
                </div>
                <pre className="max-h-96 overflow-auto bg-[#101418] p-4 text-[11px] leading-5 text-[#d6deeb]">{source.text}</pre>
              </div>
            )}
          </div>

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wide text-[var(--text-secondary)]">Backtest coverage</h3>
              {strategy.backtests?.status === 'verified' ? (
                <span className="flex items-center gap-1 text-xs font-semibold text-[var(--terminal-green)]"><CheckCircle2 className="h-4 w-4" /> Fully covered</span>
              ) : (
                <span className="flex items-center gap-1 text-xs font-semibold text-[var(--terminal-orange)]"><AlertTriangle className="h-4 w-4" /> Needs runs</span>
              )}
            </div>
            <div className="overflow-x-auto border border-[var(--border-subtle)]">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--bg-canvas)] text-[var(--text-secondary)]"><tr><th className="p-2">Symbol</th><th className="p-2">Timeframe</th><th className="p-2">State</th></tr></thead>
                <tbody>
                  {required.map(item => {
                    const run = strategy.backtests?.runs.find(candidate => candidate.symbol.replace('#', '') === item.symbol && candidate.timeframe === item.timeframe);
                    return <tr key={`${item.symbol}-${item.timeframe}`} className="border-t border-[var(--border-subtle)]"><td className="p-2 font-medium">{item.symbol}</td><td className="p-2">{item.timeframe}</td><td className="p-2">{run ? <span className="text-[var(--terminal-green)]">Backtested</span> : <span className="text-[var(--terminal-orange)]">Not run</span>}</td></tr>;
                  })}
                </tbody>
              </table>
            </div>
            <form className="grid gap-2 sm:grid-cols-2" onSubmit={event => {
              event.preventDefault();
              runBacktestMutation.mutate({ strategy: strategy.name, symbol: selectedSymbol, timeframe, start, end, initial_balance: balance });
            }}>
              <label className="text-xs text-[var(--text-secondary)]">Symbol<select value={selectedSymbol} onChange={event => setSymbol(event.target.value)} className="mt-1 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--card)] p-2 text-sm text-[var(--terminal-gray-900)]">{symbols.map(item => <option key={item}>{item}</option>)}</select></label>
              <label className="text-xs text-[var(--text-secondary)]">Timeframe<select value={timeframe} onChange={event => setTimeframe(event.target.value)} className="mt-1 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--card)] p-2 text-sm text-[var(--terminal-gray-900)]"><option>5min</option><option>15min</option><option>30min</option><option>1hr</option><option>4hr</option><option>1day</option></select></label>
              <label className="text-xs text-[var(--text-secondary)]">Start<input type="date" value={start} onChange={event => setStart(event.target.value)} className="mt-1 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--card)] p-2 text-sm text-[var(--terminal-gray-900)]" /></label>
              <label className="text-xs text-[var(--text-secondary)]">End<input type="date" value={end} onChange={event => setEnd(event.target.value)} className="mt-1 w-full rounded-md border border-[var(--border-subtle)] bg-[var(--card)] p-2 text-sm text-[var(--terminal-gray-900)]" /></label>
              <label className="text-xs text-[var(--text-secondary)]">Initial balance<Input type="number" min={1} value={balance} onChange={event => setBalance(Number(event.target.value) || 10000)} className="mt-1" /></label>
              <div className="flex items-end"><Button type="submit" variant="terminal-primary" className="w-full" disabled={runBacktestMutation.isPending || ['pending', 'processing', 'running', 'queued'].includes(backtestJob.data?.status ?? '')}><Play className="mr-2 h-4 w-4" /> Run this strategy</Button></div>
            </form>
            {backtestJob.data?.status && backtestJob.data.status !== 'completed' && <p className="text-xs text-[var(--text-secondary)]">Backtest status: {backtestJob.data.status}</p>}
            {selectedRun?.metrics && <div className="grid grid-cols-2 gap-2 border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 sm:grid-cols-4"><div><div className="text-[10px] text-[var(--text-secondary)]">Net profit</div><div className="font-semibold">{formatMetric(metric(selectedRun.metrics, 'net_profit'))}</div></div><div><div className="text-[10px] text-[var(--text-secondary)]">Return</div><div className="font-semibold">{formatMetric(metric(selectedRun.metrics, 'total_return_pct', 'return_pct'), '%')}</div></div><div><div className="text-[10px] text-[var(--text-secondary)]">Trades</div><div className="font-semibold">{formatMetric(metric(selectedRun.metrics, 'total_trades'))}</div></div><div><div className="text-[10px] text-[var(--text-secondary)]">Win rate</div><div className="font-semibold">{formatMetric(metric(selectedRun.metrics, 'win_rate_pct', 'win_rate'), '%')}</div></div></div>}
          </div>
        </div>

        <div className="border-t border-[var(--border-subtle)] pt-4">
          <h3 className="mb-3 text-xs font-bold uppercase tracking-wide text-[var(--text-secondary)]">Stored runs</h3>
          {strategy.backtests?.runs.length ? <div className="grid gap-2 md:grid-cols-2">{strategy.backtests.runs.map(run => <div key={run.id} className="border border-[var(--border-subtle)] p-3 text-xs"><div className="font-medium text-[var(--terminal-gray-900)]">{run.symbol} · {run.timeframe} · {run.preset}</div><div className="mt-1 text-[var(--text-secondary)]">{run.start ?? run.window?.start} → {run.end ?? run.window?.end} · {formatMetric(metric(run.metrics, 'total_trades'))} trades</div></div>)}</div> : <p className="text-xs text-[var(--text-secondary)]">No stored simulation exists for this strategy yet. Run one above to create a dated result.</p>}
        </div>
      </CardContent>
    </Card>
  );
}
