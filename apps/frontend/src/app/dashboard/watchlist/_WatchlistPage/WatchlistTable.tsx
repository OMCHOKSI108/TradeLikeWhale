'use client';

import { Trash2, TrendingDown, TrendingUp } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { SymbolIcon, classifySymbol } from '@/components/SymbolIcon';
import {
  changeToneClass,
  formatQuotePrice,
  formatSignedChange,
  formatSignedPercent,
} from '@/lib/watchlistFormat';
import type { useWatchlistPageState } from './useWatchlistPageState';

type Context = ReturnType<typeof useWatchlistPageState>;

export function WatchlistTable({ context }: { context: Context }) {
  const { items, data, removeMutation, handleRemove, watchlistQuery } = context;
  const sourceLabel = (data?.source ?? 'mt5').toUpperCase();

  return (
    <Card className="terminal-card">
      <CardHeader className="border-b border-[var(--border-subtle)] flex flex-row items-center justify-between gap-4">
        <div>
          <CardTitle className="text-base font-semibold">Live {sourceLabel} Watchlist</CardTitle>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            Current-day performance vs previous daily close from {sourceLabel} feed
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <Badge variant="outline" className="numeric">
            {items.length} / 30 symbols
          </Badge>
          {data?.stale && (
            <Badge className="bg-[var(--trade-warn)] text-white border-0">
              Stale / Worker Offline
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="p-0">
        {data?.error && (
          <div role="alert" className="px-4 py-2.5 text-xs border-b border-red-200 bg-red-50 text-red-700">
            {sourceLabel} quote feed notice: {data.error}
          </div>
        )}
        {watchlistQuery.isLoading ? (
          <div className="p-6 text-sm text-[var(--text-secondary)]">Loading live {sourceLabel} quotes...</div>
        ) : items.length === 0 ? (
          <div className="p-8 text-center text-sm text-[var(--text-secondary)]">
            No matching symbols in your Watchlist. Use the search bar above to add {sourceLabel} symbols.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]">
                  <th className="py-3 px-4">Symbol</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4 text-right">Bid</th>
                  <th className="py-3 px-4 text-right">Ask</th>
                  <th className="py-3 px-4 text-right">Spread</th>
                  <th className="py-3 px-4 text-right">Day Change</th>
                  <th className="py-3 px-4 text-right">Day %</th>
                  <th className="py-3 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {items.map((item) => {
                  const displaySymbol = item.broker_symbol || item.symbol;
                  const marketOpen = item.available && item.market_open !== false;
                  const { category } = classifySymbol(displaySymbol);
                  const digits = item.digits ?? 5;
                  const tone = changeToneClass(item.change);
                  const positive = (item.change ?? 0) > 0;
                  const negative = (item.change ?? 0) < 0;

                  return (
                    <tr
                      key={item.symbol}
                      className={marketOpen ? 'hover:bg-[var(--bg-hover)]' : 'bg-[var(--terminal-gray-100)] text-[var(--terminal-gray-500)]'}
                    >
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-3">
                          <SymbolIcon symbol={displaySymbol} size={30} />
                          <div>
                            <div className="font-semibold text-sm text-[var(--text-primary)]">{displaySymbol}</div>
                            {!marketOpen && item.available && (
                              <div className="text-[11px] font-semibold text-[var(--terminal-gray-500)]">Market closed</div>
                            )}
                            {item.description && item.description !== displaySymbol && (
                              <div className="text-[11px] text-[var(--text-secondary)] font-sans truncate max-w-[200px]">
                                {item.description}
                              </div>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="py-3 px-4 font-sans text-xs text-[var(--text-secondary)]">
                        <Badge variant="outline">{category}</Badge>
                      </td>
                      <td className="py-3 px-4 text-right text-sm font-semibold">
                        {item.available ? formatQuotePrice(item.bid, digits) : 'Unavailable'}
                      </td>
                      <td className="py-3 px-4 text-right text-sm text-[var(--text-secondary)]">
                        {item.available ? formatQuotePrice(item.ask, digits) : '—'}
                      </td>
                      <td className="py-3 px-4 text-right text-xs text-[var(--text-secondary)]">
                        {item.available ? formatQuotePrice(item.spread, digits) : '—'}
                      </td>
                      <td className={`py-3 px-4 text-right text-sm font-semibold ${tone}`}>
                        <span className="inline-flex items-center justify-end gap-1">
                          {positive && <TrendingUp className="w-3.5 h-3.5" />}
                          {negative && <TrendingDown className="w-3.5 h-3.5" />}
                          {item.available ? formatSignedChange(item.change, digits) : '—'}
                        </span>
                      </td>
                      <td className={`py-3 px-4 text-right text-sm font-semibold ${tone}`}>
                        {item.available ? formatSignedPercent(item.change_percent) : '—'}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <Button
                          type="button"
                          size="sm"
                          variant="terminal-secondary"
                          aria-label={`Remove ${item.symbol} from watchlist`}
                          disabled={removeMutation.isPending}
                          onClick={() => handleRemove(item.symbol)}
                          className="h-7 px-2"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
