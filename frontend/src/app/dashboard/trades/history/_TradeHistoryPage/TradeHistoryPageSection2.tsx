'use client';


import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

import { Eye } from 'lucide-react';

import type { useTradeHistoryPageState } from "./useTradeHistoryPageState";

type Context = ReturnType<typeof useTradeHistoryPageState>;
export function TradeHistoryPageSection2({context}: {context: Context}) {
const { setSelectedTrade, formatDuration, formatDateShort, trades } = context;
return (<table className="w-full">
                  <thead>
                    <tr className="border-b border-[var(--terminal-gray-200)]">
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Ticket</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Symbol</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Type</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Volume</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Open Price</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Close Price</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Entry Time</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Exit Time</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Duration</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">P&L</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Source</th>
                      <th className="text-left py-3 px-2 text-[var(--terminal-gray-600)] font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trades.map((trade) => (
                      <tr key={trade.id} className="border-b border-[var(--terminal-gray-200)] hover:bg-[var(--terminal-gray-50)]">
                        <td className="py-3 px-2 text-[var(--terminal-gray-900)] font-mono text-sm">{trade.ticket}</td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-900)] font-medium">{trade.symbol}</td>
                        <td className="py-3 px-2">
                          <Badge className={trade.trade_type === 'buy' ? 'bg-[var(--terminal-green)]/10 text-[var(--terminal-green)] border border-[var(--terminal-green)]/20' : 'bg-[var(--terminal-red)]/10 text-[var(--terminal-red)] border border-[var(--terminal-red)]/20'}>
                            {trade.trade_type.toUpperCase()}
                          </Badge>
                        </td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-700)]">{trade.volume}</td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-700)] font-mono text-sm">
                          {trade.open_price && trade.open_price > 0 ? trade.open_price.toFixed(5) : 'N/A'}
                        </td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-700)] font-mono text-sm">
                          {trade.close_price ? trade.close_price.toFixed(5) : 'N/A'}
                        </td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-700)] text-xs">
                          {trade.open_time ? formatDateShort(trade.open_time) : 'N/A'}
                        </td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-700)] text-xs">
                          {trade.close_time ? formatDateShort(trade.close_time) : 'N/A'}
                        </td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-700)] text-sm">{trade.duration ? formatDuration(trade.duration) : 'N/A'}</td>
                        <td className="py-3 px-2">
                          <span className={trade.profit >= 0 ? 'text-[var(--terminal-green)] font-semibold' : 'text-[var(--terminal-red)] font-semibold'}>
                            {trade.profit >= 0 ? '+' : ''}${trade.profit.toFixed(2)}
                          </span>
                        </td>
                        <td className="py-3 px-2 text-[var(--terminal-gray-600)] text-xs truncate max-w-[160px]" title={trade.execution_source}>
                          {trade.execution_source}
                        </td>
                        <td className="py-3 px-2">
                          <Button
                            onClick={() => setSelectedTrade(trade)}
                            size="sm"
                            variant="terminal-secondary"
                          >
                            <Eye className="w-3 h-3" />
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>);
}
