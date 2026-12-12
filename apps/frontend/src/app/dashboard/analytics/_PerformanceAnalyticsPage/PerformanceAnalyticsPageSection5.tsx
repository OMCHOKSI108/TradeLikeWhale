'use client';


import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

import { Badge } from '@/components/ui/badge';

import { PieChart } from 'lucide-react';

import { COLORS } from "./definitions";
import type { usePerformanceAnalyticsPageState } from "./usePerformanceAnalyticsPageState";

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;
export function PerformanceAnalyticsPageSection5({context}: {context: Context}) {
const { formatCurrency, formatPercentage, getPerformanceColor, symbol_breakdown } = context;
return (<Card className="glass-card border-0 lg:col-span-2">
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <PieChart className="w-5 h-5" />
                  Performance by Symbol
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-[var(--border)]">
                        <th className="text-left py-2 text-[var(--muted-foreground)] font-medium">Symbol</th>
                        <th className="text-left py-2 text-[var(--muted-foreground)] font-medium">Trades</th>
                        <th className="text-left py-2 text-[var(--muted-foreground)] font-medium">Profit</th>
                        <th className="text-left py-2 text-[var(--muted-foreground)] font-medium">Win Rate</th>
                        <th className="text-left py-2 text-[var(--muted-foreground)] font-medium">PF</th>
                        <th className="text-left py-2 text-[var(--muted-foreground)] font-medium">Performance</th>
                      </tr>
                    </thead>
                    <tbody>
                      {symbol_breakdown.map((item, index) => (
                        <tr key={item.symbol} className="border-b border-[var(--border)]">
                          <td className="py-2 font-medium text-[var(--terminal-gray-900)]">{item.symbol}</td>
                          <td className="py-2 text-[var(--terminal-gray-700)]">{item.trades}</td>
                          <td className={`py-2 font-semibold ${getPerformanceColor(item.profit)}`}>
                            {formatCurrency(item.profit)}
                          </td>
                          <td className={`py-2 ${getPerformanceColor(item.win_rate - 50, true)}`}>
                            {formatPercentage(item.win_rate)}
                          </td>
                          <td className="py-2 text-[var(--terminal-gray-700)]">
                            {item.profit_factor === null || item.profit_factor === undefined ? 'N/A' : item.profit_factor.toFixed(2)}
                          </td>
                          <td className="py-2">
                            <div className="flex items-center">
                              <div className={`w-2 h-2 rounded-full mr-2`} style={{ backgroundColor: COLORS[index % COLORS.length] }}></div>
                              <Badge className={
                                item.profit > 0 ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                              }>
                                {item.profit > 0 ? 'Profitable' : 'Loss'}
                              </Badge>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>);
}
