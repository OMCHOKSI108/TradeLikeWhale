'use client';

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Target,
  AlertTriangle,
  CheckCircle,
  X,
  Edit,
  StopCircle,
  RefreshCw,
  BarChart3,
  Clock,
  Zap,
  Shield
} from 'lucide-react';

interface Trade {
  ticket: number;
  symbol: string;
  type: 'buy' | 'sell';
  volume: number;
  price: number;
  sl: number;
  tp: number;
  profit: number;
  comment: string;
  time: string;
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

export default function TradesPage() {
  const [selectedTrade, setSelectedTrade] = useState<Trade | null>(null);
  const [modifyMode, setModifyMode] = useState(false);
  const [newSL, setNewSL] = useState('');
  const [newTP, setNewTP] = useState('');
  const queryClient = useQueryClient();

  // Fetch trades
  const { data: tradesData, isLoading: tradesLoading, refetch: refetchTrades } = useQuery({
    queryKey: ['trades'],
    queryFn: () => api.get('/api/trades').then(res => res.data),
    refetchInterval: 5000, // Refresh every 5 seconds
  });

  // Fetch risk status
  const { data: riskData, isLoading: riskLoading } = useQuery({
    queryKey: ['risk-status'],
    queryFn: () => api.get('/api/risk-status').then(res => res.data),
    refetchInterval: 10000, // Refresh every 10 seconds
  });

  // Error handling
  const handleError = (error: any) => {
    console.error('Action failed:', error);
    alert(`Action failed: ${error.response?.data?.detail || error.message}`);
  };

  // Close trade mutation
  const closeTradeMutation = useMutation({
    mutationFn: (ticket: number) =>
      api.post(`/api/trades/${ticket}/close`).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
    onError: handleError
  });

  // Close all trades mutation
  const closeAllTradesMutation = useMutation({
    mutationFn: () =>
      api.post('/api/trades/close-all').then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
    onError: handleError
  });

  // Modify trade mutation
  const modifyTradeMutation = useMutation({
    mutationFn: ({ ticket, sl, tp }: { ticket: number; sl?: number; tp?: number }) =>
      api.post(`/api/trades/${ticket}/modify`, { sl, tp }).then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      setModifyMode(false);
      setSelectedTrade(null);
      setNewSL('');
      setNewTP('');
    },
    onError: handleError
  });

