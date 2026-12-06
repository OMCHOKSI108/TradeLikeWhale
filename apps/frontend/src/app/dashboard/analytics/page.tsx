'use client';


import { motion } from 'framer-motion';

import { Button } from '@/components/ui/button';

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

import { Activity, RefreshCw } from 'lucide-react';

import { usePerformanceAnalyticsPageState } from "./_PerformanceAnalyticsPage/usePerformanceAnalyticsPageState";
import { PerformanceAnalyticsPageSection6 } from "./_PerformanceAnalyticsPage/PerformanceAnalyticsPageSection6";
export default function PerformanceAnalyticsPage() {
const context = usePerformanceAnalyticsPageState();
const { timeframe, setTimeframe, performanceData, isLoading, refetch }=context;
if (isLoading || !performanceData) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--terminal-orange)] border-t-transparent"></div>
      </div>
    );
  }
return ((
    <div className="w-full h-full overflow-x-hidden">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
        {/* Header */}
        <div className="bg-[var(--card)] border-b border-[var(--terminal-gray-200)] px-6 py-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
                <Activity className="w-8 h-8 text-[var(--terminal-orange)]" />
                Performance Analytics
              </h1>
              <p className="text-[var(--terminal-gray-600)] mt-1">Comprehensive trading performance analysis</p>
            </div>

            <div className="flex gap-3">
              <Select value={timeframe} onValueChange={setTimeframe}>
                <SelectTrigger className="w-32 bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)]">
                  <SelectItem value="1W">1 Week</SelectItem>
                  <SelectItem value="1M">1 Month</SelectItem>
                  <SelectItem value="3M">3 Months</SelectItem>
                  <SelectItem value="6M">6 Months</SelectItem>
                  <SelectItem value="1Y">1 Year</SelectItem>
                  <SelectItem value="ALL">All Time</SelectItem>
                </SelectContent>
              </Select>

              <Button onClick={() => refetch()} variant="terminal-secondary">
                <RefreshCw className="w-4 h-4 mr-2" />
                Refresh
              </Button>
            </div>
          </div>
        </div>

        <PerformanceAnalyticsPageSection6 context={context} />
      </motion.div>
    </div>
  ));
}
