'use client';


import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

import { TrendingUp, BarChart3, Shield } from 'lucide-react';

import type { useTradesPageState } from "./useTradesPageState";
import { TradesPageSection2 } from "./TradesPageSection2";
type Context = ReturnType<typeof useTradesPageState>;
export function TradesPageSection3({context}: {context: Context}) {
const { trades, riskStatus, getRiskBg } = context;
return (<div className="px-6 pb-6">
          {/* Risk Status */}
          {riskStatus && (
            <Card className={`terminal-card border mt-6 ${getRiskBg(riskStatus.risk_level)}`}>
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <Shield className="w-5 h-5" />
                  Risk Status
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="text-center p-3 bg-[var(--card)]/50 rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Daily Loss</div>
                    <div className={`text-lg font-bold ${(riskStatus.daily_loss || 0) < 0 ? 'text-[var(--terminal-red)]' : riskStatus.daily_loss >= riskStatus.daily_loss_limit ? 'text-[var(--terminal-red)]' : 'text-[var(--terminal-green)]'}`}>
                      ${riskStatus.daily_loss?.toFixed(2)}
                    </div>
                    <div className="text-xs text-[var(--terminal-gray-500)]">Limit: ${riskStatus.daily_loss_limit}</div>
                  </div>
                  <div className="text-center p-3 bg-[var(--card)]/50 rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Open Positions</div>
                    <div className="text-lg font-bold text-[var(--terminal-light-blue)]">{riskStatus.total_open_positions}</div>
                  </div>
                  <div className="text-center p-3 bg-[var(--card)]/50 rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Margin Used</div>
                    <div className="text-lg font-bold text-[var(--terminal-orange)]">${riskStatus.total_margin_used?.toFixed(2)}</div>
                  </div>
                  <div className="text-center p-3 bg-[var(--card)]/50 rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Account Equity</div>
                    <div className="text-lg font-bold text-[var(--terminal-gray-900)]">${riskStatus.account_equity?.toFixed(2)}</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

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
