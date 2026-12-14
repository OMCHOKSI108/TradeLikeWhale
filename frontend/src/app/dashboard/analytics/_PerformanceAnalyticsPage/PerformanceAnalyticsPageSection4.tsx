'use client';


import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

import { Calendar } from 'lucide-react';
import { XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';

import type { usePerformanceAnalyticsPageState } from "./usePerformanceAnalyticsPageState";

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;
export function PerformanceAnalyticsPageSection4({context}: {context: Context}) {
const { formatCurrency, formatPercentage, monthly_performance } = context;
return (<Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <Calendar className="w-5 h-5" />
                  Monthly Performance
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={monthly_performance}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis
                        dataKey="month"
                        stroke="#9CA3AF"
                        fontSize={12}
                        angle={-45}
                        textAnchor="end"
                        height={60}
                      />
                      <YAxis stroke="#9CA3AF" fontSize={12} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#1F2937',
                          border: '1px solid #374151',
                          borderRadius: '6px',
                          color: '#F9FAFB'
                        }}
                        formatter={(value, name) => [
                          name === 'profit' ? formatCurrency(Number(value ?? 0)) :
                          name === 'win_rate' ? formatPercentage(Number(value ?? 0)) : (Number(value ?? 0)),
                          name === 'profit' ? 'Profit' :
                          name === 'win_rate' ? 'Win Rate' : 'Trades'
                        ]}
                      />
                      <Bar
                        dataKey="profit"
                        fill="#00C4F4"
                        radius={[4, 4, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>);
}
