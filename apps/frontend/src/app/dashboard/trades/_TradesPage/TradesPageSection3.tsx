'use client';


import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

import { TrendingUp, BarChart3 } from 'lucide-react';

import type { useTradesPageState } from "./useTradesPageState";
import { TradesPageSection2 } from "./TradesPageSection2";
type Context = ReturnType<typeof useTradesPageState>;
export function TradesPageSection3({context}: {context: Context}) {
const { trades } = context;
return (<div className="px-6 pb-6">
          {/* Trades Table */}
          <Card className="terminal-card mt-6">
            <CardHeader>
              <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                <TrendingUp className="w-5 h-5" />
                Active Positions ({trades.length})
              </CardTitle>
            </CardHeader>
            <CardContent>
              {trades.length === 0 ? (
                <div className="text-center py-8">
                  <BarChart3 className="w-16 h-16 text-[var(--terminal-gray-500)] mx-auto mb-4" />
                  <p className="text-[var(--terminal-gray-600)]">No active positions</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-[var(--terminal-gray-200)]">
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Symbol</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Type</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Time (IST)</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Volume</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Price</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">SL</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">TP</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Profit</th>
                        <th className="text-left py-3 px-4 text-[var(--terminal-gray-600)] font-medium">Actions</th>
                      </tr>
                    </thead>
                    <TradesPageSection2 context={context} />
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>);
}
