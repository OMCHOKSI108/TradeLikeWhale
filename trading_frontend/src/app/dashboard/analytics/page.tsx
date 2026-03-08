'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Target,
  BarChart3,
  Activity,
  Calculator,
  PieChart,
  RefreshCw,
  Calendar,
  Award,
  AlertTriangle,
  CheckCircle,
  Clock
} from 'lucide-react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart as RechartsPieChart,
  Pie,
  Cell
} from 'recharts';

interface PerformanceMetrics {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  total_profit: number;
  total_loss: number;
  net_profit: number;
  average_profit: number;
  average_loss: number;
  profit_factor: number;
  max_drawdown: number;
  max_drawdown_date: string;
  consecutive_wins: number;
  consecutive_losses: number;
  largest_win: number;
  largest_loss: number;
  sharpe_ratio?: number;
  calmar_ratio?: number;
  recovery_factor?: number;
}

interface SymbolPerformance {
  symbol: string;
  trades: number;
  profit: number;
  win_rate: number;
  profit_factor?: number;
}

interface EquityPoint {
  date: string;
  equity: number;
  balance: number;
  drawdown: number;
}

interface MonthlyPerformance {
  month: string;
  profit: number;
  trades: number;
  win_rate: number;
}

interface PerformanceData {
  metrics: PerformanceMetrics;
  equity_curve: EquityPoint[];
  symbol_breakdown: SymbolPerformance[];
  monthly_performance: MonthlyPerformance[];
  drawdown_periods: Array<{
    start_date: string;
    end_date: string;
    max_drawdown: number;
    duration: number;
  }>;
}

const COLORS = ['#00C4F4', '#00E6A3', '#FFB800', '#FF6B6B', '#8B5CF6', '#06FFA5'];

