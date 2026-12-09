'use client';

import { Suspense } from 'react';
import { Activity } from 'lucide-react';

import { useBacktests } from './useBacktests';
import { BacktestLabSection1 } from './_BacktestLab/BacktestLabSection1';
import { BacktestLabSection2 } from './_BacktestLab/BacktestLabSection2';
import { BacktestLabSection3 } from './_BacktestLab/BacktestLabSection3';
import { BacktestLabSection4 } from './_BacktestLab/BacktestLabSection4';

export default function BacktestsPage() {
  // useSearchParams needs a Suspense boundary so the page can still be
  // prerendered; the lab itself reads ?run=<id> from the URL.
  return (
    <Suspense fallback={<BacktestLabFallback />}>
      <BacktestLab />
    </Suspense>
  );
}

function BacktestLabFallback() {
  return (
    <div className="w-full h-full overflow-x-hidden">
      <div className="border-b border-[var(--terminal-gray-200)] bg-[var(--card)] px-6 py-4">
        <h1 className="flex items-center gap-3 text-3xl font-bold text-[var(--terminal-gray-900)]">
          <Activity className="h-8 w-8 text-[var(--terminal-orange)]" />
          Backtest Lab
        </h1>
      </div>
      <div className="px-6 py-4 text-sm text-[var(--text-secondary)]">Loading stored runs…</div>
    </div>
  );
}

function BacktestLab() {
  const context = useBacktests();
  const run = context.detail.data;

  return (
    <div className="w-full h-full overflow-x-hidden">
      <div className="border-b border-[var(--terminal-gray-200)] bg-[var(--card)] px-6 py-4">
        <h1 className="flex items-center gap-3 text-3xl font-bold text-[var(--terminal-gray-900)]">
          <Activity className="h-8 w-8 text-[var(--terminal-orange)]" />
          Backtest Lab
        </h1>
        <p className="mt-1 text-[var(--terminal-gray-600)]">
          Every number below comes from a real simulation run stored on disk — open a past run or
          launch a new one against the local bid/ask history.
        </p>
      </div>

      <div className="space-y-4 px-6 pb-8 pt-4">
        <BacktestLabSection1 context={context} />
        {run ? (
          <>
            <BacktestLabSection2 context={context} />
            <BacktestLabSection3 context={context} />
            <BacktestLabSection4 context={context} />
          </>
        ) : (
          <div className="terminal-card border border-dashed border-[var(--border-subtle)] p-10 text-center text-sm text-[var(--text-secondary)]">
            No run selected. Choose a stored backtest in the dropdown above, or fill the form and
            press <span className="font-medium">Run backtest</span>.
          </div>
        )}
      </div>
    </div>
  );
}
