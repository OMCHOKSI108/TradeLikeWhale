'use client';

export function BacktestsTradesCsv({
  csvText,
  loading,
}: {
  csvText?: string;
  loading: boolean;
}) {
  return (
    <div className="mt-3">
      <p className="mb-2 text-xs text-[var(--muted-foreground)]">
        Verbatim <code>trades.csv</code> for this run — every column and every row.
      </p>
      <pre className="max-h-[70vh] overflow-auto rounded-md bg-[#101418] p-4 text-[11px] leading-5 text-[#d6deeb]">
        {loading ? 'Loading CSV…' : (csvText ?? 'No trades CSV stored for this run.')}
      </pre>
    </div>
  );
}
