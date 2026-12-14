'use client';

export function BacktestsViewToggle({
  showCsv,
  onToggle,
}: {
  showCsv: boolean;
  onToggle: () => void;
}) {
  return (
    <div className="flex overflow-hidden rounded border border-[var(--border-subtle)] text-xs">
      <button
        type="button"
        onClick={() => showCsv && onToggle()}
        className={`px-2 py-1 ${showCsv ? '' : 'bg-[var(--muted)] font-semibold'}`}
      >
        Table
      </button>
      <button
        type="button"
        onClick={() => !showCsv && onToggle()}
        className={`border-l border-[var(--border-subtle)] px-2 py-1 ${
          showCsv ? 'bg-[var(--muted)] font-semibold' : ''
        }`}
      >
        Full CSV
      </button>
    </div>
  );
}
