'use client';


import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';

import { Badge } from '@/components/ui/badge';

import { TrendingUp, BarChart3, AlertTriangle } from 'lucide-react';
import { Tooltip, ResponsiveContainer, PieChart as RechartsPieChart, Pie, Cell } from 'recharts';
import { COLORS } from "./definitions";
import type { usePerformanceAnalyticsPageState } from "./usePerformanceAnalyticsPageState";
import { PerformanceAnalyticsPageSection1 } from "./PerformanceAnalyticsPageSection1";
import { PerformanceAnalyticsPageSection2 } from "./PerformanceAnalyticsPageSection2";
import { PerformanceAnalyticsPageSection3 } from "./PerformanceAnalyticsPageSection3";
import { PerformanceAnalyticsPageSection4 } from "./PerformanceAnalyticsPageSection4";
import { PerformanceAnalyticsPageSection5 } from "./PerformanceAnalyticsPageSection5";
import { PerformanceAnalyticsPageSection7 } from "./PerformanceAnalyticsPageSection7";
import { PerformanceAnalyticsPageSection8 } from "./PerformanceAnalyticsPageSection8";
import { PerformanceAnalyticsPageSection9 } from "./PerformanceAnalyticsPageSection9";
type Context = ReturnType<typeof usePerformanceAnalyticsPageState>;
export function PerformanceAnalyticsPageSection6({context}: {context: Context}) {
const { formatCurrency, getDrawdownRiskLevel, symbol_breakdown, drawdown_periods } = context;
return (<div className="px-6 pb-6">
          {/* Key Metrics */}
          <PerformanceAnalyticsPageSection1 context={context} />

          {/* Additional Metrics */}
          <PerformanceAnalyticsPageSection2 context={context} />
          <PerformanceAnalyticsPageSection9 context={context} />

          {/* Charts Row 1: Equity Curve and Monthly Performance */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Equity Curve */}
            <Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <TrendingUp className="w-5 h-5" />
                  Equity Curve
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <PerformanceAnalyticsPageSection3 context={context} />
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>

            {/* Monthly Performance */}
            <PerformanceAnalyticsPageSection4 context={context} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <PerformanceAnalyticsPageSection8 context={context} />
            <PerformanceAnalyticsPageSection7 context={context} />
          </div>

          {/* Charts Row 2: Symbol Performance */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Symbol Performance Table */}
            <PerformanceAnalyticsPageSection5 context={context} />

            {/* Symbol Profit Distribution */}
            <Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <BarChart3 className="w-5 h-5" />
                  Profit Distribution
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <RechartsPieChart>
                      <Pie
                        data={symbol_breakdown.filter(item => item.profit !== 0)}
                        cx="50%"
                        cy="50%"
                        outerRadius={80}
                        fill="#8884d8"
                        dataKey="profit"
                        label={({ payload, percent }) => `${payload?.symbol ?? ''} ${((percent ?? 0) * 100).toFixed(0)}%`}
                      >
                        {symbol_breakdown.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#1F2937',
                          border: '1px solid #374151',
                          borderRadius: '6px',
                          color: '#F9FAFB'
                        }}
                        formatter={(value) => [formatCurrency(Number(value ?? 0)), 'Profit']}
                      />
                    </RechartsPieChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Drawdown Analysis */}
          {drawdown_periods.length > 0 && (
            <Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5" />
                  Drawdown Periods
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {drawdown_periods.slice(0, 6).map((period, index) => {
                    const risk = getDrawdownRiskLevel(period.max_drawdown);
                    return (
                      <Card key={index} className={`glass-card border-0 ${risk.bg}`}>
                        <CardContent className="pt-4">
                          <div className="space-y-2">
                            <div className="flex items-center justify-between">
                              <span className="text-sm text-[var(--muted-foreground)]">Drawdown</span>
                              <span className={`font-bold ${risk.color}`}>{period.max_drawdown.toFixed(2)}%</span>
                            </div>
                            <div className="flex items-center justify-between">
                              <span className="text-sm text-[var(--muted-foreground)]">Duration</span>
                              <span className="text-sm text-[var(--terminal-gray-900)]">{period.duration} days</span>
                            </div>
                            <div className="text-xs text-[var(--muted-foreground)]">
                              {new Date(period.start_date).toLocaleDateString()} - {new Date(period.end_date).toLocaleDateString()}
                            </div>
                            <Badge className={`text-xs ${risk.color} bg-transparent border-0`}>
                              {risk.level} Risk
                            </Badge>
                          </div>
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          )}
        </div>);
}
