'use client';


import { motion } from 'framer-motion';
import { Card, CardContent } from '@/components/ui/card';

import { LoaderCircle, Target, TrendingUp, Settings } from 'lucide-react';

import { useStrategiesPageState } from "./_StrategiesPage/useStrategiesPageState";
import { StrategiesPageSection1 } from "./_StrategiesPage/StrategiesPageSection1";
import { StrategyDetailsPanel } from "./_StrategiesPage/StrategyDetailsPanel";
export default function StrategiesPage() {
const context = useStrategiesPageState();
const { isLoading, bestStrategyData, focusedStrategy, setFocusedStrategy }=context;
if (isLoading) {
    return (
      <div className="flex min-h-[360px] w-full items-center justify-center bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="flex flex-col items-center gap-3 text-[var(--terminal-gray-600)]" role="status" aria-live="polite">
          <LoaderCircle className="h-8 w-8 animate-spin text-[var(--terminal-orange)]" strokeWidth={2} />
          <span className="text-sm">Loading strategies…</span>
        </div>
      </div>
    );
  }
return ((
    <div className="w-full h-full overflow-x-hidden p-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full space-y-6">

        <div className="flex flex-col md:flex-row items-start justify-between gap-6 bg-[var(--card)] p-6 rounded-lg shadow-sm border border-[var(--terminal-gray-200)]">
          <div>
            <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
              <Settings className="w-8 h-8 text-[var(--terminal-orange)]" />
              Strategy Management
            </h1>
            <p className="text-[var(--terminal-gray-600)] mt-2 max-w-2xl">
              Select and activate trading strategies. Real-time performance metrics are tracked automatically for active strategies.
            </p>
          </div>

          {bestStrategyData && (
            <Card className="terminal-card w-full md:w-auto md:min-w-[300px] bg-gradient-to-br from-[var(--terminal-gray-50)] to-white">
              <CardContent className="pt-6">
                <div className="flex items-center gap-2 text-[var(--terminal-light-blue)] mb-2">
                  <Target className="w-4 h-4" />
                  <span className="text-sm font-bold uppercase tracking-wider">AI Recommendation</span>
                </div>
                <div className="text-[var(--terminal-gray-900)] font-semibold text-lg">{bestStrategyData.best_strategy}</div>
                <div className="text-[var(--terminal-green)] font-medium mt-1 flex items-center gap-1">
                  <TrendingUp className="w-4 h-4" />
                  Expected Profit: ${bestStrategyData.best_profit?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
              </CardContent>
            </Card>
          )}
        </div>

        <StrategiesPageSection1 context={context} onOpen={setFocusedStrategy} />
        {focusedStrategy && <StrategyDetailsPanel context={context} />}
      </motion.div>
    </div>
  ));
}
