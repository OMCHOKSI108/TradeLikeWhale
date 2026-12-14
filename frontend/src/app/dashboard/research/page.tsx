'use client';


import { useState } from 'react';
import { FlaskConical, Download, Play } from 'lucide-react';
import { useResearch } from './useResearch';

const kinds = [
  ['backtest', 'Ensemble backtest'], ['optimize', 'Parameter optimization'],
  ['master', 'Master optimization'], ['portfolio', 'Portfolio comparison'],
  ['ma_atr', 'Moving average + ATR'], ['train_lstm', 'LSTM training'], ['train_rl', 'RL training'],
];

export default function ResearchPage() {
  const research = useResearch();
  const [kind, setKind] = useState('backtest');
  const [symbol, setSymbol] = useState('EURUSD');
  const [timeframe, setTimeframe] = useState('15min');
  const [candles, setCandles] = useState(1000);
  const [trials, setTrials] = useState(20);
  const [initialBalance, setInitialBalance] = useState(10000);
  const [parameters, setParameters] = useState('{}');
  const [error, setError] = useState('');
  const submit = (event: React.FormEvent) => {
    event.preventDefault(); setError('');
    try {
      const parsed = JSON.parse(parameters);
      if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object') throw new Error('Parameters must be a JSON object.');
      research.submit.mutate({ kind, symbol, timeframe, candles, trials, seed: 42, initial_balance: initialBalance, parameters: parsed });
    } catch (error) { setError(error instanceof Error ? error.message : 'Invalid parameters.'); }
  };
  const field = 'mt-2 w-full rounded-md border border-[var(--border)] bg-[var(--muted)] p-2 text-sm';
  return (
    <div className="mx-auto max-w-7xl space-y-6 p-4 sm:p-8">
      <div><p className="text-xs tracking-widest text-[var(--primary)]">RESEARCH LAB</p>
        <h1 className="mt-2 text-2xl font-semibold">Test the process.</h1>
        <p className="mt-2 text-sm text-[var(--muted-foreground)]">Historical experiments run separately from trading. Results describe the tested data, not future returns.</p></div>
      <div className="grid gap-6 lg:grid-cols-[minmax(280px,380px)_1fr]">
        <form onSubmit={submit} className="terminal-card space-y-4 p-5">
          <h2 className="flex items-center gap-2 font-medium"><FlaskConical size={18} /> New experiment</h2>
          <label className="block text-xs">Method<select className={field} value={kind} onChange={e => setKind(e.target.value)}>{kinds.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
          <label className="block text-xs">Symbol<select className={field} value={symbol} onChange={e => setSymbol(e.target.value)}>{['EURUSD', 'GBPUSD', 'USDJPY', 'BTCUSD#', 'ETHUSD#'].map(s => <option key={s}>{s}</option>)}</select></label>
          <label className="block text-xs">Timeframe<select className={field} value={timeframe} onChange={e => setTimeframe(e.target.value)}>{['1min', '5min', '15min', '30min', '1hr', '4hr', '1day'].map(s => <option key={s}>{s}</option>)}</select></label>
          <div className="grid grid-cols-3 gap-3">
            <label className="text-xs">Candles<input className={field} type="number" min={320} max={10000} value={candles} onChange={e => setCandles(Number(e.target.value))} /></label>
            <label className="text-xs">Trials<input className={field} type="number" min={1} max={200} value={trials} onChange={e => setTrials(Number(e.target.value))} /></label>
            <label className="text-xs">Initial balance<input className={field} type="number" min={1} step="any" value={initialBalance} onChange={e => setInitialBalance(Number(e.target.value) || 10000)} /></label>
          </div>
          <label className="block text-xs">Parameter overrides<textarea className={`${field} min-h-28 font-mono`} value={parameters} onChange={e => setParameters(e.target.value)} spellCheck={false} /></label>
          {(error || research.submit.error) && <p role="alert" className="text-sm text-[var(--destructive)]">{error || research.submit.error?.message}</p>}
          <button className="terminal-button-primary flex items-center gap-2" disabled={research.submit.isPending}><Play size={15} /> Queue experiment</button>
          {research.job.data && <p aria-live="polite" className="text-sm">Job: {research.job.data.status}{research.job.data.result.error && ` — ${research.job.data.result.error}`}</p>}
          {research.job.data?.result.report && <button type="button" className="terminal-button-secondary" onClick={() => research.download(research.job.data!.result.report!)}>Download result</button>}
        </form>
        <section className="terminal-card min-w-0 p-5">
          <div className="flex items-center justify-between gap-3"><h2 className="font-medium">Research reports</h2><button className="text-xs text-[var(--primary)]" onClick={() => research.reports.refetch()}>Refresh</button></div>
          <div className="mt-4 max-h-80 overflow-auto divide-y divide-[var(--border)]">
            {research.reports.data?.map(report => <div key={report.name} className="flex items-center gap-3 py-3">
              <button className="min-w-0 flex-1 truncate text-left text-xs" onClick={() => research.openReport(report.name)}>{report.name}</button>
              <span className="text-xs text-[var(--muted-foreground)]">{Math.ceil(report.bytes / 1024)} KB</span>
              <button aria-label={`Download ${report.name}`} onClick={() => research.download(report.name)}><Download size={15} /></button>
            </div>)}
            {research.reports.isLoading && <p className="text-sm">Loading reports…</p>}
            {research.reports.error && <p role="alert" className="text-sm text-[var(--destructive)]">Reports could not be loaded.</p>}
          </div>
          {research.preview && <pre className="mt-5 max-h-96 overflow-auto rounded-md bg-[var(--background)] p-4 text-xs">{research.preview}</pre>}
        </section>
      </div>
    </div>
  );
}
