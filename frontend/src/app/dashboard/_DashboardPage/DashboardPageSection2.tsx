'use client';


import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

import { Badge } from '@/components/ui/badge';

import { Target, CheckCircle, Shield, Zap } from 'lucide-react';

import type { useDashboardPageState } from "./useDashboardPageState";

type Context = ReturnType<typeof useDashboardPageState>;
export function DashboardPageSection2({context}: {context: Context}) {
const { bestStrategyData, stats, riskStatus, config, getRiskColor, getRiskBg } = context;
const dailyLoss = (riskStatus.daily_loss || 0) * -1;
const dailyLossPercent = riskStatus.account_equity > 0
  ? (dailyLoss / riskStatus.account_equity) * 100
  : 0;
return (<div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
            {/* Risk Status */}
            {riskStatus && (
              <Card className={`terminal-card border ${getRiskBg(riskStatus.risk_level)}`}>
                <CardHeader>
                  <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                    <Shield className="w-5 h-5" />
                    Risk Status
                    <Badge className={`${getRiskColor(riskStatus.risk_level)} bg-transparent border-current`}>
                      {riskStatus.risk_level.toUpperCase()}
                    </Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                      <div className="text-xs text-[var(--terminal-gray-600)]">Daily Loss</div>
                      <div className={`text-lg font-bold ${dailyLoss < 0 || riskStatus.daily_loss >= riskStatus.daily_loss_limit ? 'text-[var(--terminal-red)]' : 'text-[var(--terminal-green)]'}`}>
                        {dailyLoss < 0 ? '-' : ''}${Math.abs(dailyLoss).toFixed(2)} ({dailyLossPercent.toFixed(2)}%)
                      </div>
                      <div className="text-xs text-[var(--terminal-gray-500)]">Limit: ${riskStatus.daily_loss_limit}</div>
                    </div>
                    <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                      <div className="text-xs text-[var(--terminal-gray-600)]">Open Positions</div>
                      <div className="text-lg font-bold text-[var(--terminal-light-blue)]">{riskStatus.total_open_positions}</div>
                    </div>
                    <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                      <div className="text-xs text-[var(--terminal-gray-600)]">Margin Used</div>
                      <div className="text-lg font-bold text-[var(--terminal-orange)]">${riskStatus.total_margin_used?.toFixed(2)}</div>
                    </div>
                    <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                      <div className="text-xs text-[var(--terminal-gray-600)]">Account Balance</div>
                      <div className="text-lg font-bold text-[var(--terminal-gray-900)]">${riskStatus.account_balance?.toFixed(2)}</div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Strategy Overview */}
            <Card className="terminal-card">
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <Target className="w-5 h-5" />
                  Strategy Overview
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {config.is_running && (
                  <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg">
                    <CheckCircle className="w-4 h-4 text-[var(--terminal-green)]" />
                    <span className="text-sm text-[var(--terminal-green)]">Strategy is active and trading</span>
                  </div>
                )}

                {bestStrategyData && (
                  <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <Zap className="w-4 h-4 text-[var(--terminal-light-blue)]" />
                      <span className="text-sm font-medium text-[var(--terminal-light-blue)]">AI Recommendation</span>
                    </div>
                    <p className="text-[var(--terminal-gray-900)] text-sm">{bestStrategyData.recommendation}</p>
                    <p className="text-[var(--terminal-gray-600)] text-xs mt-1">
                      Expected profit: ${bestStrategyData.best_profit?.toFixed(2)}
                    </p>
                  </div>
                )}

                <div className="grid grid-cols-3 gap-3">
                  <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Today&apos;s Trades</div>
                    <div className="text-sm font-medium text-[var(--terminal-gray-900)]">{stats.total_trades_today || 0}</div>
                  </div>
                  <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Win Rate</div>
                    <div className="text-sm font-medium text-[var(--terminal-green)]">{stats.win_rate_today || 0}%</div>
                  </div>
                  <div className="text-center p-3 bg-[var(--muted)] rounded-lg border">
                    <div className="text-xs text-[var(--terminal-gray-600)]">Active Symbols</div>
                    <div className="text-sm font-medium text-[var(--terminal-light-blue)]">{config.symbols_enabled?.length || 0}</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>);
}
