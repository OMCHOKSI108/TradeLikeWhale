'use client';

export interface BacktestFilters {
  strategy: string;
  symbol: string;
  timeframe: string;
  engine: string;
  start: string;
  end: string;
}

interface BacktestsFiltersProps {
  filters: BacktestFilters;
  options: {
    strategies: string[];
    symbols: string[];
    timeframes: string[];
  };
  onChange: (key: keyof BacktestFilters, value: string) => void;
  onClear: () => void;
}

function SelectFilter({
  label,
  value,
  values,
  onChange,
}: {
  label: string;
  value: string;
  values: string[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="flex min-w-32 flex-1 flex-col gap-1 text-xs text-[var(--text-secondary)]">
      {label}
      <select
        value={value}
        onChange={event => onChange(event.target.value)}
        className="rounded border border-[var(--border-subtle)] bg-[var(--card)] px-2 py-2 text-sm text-[var(--foreground)]"
      >
        <option value="">All</option>
        {values.map(option => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
}

export function BacktestsFilters({
  filters,
  options,
  onChange,
  onClear,
}: BacktestsFiltersProps) {
  return (
    <section className="terminal-card p-4" aria-label="Backtest filters">
      <div className="flex flex-wrap items-end gap-3">
        <SelectFilter
          label="Strategy"
          value={filters.strategy}
          values={options.strategies}
          onChange={value => onChange('strategy', value)}
        />
        <SelectFilter
          label="Symbol"
          value={filters.symbol}
          values={options.symbols}
          onChange={value => onChange('symbol', value)}
        />
        <SelectFilter
          label="Timeframe"
          value={filters.timeframe}
          values={options.timeframes}
          onChange={value => onChange('timeframe', value)}
        />
        <SelectFilter
          label="Execution engine"
          value={filters.engine}
          values={['mt5', 'delta', 'simple', 'advanced']}
          onChange={value => onChange('engine', value)}
        />
        <label className="flex min-w-32 flex-1 flex-col gap-1 text-xs text-[var(--text-secondary)]">
          From
          <input
            type="date"
            value={filters.start}
            onChange={event => onChange('start', event.target.value)}
            className="rounded border border-[var(--border-subtle)] bg-[var(--card)] px-2 py-2 text-sm text-[var(--foreground)]"
          />
        </label>
        <label className="flex min-w-32 flex-1 flex-col gap-1 text-xs text-[var(--text-secondary)]">
          To
          <input
            type="date"
            value={filters.end}
            onChange={event => onChange('end', event.target.value)}
            className="rounded border border-[var(--border-subtle)] bg-[var(--card)] px-2 py-2 text-sm text-[var(--foreground)]"
          />
        </label>
        <button
          type="button"
          onClick={onClear}
          className="rounded border border-[var(--border-subtle)] px-3 py-2 text-xs hover:bg-[var(--muted)]"
        >
          Clear
        </button>
      </div>
    </section>
  );
}
