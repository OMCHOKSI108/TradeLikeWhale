'use client';


import { Badge } from '@/components/ui/badge';

import { Label } from '@/components/ui/label';

import type { useTradeHistoryPageState } from "./useTradeHistoryPageState";
import { TradeHistoryPageSection4 } from "./TradeHistoryPageSection4";
type Context = ReturnType<typeof useTradeHistoryPageState>;
export function TradeHistoryPageSection5({context}: {context: Context}) {
const { selectedTrade } = context;
if (!selectedTrade) return null;
return (<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-3">
                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Ticket</Label>
                    <div className="text-[var(--terminal-gray-900)] font-mono">{selectedTrade.ticket}</div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Symbol</Label>
                    <div className="text-[var(--terminal-gray-900)] font-semibold">{selectedTrade.symbol}</div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Type</Label>
                    <Badge className={selectedTrade.trade_type === 'buy' ? 'bg-[var(--terminal-green)]/10 text-[var(--terminal-green)] border border-[var(--terminal-green)]/20' : 'bg-[var(--terminal-red)]/10 text-[var(--terminal-red)] border border-[var(--terminal-red)]/20'}>
                      {selectedTrade.trade_type.toUpperCase()}
                    </Badge>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Volume</Label>
                    <div className="text-[var(--terminal-gray-900)]">{selectedTrade.volume}</div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Open Price</Label>
                    <div className="text-[var(--terminal-gray-900)] font-mono">
                      {selectedTrade.open_price && selectedTrade.open_price > 0 ? selectedTrade.open_price.toFixed(5) : 'N/A'}
                    </div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Close Price</Label>
                    <div className="text-[var(--terminal-gray-900)] font-mono">
                      {selectedTrade.close_price ? selectedTrade.close_price.toFixed(5) : 'Still Open'}
                    </div>
                  </div>
                </div>

                <div className="space-y-3">
                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Gross P&L</Label>
                    <div className={`text-lg font-bold ${selectedTrade.profit >= 0 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
                      {selectedTrade.profit >= 0 ? '+' : ''}${selectedTrade.profit.toFixed(2)}
                    </div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Commission</Label>
                    <div className="text-[var(--terminal-gray-900)]">${(selectedTrade.commission || 0).toFixed(2)}</div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Swap</Label>
                    <div className="text-[var(--terminal-gray-900)]">${(selectedTrade.swap || 0).toFixed(2)}</div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Net P&L</Label>
                    {(() => {
                      const net = selectedTrade.profit + (selectedTrade.commission || 0) + (selectedTrade.swap || 0);
                      return (
                        <div className={`text-lg font-bold ${net >= 0 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
                          {net >= 0 ? '+' : ''}${net.toFixed(2)}
                        </div>
                      );
                    })()}
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Stop Loss</Label>
                    <div className="text-[var(--terminal-gray-900)] font-mono">
                      {selectedTrade.sl && selectedTrade.sl > 0 ? selectedTrade.sl.toFixed(5) : 'Not Set'}
                    </div>
                  </div>

                  <div>
                    <Label className="text-[var(--terminal-gray-600)]">Take Profit</Label>
                    <div className="text-[var(--terminal-gray-900)] font-mono">
                      {selectedTrade.tp && selectedTrade.tp > 0 ? selectedTrade.tp.toFixed(5) : 'Not Set'}
                    </div>
                  </div>
                </div>

                <TradeHistoryPageSection4 context={context} />
              </div>);
}