  // Emergency stop mutation
  const emergencyStopMutation = useMutation({
    mutationFn: () =>
      api.post('/api/emergency-stop').then(res => res.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['config'] });
    },
    onError: handleError
  });

  const trades: Trade[] = tradesData?.trades || [];
  const riskStatus: RiskStatus = riskData?.risk_status || {
    daily_loss: 0,
    daily_loss_limit: 0,
    total_open_positions: 0,
    total_margin_used: 0,
    account_balance: 0,
    account_equity: 0,
    risk_level: 'low',
  };

  const handleCloseTrade = (ticket: number) => {
    if (window.confirm('Are you sure you want to close this trade?')) {
      closeTradeMutation.mutate(ticket);
    }
  };

  const handleCloseAllTrades = () => {
    if (window.confirm('Are you sure you want to close ALL trades? This action cannot be undone.')) {
      closeAllTradesMutation.mutate();
    }
  };

  const handleEmergencyStop = () => {
    if (window.confirm('EMERGENCY STOP: This will close all trades and stop all automated trading. Are you sure?')) {
      emergencyStopMutation.mutate();
    }
  };

  const handleModifyTrade = (trade: Trade) => {
    setSelectedTrade(trade);
    setNewSL(trade.sl?.toString() || '');
    setNewTP(trade.tp?.toString() || '');
    setModifyMode(true);
  };

  const submitModifyTrade = () => {
    if (!selectedTrade) return;

    const sl = newSL ? parseFloat(newSL) : undefined;
    const tp = newTP ? parseFloat(newTP) : undefined;

    modifyTradeMutation.mutate({
      ticket: selectedTrade.ticket,
      sl,
      tp,
    });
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

  if (tradesLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent"></div>
      </div>
    );
  }

  return (
    <div className="w-full h-full overflow-x-hidden relative">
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
                Trade Management
              </h1>
              <p className="text-[var(--aws-gray-600)] mt-1">Monitor and control active positions</p>
              <div className="flex items-center gap-2 mt-2 text-sm text-[var(--aws-gray-600)]">
                <Shield className="w-4 h-4" />
                Risk Status:
                <Badge className={`${getRiskColor(riskStatus.risk_level)} bg-transparent border border-current`}>
                  {riskStatus.risk_level.toUpperCase()}
                </Badge>
              </div>
            </div>
            <div className="flex gap-3">
              <Button
                variant="aws-secondary"
                onClick={() => refetchTrades()}
                disabled={tradesLoading}
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${tradesLoading ? 'animate-spin' : ''}`} />
                Refresh
              </Button>

              {trades.length > 0 && (
                <>
                  <Button
                    variant="aws-secondary"
                    onClick={handleCloseAllTrades}
                    disabled={closeAllTradesMutation.isPending}
                  >
                    {closeAllTradesMutation.isPending ? (
                      <div className="w-4 h-4 border-2 border-[var(--aws-orange)]/30 border-t-[var(--aws-orange)] rounded-full animate-spin mr-2" />
                    ) : (
                      <StopCircle className="w-4 h-4 mr-2" />
                    )}
                    Close All
                  </Button>

                  <Button
                    variant="aws-danger"
                    onClick={handleEmergencyStop}
                    disabled={emergencyStopMutation.isPending}
                  >
                    {emergencyStopMutation.isPending ? (
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
                    ) : (
                      <AlertTriangle className="w-4 h-4 mr-2" />
                    )}
                    Emergency Stop
                  </Button>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="px-6 pb-6">
          {/* Risk Status */}
          {riskStatus && (
            <Card className={`aws-card border mt-6 ${getRiskBg(riskStatus.risk_level)}`}>
              <CardHeader>
                <CardTitle className="text-[var(--aws-gray-900)] flex items-center gap-2">
                  <Shield className="w-5 h-5" />
                  Risk Status
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="text-center p-3 bg-white/50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Daily Loss</div>
                    <div className={`text-lg font-bold ${(riskStatus.daily_loss || 0) < 0 ? 'text-[var(--aws-red)]' : riskStatus.daily_loss >= riskStatus.daily_loss_limit ? 'text-[var(--aws-red)]' : 'text-[var(--aws-green)]'}`}>
                      ${riskStatus.daily_loss?.toFixed(2)}
                    </div>
                    <div className="text-xs text-[var(--aws-gray-500)]">Limit: ${riskStatus.daily_loss_limit}</div>
                  </div>
                  <div className="text-center p-3 bg-white/50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Open Positions</div>
                    <div className="text-lg font-bold text-[var(--aws-light-blue)]">{riskStatus.total_open_positions}</div>
                  </div>
                  <div className="text-center p-3 bg-white/50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Margin Used</div>
                    <div className="text-lg font-bold text-[var(--aws-orange)]">${riskStatus.total_margin_used?.toFixed(2)}</div>
                  </div>
                  <div className="text-center p-3 bg-white/50 rounded-lg border">
                    <div className="text-xs text-[var(--aws-gray-600)]">Account Equity</div>
                    <div className="text-lg font-bold text-[var(--aws-gray-900)]">${riskStatus.account_equity?.toFixed(2)}</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Trades Table */}
          <Card className="aws-card mt-6">
            <CardHeader>
              <CardTitle className="text-[var(--aws-gray-900)] flex items-center gap-2">
                <TrendingUp className="w-5 h-5" />
                Active Positions ({trades.length})
              </CardTitle>
            </CardHeader>
            <CardContent>
              {trades.length === 0 ? (
                <div className="text-center py-8">
                  <BarChart3 className="w-16 h-16 text-[var(--aws-gray-500)] mx-auto mb-4" />
                  <p className="text-[var(--aws-gray-600)]">No active positions</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-[var(--aws-gray-200)]">
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Symbol</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Type</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Time (IST)</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Volume</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Price</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">SL</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">TP</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Profit</th>
                        <th className="text-left py-3 px-4 text-[var(--aws-gray-600)] font-medium">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {trades.map((trade) => (
                        <tr key={trade.ticket} className="border-b border-[var(--aws-gray-100)] hover:bg-[var(--aws-gray-50)]">
                          <td className="py-3 px-4 text-[var(--aws-gray-900)] font-medium">{trade.symbol}</td>
                          <td className="py-3 px-4">
                            <Badge className={trade.type === 'buy' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                              {trade.type.toUpperCase()}
                            </Badge>
                          </td>
                          <td className="py-3 px-4 text-[var(--aws-gray-700)] text-sm">
                            {trade.time
                              ? new Date(trade.time).toLocaleString('en-US', { timeZone: 'Asia/Kolkata' })
                              : '-'}
                          </td>
                          <td className="py-3 px-4 text-[var(--aws-gray-700)]">{trade.volume}</td>
                          <td className="py-3 px-4 text-[var(--aws-gray-700)]">{trade.price.toFixed(5)}</td>
                          <td className="py-3 px-4 text-[var(--aws-gray-700)]">{trade.sl ? trade.sl.toFixed(5) : '-'}</td>
                          <td className="py-3 px-4 text-[var(--aws-gray-700)]">{trade.tp ? trade.tp.toFixed(5) : '-'}</td>
                          <td className="py-3 px-4">
                            <span className={trade.profit >= 0 ? 'text-[var(--aws-green)]' : 'text-[var(--aws-red)]'}>
                              ${trade.profit.toFixed(2)}
                            </span>
                          </td>
                          <td className="py-3 px-4">
                            <div className="flex gap-2">
                              <Button
                                variant="aws-secondary"
                                onClick={() => handleModifyTrade(trade)}
                                className="px-2 py-1"
                              >
                                <Edit className="w-3 h-3" />
                              </Button>
                              <Button
                                variant="aws-danger"
                                onClick={() => handleCloseTrade(trade.ticket)}
                                disabled={closeTradeMutation.isPending}
                                className="px-2 py-1"
                              >
                                {closeTradeMutation.isPending ? (
                                  <div className="w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                ) : (
                                  <X className="w-3 h-3" />
                                )}
                              </Button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </motion.div>

      {/* Modify Trade Modal */}
      {modifyMode && selectedTrade && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-white rounded-lg shadow-xl w-full max-w-md p-6"
          >
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-bold text-[var(--aws-gray-900)]">Modify Trade #{selectedTrade.ticket}</h3>
              <button
                onClick={() => setModifyMode(false)}
                className="text-[var(--aws-gray-500)] hover:text-[var(--aws-gray-700)]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <Label htmlFor="sl">Stop Loss</Label>
                <Input
                  id="sl"
                  type="number"
                  step="0.00001"
                  value={newSL}
                  onChange={(e) => setNewSL(e.target.value)}
                  placeholder="0.00000"
                />
              </div>
              <div>
                <Label htmlFor="tp">Take Profit</Label>
                <Input
                  id="tp"
                  type="number"
                  step="0.00001"
                  value={newTP}
                  onChange={(e) => setNewTP(e.target.value)}
                  placeholder="0.00000"
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <Button variant="aws-secondary" onClick={() => setModifyMode(false)}>
                Cancel
              </Button>
              <Button
                variant="aws-primary"
                onClick={submitModifyTrade}
                disabled={modifyTradeMutation.isPending}
              >
                {modifyTradeMutation.isPending ? 'Saving...' : 'Save Changes'}
              </Button>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  );
}