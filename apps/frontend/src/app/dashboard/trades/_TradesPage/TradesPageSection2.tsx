'use client';


import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

import { X, Edit } from 'lucide-react';

import type { useTradesPageState } from "./useTradesPageState";

type Context = ReturnType<typeof useTradesPageState>;
export function TradesPageSection2({context}: {context: Context}) {
const { closeTradeMutation, trades, handleCloseTrade, handleModifyTrade } = context;
return (<tbody>
                      {trades.map((trade) => (
                        <tr key={trade.ticket} className="border-b border-[var(--terminal-gray-100)] hover:bg-[var(--terminal-gray-50)]">
                          <td className="py-3 px-4 text-[var(--terminal-gray-900)] font-medium">{trade.symbol}</td>
                          <td className="py-3 px-4">
                            <Badge className={trade.type === 'buy' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                              {trade.type.toUpperCase()}
                            </Badge>
                          </td>
                          <td className="py-3 px-4 text-[var(--terminal-gray-700)] text-sm">
                            {trade.time
                              ? new Date(trade.time).toLocaleString('en-US', { timeZone: 'Asia/Kolkata' })
                              : '-'}
                          </td>
                          <td className="py-3 px-4 text-[var(--terminal-gray-700)]">{trade.volume}</td>
                          <td className="py-3 px-4 text-[var(--terminal-gray-700)]">{trade.price.toFixed(5)}</td>
                          <td className="py-3 px-4 text-[var(--terminal-gray-700)]">{trade.sl ? trade.sl.toFixed(5) : '-'}</td>
                          <td className="py-3 px-4 text-[var(--terminal-gray-700)]">{trade.tp ? trade.tp.toFixed(5) : '-'}</td>
                          <td className="py-3 px-4">
                            <span className={trade.profit >= 0 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}>
                              ${trade.profit.toFixed(2)}
                            </span>
                          </td>
                          <td className="py-3 px-4">
                            <div className="flex gap-2">
                              <Button
                                variant="terminal-secondary"
                                onClick={() => handleModifyTrade(trade)}
                                className="px-2 py-1"
                              >
                                <Edit className="w-3 h-3" />
                              </Button>
                              <Button
                                variant="terminal-danger"
                                onClick={() => handleCloseTrade(trade.ticket)}
                                disabled={closeTradeMutation.isPending}
                                className="px-2 py-1"
                              >
                                {closeTradeMutation.isPending ? (
                                  <div className="w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                ) : (
                                  <X className="w-3 h-3" />
                                )}
                              </Button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>);
}
