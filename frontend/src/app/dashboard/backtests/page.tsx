'use client';

import { Suspense } from 'react';
import { FlaskConical } from 'lucide-react';

import CenteredLoader from '@/components/CenteredLoader';
import { BacktestsBreakdownCards } from './_BacktestsPage/BacktestsBreakdownCards';
import { BacktestsEquityChart } from './_BacktestsPage/BacktestsEquityChart';
import { BacktestsFilters } from './_BacktestsPage/BacktestsFilters';
import { BacktestsRunsList } from './_BacktestsPage/BacktestsRunsList';
import { BacktestsSummary } from './_BacktestsPage/BacktestsSummary';
import { BacktestsTradesTable } from './_BacktestsPage/BacktestsTradesTable';
import { useBacktestsPageState } from './_BacktestsPage/useBacktestsPageState';

function BacktestsContent() {
  const state = useBacktestsPageState();
  const { runs, catalog, stored, active, activeId, detail, report } = state;

  if (runs.isLoading) return <CenteredLoader label="Loading backtests…" />;

  return (
    <div className="w-full max-w-none space-y-6 overflow-x-auto p-4 sm:p-8">
      <div>
        <p className="text-xs tracking-widest text-[var(--primary)]">BACKTESTS</p>
        <h1 className="mt-2 flex items-center gap-2 text-2xl font-semibold">
          <FlaskConical className="h-6 w-6" /> Stored runs &amp; trades
        </h1>
        <p className="mt-2 max-w-3xl text-sm text-[var(--muted-foreground)]">
          Browse reproducible simulations, their equity curve, every trade and the Markdown
          report. Simple runs appear once per fee regime.
        </p>
      </div>

      <BacktestsFilters
        filters={state.filters}
        options={{
          strategies: [...new Set((catalog.data ?? []).map(run => run.strategy))].sort(),
          symbols: [...new Set((catalog.data ?? []).map(run => run.symbol))].sort(),
          timeframes: [...new Set((catalog.data ?? []).map(run => run.timeframe))].sort(),
        }}
        onChange={state.setFilter}
        onClear={state.clearFilters}
      />

      {runs.isError && (
        <p className="terminal-card p-4 text-sm text-[var(--terminal-red)]">
          Could not load stored runs. Sign in again or check the API.
        </p>
      )}

      <div className="grid gap-6 xl:grid-cols-1">
        <BacktestsRunsList
          runs={stored}
          activeId={activeId}
          loading={runs.isLoading}
          onSelect={state.select}
        />

        <div className="min-w-0 space-y-6">
          {active ? (
            <>
              <BacktestsSummary
                active={active}
                summary={detail.data?.summary}
                reportText={typeof report.data === 'string' ? report.data : undefined}
                reportLoading={report.isLoading}
                onDownload={state.download}
              />
              <BacktestsEquityChart points={detail.data?.equity ?? []} />
              <BacktestsBreakdownCards
                summary={detail.data?.summary}
                trades={detail.data?.trades ?? []}
                onExportMonth={month =>
                  state.download('trades.csv', { start: `${month}-01`, end: `${month}-31` })
                }
              />
              <BacktestsTradesTable
                trades={state.pageTrades}
                page={state.currentPage}
                pageCount={state.pageCount}
                pageSize={state.pageSize}
                sortKey={state.sortKey}
                sortDir={state.sortDir}
                onSort={state.toggleSort}
                onPage={state.setTradePage}
                onPageSize={state.changePageSize}
                showCsv={state.showCsv}
                csvText={state.csv.data}
                csvLoading={state.csv.isLoading}
                onToggleCsv={() => state.setShowCsv(value => !value)}
              />
            </>
          ) : (
            <section className="terminal-card p-6 text-sm text-[var(--muted-foreground)]">
              Select a stored run to inspect its metrics, equity and trades.
            </section>
          )}
        </div>
      </div>
    </div>
  );
}

export default function BacktestsPage() {
  return (
    <Suspense fallback={<CenteredLoader label="Loading backtests…" />}>
      <BacktestsContent />
    </Suspense>
  );
}
