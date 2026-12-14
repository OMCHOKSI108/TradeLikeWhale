'use client';

import { useState } from 'react';

import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useBotStats, useConfig, useControlBot } from '@/hooks/useTradeData';
import api from '@/lib/api';

import { DashboardStats, RiskStatus } from "./definitions";
export function useDashboardPageState() {
const [refreshing, setRefreshing] = useState(false);
const queryClient = useQueryClient();
const { data: statsData, isLoading: statsLoading } = useBotStats();
const { data: configData } = useConfig();
const { data: riskData } = useQuery({
    queryKey: ['risk-status'],
    queryFn: () => api.get('/api/risk-status').then((res) => res.data),
    refetchInterval: 10000,
  });
const { data: bestStrategyData } = useQuery({
    queryKey: ['best-strategy'],
    queryFn: () => api.get('/api/strategies/best').then((res) => res.data),
  });
const toggleEngineMutation = useControlBot();
const stats: DashboardStats = statsData || {
    running: false,
    daily_pnl: 0,
    active_trades: 0,
    balance: 0,
    equity: 0,
    total_trades_today: 0,
    win_rate_today: 0
  };
const riskStatus: RiskStatus = riskData?.dashboard || {
    daily_loss: 0,
    daily_loss_limit: 0,
    total_open_positions: 0,
    total_margin_used: 0,
    account_balance: 0,
    account_equity: 0,
    risk_level: 'low',
  };
const config = configData ?? { is_running: false, symbols_enabled: [] };
const handleToggleEngine = () => {
    const action = stats.running ? 'stop' : 'start';
    toggleEngineMutation.mutate(action);
  };
const handleRefresh = async () => {
    setRefreshing(true);
    window.dispatchEvent(new Event('tlw:refresh'));
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['stats'] }),
      queryClient.invalidateQueries({ queryKey: ['risk-status'] }),
      queryClient.invalidateQueries({ queryKey: ['config'] }),
      queryClient.invalidateQueries({ queryKey: ['watchlist'] }),
    ]);
    setRefreshing(false);
  };
const getRiskColor = (level: string) => {
    switch (level) {
      case 'low': return 'text-green-600';
      case 'medium': return 'text-yellow-600';
      case 'high': return 'text-orange-600';
      case 'critical': return 'text-red-600';
      default: return 'text-[var(--muted-foreground)]';
    }
  };
const getRiskBg = (level: string) => {
    switch (level) {
      case 'low': return 'bg-green-50 border-green-200';
      case 'medium': return 'bg-yellow-50 border-yellow-200';
      case 'high': return 'bg-orange-50 border-orange-200';
      case 'critical': return 'bg-red-50 border-red-200';
      default: return 'bg-[var(--muted)] border-[var(--border)]';
    }
  };
return { refreshing, setRefreshing, queryClient, statsData, statsLoading, configData, riskData, bestStrategyData, toggleEngineMutation, stats, riskStatus, config, handleToggleEngine, handleRefresh, getRiskColor, getRiskBg };
}
