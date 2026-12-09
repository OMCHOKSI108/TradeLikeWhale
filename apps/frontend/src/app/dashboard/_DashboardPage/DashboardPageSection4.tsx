'use client';


import { motion } from 'framer-motion';

import { Button } from '@/components/ui/button';

import ConnectionStatus from '@/components/ConnectionStatus';
import { BarChart3, Play, Square, RefreshCw } from 'lucide-react';

import type { useDashboardPageState } from "./useDashboardPageState";
import { DashboardPageSection1 } from "./DashboardPageSection1";
import { DashboardPageSection2 } from "./DashboardPageSection2";
import { DashboardPageSection3 } from "./DashboardPageSection3";
import { DashboardPageSection5 } from "./DashboardPageSection5";
import { WatchlistSummaryCard } from "./WatchlistSummaryCard";
type Context = ReturnType<typeof useDashboardPageState>;
export function DashboardPageSection4({context}: {context: Context}) {
const { refreshing, toggleEngineMutation, stats, handleToggleEngine, handleRefresh } = context;
return (<motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="w-full max-w-full"
      >
        {/* Header */}
        <div className="bg-[var(--card)] border-b border-[var(--terminal-gray-200)] px-6 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
                <BarChart3 className="w-8 h-8 text-[var(--terminal-orange)]" />
                Trading Dashboard
              </h1>
              <p className="text-[var(--terminal-gray-600)] mt-1">Real-time trading performance and risk monitoring</p>
            </div>

            <div className="flex items-center gap-4">
              <ConnectionStatus />
              <div className="flex gap-3">
                <Button
                  variant="terminal-secondary"
                  onClick={handleRefresh}
                  disabled={refreshing}
                >
                  <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                  Refresh
                </Button>

                <Button
                  variant={stats.running ? "terminal-danger" : "terminal-primary"}
                  onClick={handleToggleEngine}
                  disabled={toggleEngineMutation.isPending}
                >
                  {toggleEngineMutation.isPending ? (
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
                  ) : stats.running ? (
                    <Square className="w-4 h-4 mr-2" />
                  ) : (
                    <Play className="w-4 h-4 mr-2" />
                  )}
                  {stats.running ? 'Stop Trading' : 'Start Trading'}
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="px-6 pb-6">
          {/* Status Overview */}
          <DashboardPageSection1 context={context} />

          {/* Live Market Watchlist Summary */}
          <WatchlistSummaryCard />

          {/* Risk Status & Strategy Overview */}
          <DashboardPageSection2 context={context} />

          {/* Stored backtests */}
          <DashboardPageSection5 />

          {/* Quick Actions */}
          <DashboardPageSection3 />
        </div>
      </motion.div>);
}
