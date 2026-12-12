'use client';

import { Button } from '@/components/ui/button';
import type { BacktestTrade } from '../definitions';
import { formatTimeShort, money, number, tone } from '../format';
import { BacktestsTradesCsv } from './BacktestsTradesCsv';
import { BacktestsViewToggle } from './BacktestsViewToggle';
import type { TradeSort } from './useBacktestsPageState';

const COLUMNS: Array<{ label: string; sort?: TradeSort; numeric?: boolean }> = [
  { label: '#' },
  { label: 'Side' },
  { label: 'Entry time', sort: 'entry_time' },
  { label: 'Exit time' },
  { label: 'Qty', numeric: true },
  { label: 'Entry', numeric: true },
  { label: 'Exit', numeric: true },
  { label: 'Gross', numeric: true },
  { label: 'Costs', numeric: true },
  { label: 'Net', sort: 'net_pnl', numeric: true },
  { label: 'Points', numeric: true },
  { label: 'Balance', sort: 'balance_after', numeric: true },
  { label: 'Reason' },
  { label: 'Bars', sort: 'bars_held', numeric: true },
];

export function BacktestsTradesTable({
  trades,
  page,
  pageCount,
  pageSize,
  sortKey,
  sortDir,
  onSort,
  onPage,
  onPageSize,
  showCsv,
  csvText,
  csvLoading,
  onToggleCsv,
}: {
  trades: BacktestTrade[];
  page: number;
  pageCount: number;
  pageSize: number;
  sortKey: TradeSort;
  sortDir: 'asc' | 'desc';
  onSort: (key: TradeSort) => void;
  onPage: (page: number) => void;
  onPageSize: (size: number) => void;
  showCsv: boolean;
  csvText?: string;
  csvLoading: boolean;
  onToggleCsv: () => void;
}) {
  return (
    <section className="terminal-card min-w-0 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-medium">Trades</h2>
        <div className="flex items-center gap-2 text-xs text-[var(--muted-foreground)]">
          <BacktestsViewToggle showCsv={showCsv} onToggle={onToggleCsv} />
          {!showCsv && (
            <>
              <span>{trades.length} rows</span>
              <select
                value={pageSize}
                onChange={event => onPageSize(Number(event.target.value))}
                className="rounded border border-[var(--border-subtle)] bg-[var(--card)] px-2 py-1 text-xs"
                aria-label="Rows per page"
              >
                {[25, 50, 100, 250].map(size => (
                  <option key={size} value={size}>
                    {size} / page
                  </option>
                ))}
              </select>
            </>
          )}
        </div>
      </div>

      {showCsv ? (
        <BacktestsTradesCsv csvText={csvText} loading={csvLoading} />
      ) : (
        <>
          <div className="mt-3 max-h-[70vh] overflow-auto border border-[var(--border-subtle)]">
            <table className="min-w-[1800px] w-full text-left text-xs">
              <thead className="sticky top-0 bg-[var(--bg-canvas)] text-[var(--text-secondary)]">
                <tr>
                  {COLUMNS.map(column => (
                    <th
                      key={column.label}
                      className={`whitespace-nowrap p-2 ${column.numeric ? 'text-right' : ''}`}
                    >
                      {column.sort ? (
                        <button
                          type="button"
                          onClick={() => onSort(column.sort as TradeSort)}
                          className="inline-flex items-center gap-1 hover:text-[var(--terminal-orange)]"
                        >
                          {column.label}
                          <span>{sortKey === column.sort ? (sortDir === 'asc' ? '▲' : '▼') : '↕'}</span>
                        </button>
                      ) : (
                        column.label
                      )}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {trades.map((trade, index) => (
                  <tr
                    key={trade.id ?? `${trade.entry_time}-${index}`}
                    className="border-t border-[var(--border-subtle)]"
                  >
                    <td className="p-2 text-[var(--muted-foreground)]">{page * pageSize + index + 1}</td>
                    <td
                      className={`p-2 font-medium ${
                        trade.side === 'BUY'
                          ? 'text-[var(--terminal-green)]'
                          : 'text-[var(--terminal-red)]'
                      }`}
                    >
                      {trade.side}
                    </td>
                    <td className="whitespace-nowrap p-2">{formatTimeShort(trade.entry_time)}</td>
                    <td className="whitespace-nowrap p-2">{formatTimeShort(trade.exit_time)}</td>
                    <td className="p-2 text-right">{number(trade.quantity ?? trade.volume, 2)}</td>
                    <td className="p-2 text-right">
                      {number(trade.entry_fill_price ?? trade.entry_price, 5)}
                    </td>
                    <td className="p-2 text-right">
                      {number(trade.exit_fill_price ?? trade.exit_price, 5)}
                    </td>
                    <td className="p-2 text-right">{money(trade.gross_pnl)}</td>
                    <td className="p-2 text-right">{money(trade.costs ?? trade.commission)}</td>
                    <td className={`p-2 text-right font-semibold ${tone(trade.net_pnl)}`}>
                      {money(trade.net_pnl)}
                    </td>
                    <td className={`p-2 text-right ${tone(trade.points)}`}>
                      {number(trade.points, 2)}
                    </td>
                    <td className="p-2 text-right">{money(trade.balance_after)}</td>
                    <td className="p-2">{trade.exit_reason ?? '—'}</td>
                    <td className="p-2 text-right">{number(trade.bars_held, 0)}</td>
                  </tr>
                ))}
                {trades.length === 0 && (
                  <tr>
                    <td
                      colSpan={COLUMNS.length}
                      className="p-4 text-center text-[var(--muted-foreground)]"
                    >
                      No trades stored for this run.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="mt-3 flex items-center justify-between gap-3 text-xs text-[var(--muted-foreground)]">
            <span>
              Page {page + 1} of {pageCount}
            </span>
            <div className="flex gap-2">
              <Button
                variant="terminal-secondary"
                size="sm"
                disabled={page <= 0}
                onClick={() => onPage(page - 1)}
              >
                Previous
              </Button>
              <Button
                variant="terminal-secondary"
                size="sm"
                disabled={page >= pageCount - 1}
                onClick={() => onPage(page + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
