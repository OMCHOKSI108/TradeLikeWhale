'use client';

import Link from 'next/link';
import { ArrowRight, Eye, TrendingDown, TrendingUp } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { SymbolIcon } from '@/components/SymbolIcon';
import { useWatchlist } from '@/hooks/useWatchlist';
import {
  changeToneClass,
  formatQuotePrice,
  formatSignedChange,
  formatSignedPercent,
} from '@/lib/watchlistFormat';

export function WatchlistSummaryCard() {
  const { data, isLoading } = useWatchlist();
  const sourceLabel = (data?.source ?? 'mt5').toUpperCase();
  const items = (data?.items ?? []).slice(0, 6);

  return (
    <Card className="terminal-card mt-6">
      <CardHeader className="border-b border-[var(--border-subtle)] flex flex-row items-center justify-between gap-4 py-4">
        <div className="flex items-center gap-2.5">
          <Eye className="w-5 h-5 text-[var(--terminal-orange)]" />
          <div>
            <CardTitle className="text-base font-semibold">Market Watchlist</CardTitle>
            <p className="text-xs text-[var(--text-secondary)]">Live {sourceLabel} quotes &amp; current-day change</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {data?.stale && (
            <Badge className="bg-[var(--trade-warn)] text-white border-0 text-[10px]">
              Stale
            </Badge>
          )}
          <Link
            href="/dashboard/watchlist"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--text-primary)] hover:underline"
          >
            Search &amp; Manage <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </CardHeader>
      <CardContent className="p-4">
        {isLoading ? (
          <p className="text-xs text-[var(--text-secondary)]">Loading watchlist quotes...</p>
        ) : items.length === 0 ? (
          <p className="text-xs text-[var(--text-secondary)]">
            No pinned symbols yet. <Link href="/dashboard/watchlist" className="underline">Add {sourceLabel} symbols</Link>.
          </p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {items.map((item) => {
              const displaySymbol = item.broker_symbol || item.symbol;
              const digits = item.digits ?? 5;
              const marketOpen = item.available && item.market_open !== false;
              const tone = marketOpen ? changeToneClass(item.change) : 'text-[var(--terminal-gray-500)]';
              const positive = marketOpen && (item.change ?? 0) > 0;
              const negative = marketOpen && (item.change ?? 0) < 0;
              return (
                <div
                  key={item.symbol}
                  className={`flex items-center justify-between gap-3 p-3 border border-[var(--border-subtle)] ${marketOpen ? 'bg-[var(--bg-canvas)]' : 'bg-[var(--terminal-gray-100)]'}`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <SymbolIcon symbol={displaySymbol} size={28} />
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-[var(--text-primary)] truncate numeric">
                        {displaySymbol}
                      </div>
                      {!marketOpen && item.available && (
                        <div className="text-[10px] font-semibold text-[var(--terminal-gray-500)]">Market closed</div>
                      )}
                      <div className="text-xs text-[var(--text-secondary)] numeric">
                        {item.available ? formatQuotePrice(item.bid, digits) : 'Unavailable'}
                      </div>
                    </div>
                  </div>
                  <div className={`text-right numeric ${tone}`}>
                    <div className="text-xs font-semibold inline-flex items-center justify-end gap-1">
                      {positive && <TrendingUp className="w-3 h-3" />}
                      {negative && <TrendingDown className="w-3 h-3" />}
                      {item.available ? formatSignedChange(item.change, digits) : '—'}
                    </div>
                    <div className="text-[11px]">
                      {item.available ? formatSignedPercent(item.change_percent) : '—'}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
