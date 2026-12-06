'use client';


import { Badge } from '@/components/ui/badge';

import { Label } from '@/components/ui/label';

import { Clock } from 'lucide-react';

import type { useTradeHistoryPageState } from "./useTradeHistoryPageState";

type Context = ReturnType<typeof useTradeHistoryPageState>;
export function TradeHistoryPageSection4({context}: {context: Context}) {
const { selectedTrade, formatDuration, formatDate } = context;
if (!selectedTrade) return null;
return (<div className="col-span-1 md:col-span-2 space-y-3">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div>
                      <Label className="text-[var(--terminal-gray-600)]">Entry Time</Label>
                      <div className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                        <Clock className="w-4 h-4" />
                        {selectedTrade.open_time ? formatDate(selectedTrade.open_time) : 'N/A'}
                      </div>
                    </div>

                    <div>
                      <Label className="text-[var(--terminal-gray-600)]">Exit Time</Label>
                      <div className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                        <Clock className="w-4 h-4" />
                        {selectedTrade.close_time ? formatDate(selectedTrade.close_time) : 'Still Open'}
                      </div>
                    </div>

                    <div>
                      <Label className="text-[var(--terminal-gray-600)]">Duration</Label>
                      <div className="text-[var(--terminal-gray-900)]">{formatDuration(selectedTrade.duration || 0)}</div>
                    </div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Strategy</Label>
                    <div className="text-[var(--terminal-gray-900)] bg-[var(--terminal-gray-50)] p-2 rounded border border-[var(--terminal-gray-200)]">
                      {selectedTrade.strategy || 'Unknown'}
                    </div>
                  </div>

                  {selectedTrade.comment && (
                    <div>
                      <Label className="text-[var(--terminal-gray-600)]">Comment</Label>
                      <div className="text-[var(--terminal-gray-900)] bg-[var(--terminal-gray-50)] p-3 rounded border border-[var(--terminal-gray-200)]">
                        {selectedTrade.comment}
                      </div>
                    </div>
                  )}

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Status</Label>
                    <Badge className={
                      selectedTrade.status === 'open' ? 'bg-[var(--terminal-light-blue)]/10 text-[var(--terminal-light-blue)] border border-[var(--terminal-light-blue)]/20' :
                      selectedTrade.status === 'closed' ? 'bg-[var(--terminal-green)]/10 text-[var(--terminal-green)] border border-[var(--terminal-green)]/20' :
                      'bg-[var(--terminal-gray-100)] text-[var(--terminal-gray-700)] border border-[var(--terminal-gray-200)]'
                    }>
                      {selectedTrade.status.toUpperCase()}
                    </Badge>
                  </div>
                </div>);
}
