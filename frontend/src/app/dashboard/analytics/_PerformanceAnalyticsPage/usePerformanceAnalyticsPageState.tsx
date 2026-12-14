'use client';

import { useState } from 'react';

import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';

import { EMPTY_PERFORMANCE, PerformanceData } from "./definitions";
export function usePerformanceAnalyticsPageState() {
const [timeframe, setTimeframe] = useState<string>('1M');
const [symbol, setSymbol] = useState<string>('');
const buildQueryParams = () => {
    const params: Record<string, string> = {};
    if (timeframe && timeframe !== 'ALL') params.period = ({"1W":"7d","1M":"30d","3M":"90d","1Y":"1y"} as Record<string,string>)[timeframe] ?? "30d";
    if (timeframe === "ALL") params.period = "all";
    if (symbol) params.symbol = symbol;
    return new URLSearchParams(params).toString();
  };
const { data: performanceData, isLoading, refetch } = useQuery({
    queryKey: ['performance-metrics', timeframe, symbol],
    queryFn: async () => {
      const queryParams = buildQueryParams();
      const response = await api.get(`/api/history/performance?${queryParams}`);
      return response.data as PerformanceData;
    }
  });
const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value);
  };
const formatPercentage = (value: number) => {
    return `${value.toFixed(2)}%`;
  };
const getPerformanceColor = (value: number, isPercentage = false) => {
    const threshold = isPercentage ? 0 : 0;
    return value > threshold ? 'text-green-400' : value < threshold ? 'text-red-400' : 'text-[var(--muted-foreground)]';
  };
const getDrawdownRiskLevel = (drawdown: number) => {
    if (drawdown <= 5) return { level: 'Low', color: 'text-green-400', bg: 'bg-green-500/10' };
    if (drawdown <= 10) return { level: 'Medium', color: 'text-yellow-400', bg: 'bg-yellow-500/10' };
    if (drawdown <= 20) return { level: 'High', color: 'text-orange-400', bg: 'bg-orange-500/10' };
    return { level: 'Critical', color: 'text-red-400', bg: 'bg-red-500/10' };
  };
const { metrics, equity_curve, daily_performance, symbol_breakdown, strategy_breakdown, monthly_performance, drawdown_periods } = performanceData ?? EMPTY_PERFORMANCE;
const drawdownRisk = getDrawdownRiskLevel(metrics.max_drawdown);
return { timeframe, setTimeframe, symbol, setSymbol, buildQueryParams, performanceData, isLoading, refetch, formatCurrency, formatPercentage, getPerformanceColor, getDrawdownRiskLevel, metrics, equity_curve, daily_performance, symbol_breakdown, strategy_breakdown, monthly_performance, drawdown_periods, drawdownRisk };
}
