'use client';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { usePerformanceAnalyticsPageState } from './usePerformanceAnalyticsPageState';

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;

export function PerformanceAnalyticsPageSection8({ context }: { context: Context }) {
  const { daily_performance, formatCurrency } = context;
  return (
    <Card className="glass-card border-0">
      <CardHeader><CardTitle className="text-[var(--terminal-gray-900)]">Daily P&amp;L</CardTitle></CardHeader>
      <CardContent><div className="h-72">
        {daily_performance.length === 0 ? <div className="flex h-full items-center justify-center text-sm text-[var(--terminal-gray-600)]">No daily P&amp;L data for this period.</div> : <ResponsiveContainer width="100%" height="100%"><BarChart data={daily_performance}><CartesianGrid strokeDasharray="3 3" stroke="#D1D5DB" /><XAxis dataKey="date" stroke="#6B7280" /><YAxis stroke="#6B7280" /><Tooltip formatter={(value) => [formatCurrency(Number(value ?? 0)), 'Net P&L']} /><Bar dataKey="profit" fill="#00C4F4" /></BarChart></ResponsiveContainer>}
      </div></CardContent>
    </Card>
  );
}