export default function PerformanceAnalyticsPage() {
  // State for filtering
  const [timeframe, setTimeframe] = useState<string>('1M'); // 1W, 1M, 3M, 6M, 1Y, ALL
  const [symbol, setSymbol] = useState<string>(''); // Optional symbol filter

  // Build query parameters
  const buildQueryParams = () => {
    const params: Record<string, string> = {};
    if (timeframe && timeframe !== 'ALL') params.timeframe = timeframe;
    if (symbol) params.symbol = symbol;
    return new URLSearchParams(params).toString();
  };

  // Fetch performance data
  const { data: performanceData, isLoading, refetch } = useQuery({
    queryKey: ['performance-metrics', timeframe, symbol],
    queryFn: async () => {
      const queryParams = buildQueryParams();
      const response = await api.get(`/api/history/performance?${queryParams}`);
      return response.data as PerformanceData;
    }
  });

  // Format currency
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value);
  };

  // Format percentage
  const formatPercentage = (value: number) => {
    return `${(value * 100).toFixed(2)}%`;
  };

  // Get performance color
  const getPerformanceColor = (value: number, isPercentage = false) => {
    const threshold = isPercentage ? 0 : 0;
    return value > threshold ? 'text-green-400' : value < threshold ? 'text-red-400' : 'text-gray-400';
  };

  // Get risk level for drawdown
  const getDrawdownRiskLevel = (drawdown: number) => {
    if (drawdown <= 5) return { level: 'Low', color: 'text-green-400', bg: 'bg-green-500/10' };
    if (drawdown <= 10) return { level: 'Medium', color: 'text-yellow-400', bg: 'bg-yellow-500/10' };
    if (drawdown <= 20) return { level: 'High', color: 'text-orange-400', bg: 'bg-orange-500/10' };
    return { level: 'Critical', color: 'text-red-400', bg: 'bg-red-500/10' };
  };

  if (isLoading || !performanceData) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent"></div>
      </div>
    );
  }

  const { metrics, equity_curve, symbol_breakdown, monthly_performance, drawdown_periods } = performanceData;
  const drawdownRisk = getDrawdownRiskLevel(metrics.max_drawdown);

  return (
    <div className="w-full h-full overflow-x-hidden">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
        {/* Header */}
        <div className="bg-white border-b border-[var(--aws-gray-200)] px-6 py-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-[var(--aws-gray-900)] flex items-center gap-3">
                <Activity className="w-8 h-8 text-[var(--aws-orange)]" />
                Performance Analytics
              </h1>
              <p className="text-[var(--aws-gray-600)] mt-1">Comprehensive trading performance analysis</p>
            </div>

            <div className="flex gap-3">
              <Select value={timeframe} onValueChange={setTimeframe}>
                <SelectTrigger className="w-32 bg-white border-[var(--aws-gray-300)] text-[var(--aws-gray-900)]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-white border-[var(--aws-gray-200)]">
                  <SelectItem value="1W">1 Week</SelectItem>
                  <SelectItem value="1M">1 Month</SelectItem>
                  <SelectItem value="3M">3 Months</SelectItem>
                  <SelectItem value="6M">6 Months</SelectItem>
                  <SelectItem value="1Y">1 Year</SelectItem>
                  <SelectItem value="ALL">All Time</SelectItem>
                </SelectContent>
              </Select>

              <Button onClick={() => refetch()} variant="aws-secondary">
                <RefreshCw className="w-4 h-4 mr-2" />
                Refresh
              </Button>
            </div>
          </div>
        </div>

        <div className="px-6 pb-6">
          {/* Key Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card className="glass-card border-0">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Net Profit</p>
                    <p className={`text-2xl font-bold ${getPerformanceColor(metrics.net_profit)}`}>
                      {formatCurrency(metrics.net_profit)}
                    </p>
                    <p className="text-xs text-gray-500">
                      Avg: {formatCurrency((metrics.total_profit + metrics.total_loss) / metrics.total_trades || 0)}
                    </p>
                  </div>
                  <DollarSign className={`w-8 h-8 ${getPerformanceColor(metrics.net_profit)}`} />
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Win Rate</p>
                    <p className={`text-2xl font-bold ${getPerformanceColor(metrics.win_rate - 0.5, true)}`}>
                      {formatPercentage(metrics.win_rate)}
                    </p>
                    <p className="text-xs text-gray-500">
                      {metrics.winning_trades}W / {metrics.losing_trades}L
                    </p>
                  </div>
                  <Target className={`w-8 h-8 ${getPerformanceColor(metrics.win_rate - 0.5, true)}`} />
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Profit Factor</p>
                    <p className={`text-2xl font-bold ${getPerformanceColor(metrics.profit_factor - 1)}`}>
                      {metrics.profit_factor.toFixed(2)}
                    </p>
                    <p className="text-xs text-gray-500">
                      {metrics.profit_factor >= 1.2 ? 'Excellent' : metrics.profit_factor >= 1 ? 'Good' : 'Poor'}
                    </p>
                  </div>
                  <Calculator className={`w-8 h-8 ${getPerformanceColor(metrics.profit_factor - 1)}`} />
                </div>
              </CardContent>
            </Card>

            <Card className={`glass-card border-0 ${drawdownRisk.bg}`}>
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-gray-400">Max Drawdown</p>
                    <p className={`text-2xl font-bold ${drawdownRisk.color}`}>
                      {metrics.max_drawdown.toFixed(2)}%
                    </p>
                    <p className="text-xs text-gray-500">
                      Risk: {drawdownRisk.level}
                    </p>
                  </div>
                  <AlertTriangle className={`w-8 h-8 ${drawdownRisk.color}`} />
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Additional Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-gray-400">Total Trades</div>
                  <div className="text-lg font-bold text-white">{metrics.total_trades}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-gray-400">Largest Win</div>
                  <div className="text-lg font-bold text-green-400">{formatCurrency(metrics.largest_win)}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-gray-400">Largest Loss</div>
                  <div className="text-lg font-bold text-red-400">{formatCurrency(metrics.largest_loss)}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-gray-400">Consecutive Wins</div>
                  <div className="text-lg font-bold text-blue-400">{metrics.consecutive_wins}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-gray-400">Consecutive Losses</div>
                  <div className="text-lg font-bold text-orange-400">{metrics.consecutive_losses}</div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-0">
              <CardContent className="pt-4">
                <div className="text-center">
                  <div className="text-xs text-gray-400">Sharpe Ratio</div>
                  <div className="text-lg font-bold text-purple-400">
                    {metrics.sharpe_ratio ? metrics.sharpe_ratio.toFixed(2) : 'N/A'}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Charts Row 1: Equity Curve and Monthly Performance */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Equity Curve */}
            <Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <TrendingUp className="w-5 h-5" />
                  Equity Curve
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={equity_curve}>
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
                        formatter={(value: number | undefined, name: string | undefined) => [
                          name === 'equity' || name === 'balance' ? formatCurrency(value || 0) : `${(value || 0).toFixed(2)}%`,
                          name === 'equity' ? 'Equity' : name === 'balance' ? 'Balance' : 'Drawdown'
                        ]}
                        labelFormatter={(value) => new Date(value).toLocaleDateString()}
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
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>

            {/* Monthly Performance */}
            <Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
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
                        formatter={(value: number | undefined, name: string | undefined) => [
                          name === 'profit' ? formatCurrency(value || 0) :
                          name === 'win_rate' ? formatPercentage(value || 0) : (value || 0),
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
            </Card>
          </div>

          {/* Charts Row 2: Symbol Performance */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Symbol Performance Table */}
            <Card className="glass-card border-0 lg:col-span-2">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <PieChart className="w-5 h-5" />
                  Performance by Symbol
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-gray-700">
                        <th className="text-left py-2 text-gray-400 font-medium">Symbol</th>
                        <th className="text-left py-2 text-gray-400 font-medium">Trades</th>
                        <th className="text-left py-2 text-gray-400 font-medium">Profit</th>
                        <th className="text-left py-2 text-gray-400 font-medium">Win Rate</th>
                        <th className="text-left py-2 text-gray-400 font-medium">PF</th>
                        <th className="text-left py-2 text-gray-400 font-medium">Performance</th>
                      </tr>
                    </thead>
                    <tbody>
                      {symbol_breakdown.map((item, index) => (
                        <tr key={item.symbol} className="border-b border-gray-800">
                          <td className="py-2 font-medium text-white">{item.symbol}</td>
                          <td className="py-2 text-gray-300">{item.trades}</td>
                          <td className={`py-2 font-semibold ${getPerformanceColor(item.profit)}`}>
                            {formatCurrency(item.profit)}
                          </td>
                          <td className={`py-2 ${getPerformanceColor(item.win_rate - 0.5, true)}`}>
                            {formatPercentage(item.win_rate)}
                          </td>
                          <td className="py-2 text-gray-300">
                            {item.profit_factor ? item.profit_factor.toFixed(2) : 'N/A'}
                          </td>
                          <td className="py-2">
                            <div className="flex items-center">
                              <div className={`w-2 h-2 rounded-full mr-2`} style={{ backgroundColor: COLORS[index % COLORS.length] }}></div>
                              <Badge className={
                                item.profit > 0 ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                              }>
                                {item.profit > 0 ? 'Profitable' : 'Loss'}
                              </Badge>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>

            {/* Symbol Profit Distribution */}
            <Card className="glass-card border-0">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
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
                        formatter={(value: number | undefined) => [formatCurrency(value || 0), 'Profit']}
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
                <CardTitle className="text-white flex items-center gap-2">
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
                              <span className="text-sm text-gray-400">Drawdown</span>
                              <span className={`font-bold ${risk.color}`}>{period.max_drawdown.toFixed(2)}%</span>
                            </div>
                            <div className="flex items-center justify-between">
                              <span className="text-sm text-gray-400">Duration</span>
                              <span className="text-sm text-white">{period.duration} days</span>
                            </div>
                            <div className="text-xs text-gray-500">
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
        </div>
      </motion.div>
    </div>
  );
}
