'use client';


import { Card, CardContent } from '@/components/ui/card';

import { TrendingUp, TrendingDown, DollarSign, Activity } from 'lucide-react';

import type { useDashboardPageState } from "./useDashboardPageState";

type Context = ReturnType<typeof useDashboardPageState>;
export function DashboardPageSection1({context}: {context: Context}) {
const { stats } = context;
return (<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
            {/* Engine Status */}
            <Card className="terminal-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--terminal-gray-600)]">Engine Status</p>
                    <p className={`text-2xl font-bold ${stats.running ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
                      {stats.running ? 'Running' : 'Stopped'}
                    </p>
                  </div>
                  <div className={`w-3 h-3 rounded-full ${stats.running ? 'bg-[var(--terminal-green)]' : 'bg-[var(--terminal-red)]'}`} />
                </div>
              </CardContent>
            </Card>

            {/* Daily P&L */}
            <Card className="terminal-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--terminal-gray-600)]">Daily P&L</p>
                    <p className={`text-2xl font-bold ${(stats.daily_pnl || 0) >= 0 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
                      ${(stats.daily_pnl || 0).toFixed(2)}
                    </p>
                  </div>
                  {(stats.daily_pnl || 0) >= 0 ? (
                    <TrendingUp className="w-6 h-6 text-[var(--terminal-green)]" />
                  ) : (
                    <TrendingDown className="w-6 h-6 text-[var(--terminal-red)]" />
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Account Equity */}
            <Card className="terminal-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--terminal-gray-600)]">Account Equity</p>
                    <p className="text-2xl font-bold text-[var(--terminal-light-blue)]">
                      ${(stats.equity || 0).toLocaleString()}
                    </p>
                  </div>
                  <DollarSign className="w-6 h-6 text-[var(--terminal-light-blue)]" />
                </div>
              </CardContent>
            </Card>

            {/* Active Trades */}
            <Card className="terminal-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--terminal-gray-600)]">Active Trades</p>
                    <p className="text-2xl font-bold text-[var(--terminal-orange)]">
                      {stats.active_trades || 0}
                    </p>
                  </div>
                  <Activity className="w-6 h-6 text-[var(--terminal-orange)]" />
                </div>
              </CardContent>
            </Card>
          </div>);
}
