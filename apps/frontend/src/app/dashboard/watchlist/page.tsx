'use client';

import { motion } from 'framer-motion';
import { Eye, RefreshCw } from 'lucide-react';
import ConnectionStatus from '@/components/ConnectionStatus';
import { Button } from '@/components/ui/button';
import { useWatchlistPageState } from './_WatchlistPage/useWatchlistPageState';
import { WatchlistSearchBar } from './_WatchlistPage/WatchlistSearchBar';
import { WatchlistTable } from './_WatchlistPage/WatchlistTable';

export default function WatchlistPage() {
  const context = useWatchlistPageState();
  const { watchlistQuery, actionError, data, source, setSource } = context;

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
      <div className="bg-[var(--card)] border-b border-[var(--terminal-gray-200)] px-6 py-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
              <Eye className="w-7 h-7 text-[var(--terminal-orange)]" />
              Watchlist
            </h1>
            <p className="text-[var(--terminal-gray-600)] mt-1">
              Live {source.toUpperCase()} prices, current-day change, and symbol discovery
            </p>
          </div>
          <div className="flex items-center gap-3">
            <ConnectionStatus source={source} />
            <Button
              type="button"
              variant="terminal-secondary"
              onClick={() => watchlistQuery.refetch()}
              disabled={watchlistQuery.isFetching}
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${watchlistQuery.isFetching ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <WatchlistSearchBar context={context} />
          <label className="flex items-center gap-2 text-xs text-[var(--text-secondary)]">
            Data source
            <select
              aria-label="Watchlist data source"
              value={source}
              onChange={(event) => setSource(event.target.value as 'mt5' | 'delta')}
              className="h-10 border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 text-sm text-[var(--text-primary)]"
            >
              <option value="mt5">MT5</option>
              <option value="delta">Delta</option>
            </select>
          </label>
          {data?.updated_at && (
            <p className="text-xs text-[var(--text-secondary)] numeric">
              Updated {new Date(data.updated_at).toLocaleTimeString()} ({data.mode?.toUpperCase() ?? 'MT5'})
            </p>
          )}
        </div>

        {actionError && (
          <div role="alert" className="border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {actionError}
          </div>
        )}

        <WatchlistTable context={context} />
      </div>
    </motion.div>
  );
}
