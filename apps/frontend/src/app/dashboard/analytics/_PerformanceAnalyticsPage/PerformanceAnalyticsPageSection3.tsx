'use client';


import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';

import type { usePerformanceAnalyticsPageState } from "./usePerformanceAnalyticsPageState";

type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;
export function PerformanceAnalyticsPageSection3({context}: {context: Context}) {
const { formatCurrency, equity_curve } = context;
return (<AreaChart data={equity_curve}>
                      <defs>
                        <linearGradient id="equityGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#00C4F4" stopOpacity={0.8}/>
                          <stop offset="95%" stopColor="#00C4F4" stopOpacity={0.1}/>
                        </linearGradient>
                        <linearGradient id="drawdownGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#FF6B6B" stopOpacity={0.8}/>
                          <stop offset="95%" stopColor="#FF6B6B" stopOpacity={0.1}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                      <XAxis
                        dataKey="date"
                        stroke="#9CA3AF"
                        fontSize={12}
                        tickFormatter={(value) => new Date(value).toLocaleDateString()}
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
                          name === 'equity' || name === 'balance' ? formatCurrency(Number(value ?? 0)) : `${(Number(value ?? 0)).toFixed(2)}%`,
                          name === 'equity' ? 'Cumulative Net P&L' : name === 'balance' ? 'Peak P&L' : 'Drawdown'
                        ]}
                        labelFormatter={(value) => new Date(String(value ?? "")).toLocaleDateString()}
                      />
                      <Area
                        type="monotone"
                        dataKey="equity"
                        stroke="#00C4F4"
                        fillOpacity={1}
                        fill="url(#equityGradient)"
                      />
                      <Area
                        type="monotone"
                        dataKey="balance"
                        stroke="#00E6A3"
                        strokeDasharray="3 3"
                        fill="none"
                      />
                    </AreaChart>);
}
