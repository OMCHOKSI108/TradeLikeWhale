'use client';

import type { BacktestManifest } from '../definitions';
import { money, tone } from '../format';

export function BacktestsRunsList({
  runs,
  activeId,
  loading,
  onSelect,
}: {
  runs: BacktestManifest[];
  activeId: string;
  loading: boolean;
  onSelect: (id: string) => void;
}) {
  return (
    <section className="terminal-card p-4">
      <div className="flex items-center justify-between gap-3">
        <h2 className="font-medium">Stored runs</h2>
        <span className="text-xs text-[var(--muted-foreground)]">{runs.length}</span>
      </div>
      <div className="mt-3 max-h-[72vh] divide-y divide-[var(--border)] overflow-y-auto">
        {runs.map(run => {
          const selected = run.id === activeId;
          return (
            <button
              key={run.id}
              type="button"
              onClick={() => onSelect(run.id)}
              className={`block w-full px-2 py-3 text-left transition ${
                selected ? 'bg-[var(--muted)]' : 'hover:bg-[var(--terminal-gray-50)]'
              }`}
            >
              <span className="flex items-center justify-between gap-2">
                <span className="truncate text-sm font-medium">{run.strategy}</span>
                <span className={`numeric text-xs font-semibold ${tone(run.metrics?.net_profit)}`}>
                  {money(run.metrics?.net_profit)}
                </span>
              </span>
              <span className="mt-1 flex flex-wrap items-center gap-2 text-xs text-[var(--muted-foreground)]">
                <span>
                  {run.symbol} · {run.timeframe}
                </span>
                {run.fee_regime?.label && (
                  <span className="rounded bg-[var(--terminal-gray-100)] px-1.5 py-0.5 uppercase tracking-wide">
                    {run.fee_regime.profile}
                  </span>
                )}
                {run.engine === 'simple' && (
                  <span className="rounded bg-[var(--terminal-light-blue)]/10 px-1.5 py-0.5 text-[var(--terminal-light-blue)]">
                    simple
                  </span>
                )}
                {run.engine === 'advanced' && (
                  <span className="rounded bg-[var(--terminal-orange)]/15 px-1.5 py-0.5 text-[var(--terminal-orange)]">
                    advanced
                  </span>
                )}
              </span>
            </button>
          );
        })}
        {!loading && runs.length === 0 && (
          <p className="py-3 text-sm text-[var(--muted-foreground)]">
            No stored runs yet. Run a backtest from a strategy card.
          </p>
        )}
        {loading && <p className="py-3 text-sm text-[var(--muted-foreground)]">Loading runs…</p>}
      </div>
    </section>
  );
}
