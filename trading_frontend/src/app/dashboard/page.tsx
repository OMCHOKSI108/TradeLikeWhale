'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useBotStats, useConfig, useControlBot } from '@/hooks/useTradeData';
import api from '@/lib/api';
import ConnectionStatus from '@/components/ConnectionStatus';
import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Target,
  AlertTriangle,
  CheckCircle,
  Activity,
  Shield,
  BarChart3,
  Zap,
  Settings,
  Play,
  Square,
  RefreshCw,
  Users,
  Clock
} from 'lucide-react';

interface DashboardStats {
  running: boolean;
  daily_pnl: number;
  active_trades: number;
  balance: number;
  equity: number;
  total_trades_today?: number;
  win_rate_today?: number;
}

interface RiskStatus {
  daily_loss: number;
  daily_loss_limit: number;
  total_open_positions: number;
  total_margin_used: number;
  account_balance: number;
  account_equity: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
}

export default function DashboardPage() {
  const [refreshing, setRefreshing] = useState(false);
  const queryClient = useQueryClient();

  // Fetch dashboard stats
  const { data: statsData, isLoading: statsLoading } = useBotStats();
  const { data: configData } = useConfig();

  // Fetch risk status
  const { data: riskData } = useQuery({
    queryKey: ['risk-status'],
    queryFn: () => api.get('/api/risk-status').then((res: any) => res.data),
    refetchInterval: 10000,
  });

  // Fetch best strategy
  const { data: bestStrategyData } = useQuery({
    queryKey: ['best-strategy'],
    queryFn: () => api.get('/api/strategies/best').then((res: any) => res.data),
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
  
  const riskStatus: RiskStatus = riskData?.risk_status || {
    daily_loss: 0,
    daily_loss_limit: 0,
    total_open_positions: 0,
    total_margin_used: 0,
    account_balance: 0,
    account_equity: 0,
    risk_level: 'low',
  };
  
  const config = configData || {};

  const handleToggleEngine = () => {
    const action = stats.running ? 'stop' : 'start';
    toggleEngineMutation.mutate(action);
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['stats'] }),
      queryClient.invalidateQueries({ queryKey: ['risk-status'] }),
      queryClient.invalidateQueries({ queryKey: ['config'] }),
    ]);
    setRefreshing(false);
  };

  const getRiskColor = (level: string) => {
    switch (level) {
      case 'low': return 'text-green-600';
      case 'medium': return 'text-yellow-600';
      case 'high': return 'text-orange-600';
      case 'critical': return 'text-red-600';
      default: return 'text-gray-600';
    }
  };

  const getRiskBg = (level: string) => {
    switch (level) {
      case 'low': return 'bg-green-50 border-green-200';
      case 'medium': return 'bg-yellow-50 border-yellow-200';
      case 'high': return 'bg-orange-50 border-orange-200';
      case 'critical': return 'bg-red-50 border-red-200';
      default: return 'bg-gray-50 border-gray-200';
    }
  };

  if (statsLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent"></div>
      </div>
    );
  }

  return (
    <div className="w-full h-full overflow-x-hidden">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="w-full max-w-full"
      >
        {/* Header */}
        <div className="bg-white border-b border-[var(--aws-gray-200)] px-6 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-[var(--aws-gray-900)] flex items-center gap-3">
                <BarChart3 className="w-8 h-8 text-[var(--aws-orange)]" />
                Trading Dashboard
              </h1>
              <p className="text-[var(--aws-gray-600)] mt-1">Real-time trading performance and risk monitoring</p>
            </div>

            <div className="flex items-center gap-4">
              <ConnectionStatus />
              <div className="flex gap-3">
                <Button
                  variant="aws-secondary"
                  onClick={handleRefresh}
                  disabled={refreshing}
                >
                  <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                  Refresh
                </Button>

                <Button
                  variant={stats.running ? "aws-danger" : "aws-primary"}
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
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
            {/* Engine Status */}
            <Card className="aws-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--aws-gray-600)]">Engine Status</p>
                    <p className={`text-2xl font-bold ${stats.running ? 'text-[var(--aws-green)]' : 'text-[var(--aws-red)]'}`}>
                      {stats.running ? 'Running' : 'Stopped'}
                    </p>
                  </div>
                  <div className={`w-3 h-3 rounded-full ${stats.running ? 'bg-[var(--aws-green)]' : 'bg-[var(--aws-red)]'}`} />
                </div>
              </CardContent>
            </Card>

            {/* Daily P&L */}
            <Card className="aws-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--aws-gray-600)]">Daily P&L</p>
                    <p className={`text-2xl font-bold ${(stats.daily_pnl || 0) >= 0 ? 'text-[var(--aws-green)]' : 'text-[var(--aws-red)]'}`}>
                      ${(stats.daily_pnl || 0).toFixed(2)}
                    </p>
                  </div>
                  {(stats.daily_pnl || 0) >= 0 ? (
                    <TrendingUp className="w-6 h-6 text-[var(--aws-green)]" />
                  ) : (
                    <TrendingDown className="w-6 h-6 text-[var(--aws-red)]" />
                  )}
                </div>
              </CardContent>
            </Card>

            {/* Account Equity */}
            <Card className="aws-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--aws-gray-600)]">Account Equity</p>
                    <p className="text-2xl font-bold text-[var(--aws-light-blue)]">
                      ${(stats.equity || 0).toLocaleString()}
                    </p>
                  </div>
                  <DollarSign className="w-6 h-6 text-[var(--aws-light-blue)]" />
                </div>
              </CardContent>
            </Card>

            {/* Active Trades */}
            <Card className="aws-card">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-[var(--aws-gray-600)]">Active Trades</p>
                    <p className="text-2xl font-bold text-[var(--aws-orange)]">
                      {stats.active_trades || 0}
                    </p>
                  </div>
                  <Activity className="w-6 h-6 text-[var(--aws-orange)]" />
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Risk Status & Strategy Overview */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
            {/* Risk Status */}
            {riskStatus && (
              <Card className={`aws-card border ${getRiskBg(riskStatus.risk_level)}`}>
                <CardHeader>
                  <CardTitle className="text-[var(--aws-gray-900)] flex items-center gap-2">
                    <Shield className="w-5 h-5" />
                    Risk Status
                    <Badge className={`${getRiskColor(riskStatus.risk_level)} bg-transparent border-current`}>
                      {riskStatus.risk_level.toUpperCase()}
                    </Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="text-center p-3 bg-gray-50 rounded-lg border">
                      <div className="text-xs text-[var(--aws-gray-600)]">Daily Loss</div>
                      <div className={`text-lg font-bold ${(riskStatus.daily_loss || 0) < 0 ? 'text-[var(--aws-red)]' : riskStatus.daily_loss >= riskStatus.daily_loss_limit ? 'text-[var(--aws-red)]' : 'text-[var(--aws-green)]'}`}>
                        ${riskStatus.daily_loss?.toFixed(2)}
                      </div>
                      <div className="text-xs text-[var(--aws-gray-500)]">Limit: ${riskStatus.daily_loss_limit}</div>
                    </div>
                    <div className="text-center p-3 bg-gray-50 rounded-lg border">
                      <div className="text-xs text-[var(--aws-gray-600)]">Open Positions</div>
                      <div className="text-lg font-bold text-[var(--aws-light-blue)]">{riskStatus.total_open_positions}</div>
                    </div>
                    <div className="text-center p-3 bg-gray-50 rounded-lg border">
                      <div className="text-xs text-[var(--aws-gray-600)]">Margin Used</div>
                      <div className="text-lg font-bold text-[var(--aws-orange)]">${riskStatus.total_margin_used?.toFixed(2)}</div>
                    </div>
                    <div className="text-center p-3 bg-gray-50 rounded-lg border">
                      <div className="text-xs text-[var(--aws-gray-600)]">Account Balance</div>
                      <div className="text-lg font-bold text-[var(--aws-gray-900)]">${riskStatus.account_balance?.toFixed(2)}</div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Strategy Overview */}
            <Card className="aws-card">
              <CardHeader>
                <CardTitle className="text-[var(--aws-gray-900)] flex items-center gap-2">
                  <Target className="w-5 h-5" />
                  Strategy Overview
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {config.is_running && (
                  <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg">
                    <CheckCircle className="w-4 h-4 text-[var(--aws-green)]" />
                    <span className="text-sm text-[var(--aws-green)]">Strategy is active and trading</span>
                  </div>
                )}

                {bestStrategyData && (
                  <div className="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <Zap className="w-4 h-4 text-[var(--aws-light-blue)]" />
                      <span className="text-sm font-medium text-[var(--aws-light-blue)]">AI Recommendation</span>
                    </div>
                    <p className="text-[var(--aws-gray-900)] text-sm">{bestStrategyData.recommendation}</p>
                    <p className="text-[var(--aws-gray-600)] text-xs mt-1">
                      Expected profit: ${bestStrategyData.best_profit?.toFixed(2)}
                    </p>
                  </div>
                )}

                <div className="grid grid-cols-3 gap-3">
                  <div className="text-center p-3 bg-gray-50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Today's Trades</div>
                    <div className="text-sm font-medium text-[var(--aws-gray-900)]">{stats.total_trades_today || 0}</div>
                  </div>
                  <div className="text-center p-3 bg-gray-50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Win Rate</div>
                    <div className="text-sm font-medium text-[var(--aws-green)]">{stats.win_rate_today || 0}%</div>
                  </div>
                  <div className="text-center p-3 bg-gray-50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Active Symbols</div>
                    <div className="text-sm font-medium text-[var(--aws-light-blue)]">{config.symbols_enabled?.length || 0}</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Quick Actions */}
          <Card className="aws-card mt-6">
            <CardHeader>
              <CardTitle className="text-[var(--aws-gray-900)] flex items-center gap-2">
                <Settings className="w-5 h-5" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Button
                  variant="aws-secondary"
                  className="h-auto p-4 justify-start"
                  onClick={() => window.location.href = '/dashboard/strategies'}
                >
                  <div className="text-left">
                    <Target className="w-5 h-5 mb-2 text-[var(--aws-gray-700)]" />
                    <div className="font-medium text-[var(--aws-gray-900)]">Manage Strategies</div>
                    <div className="text-xs text-[var(--aws-gray-600)]">Configure and activate trading strategies</div>
                  </div>
                </Button>

                <Button
                  variant="aws-secondary"
                  className="h-auto p-4 justify-start"
                  onClick={() => window.location.href = '/dashboard/trades'}
                >
                  <div className="text-left">
                    <Activity className="w-5 h-5 mb-2 text-[var(--aws-gray-700)]" />
                    <div className="font-medium text-[var(--aws-gray-900)]">Trade Management</div>
                    <div className="text-xs text-[var(--aws-gray-600)]">Monitor and control active positions</div>
                  </div>
                </Button>

                <Button
                  variant="aws-secondary"
                  className="h-auto p-4 justify-start"
                  onClick={() => window.location.href = '/dashboard/config'}
                >
                  <div className="text-left">
                    <Settings className="w-5 h-5 mb-2 text-[var(--aws-gray-700)]" />
                    <div className="font-medium text-[var(--aws-gray-900)]">System Config</div>
                    <div className="text-xs text-[var(--aws-gray-600)]">Adjust risk settings and parameters</div>
                  </div>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </motion.div>
    </div>
  );
}