'use client';
import { errorMessage } from '@/lib/errors';


import { useState } from 'react';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

import { Trade, RiskStatus } from "./definitions";
type Confirmation = { title: string; message: string; confirmLabel: string; action: () => void } | null;
export function useTradesPageState() {
const [selectedTrade, setSelectedTrade] = useState<Trade | null>(null);
const [modifyMode, setModifyMode] = useState(false);
const [newSL, setNewSL] = useState('');
const [newTP, setNewTP] = useState('');
const [actionError, setActionError] = useState<string | null>(null);
const [confirmation, setConfirmation] = useState<Confirmation>(null);
const queryClient = useQueryClient();
const { data: tradesData, isLoading: tradesLoading, refetch: refetchTrades } = useQuery({
    queryKey: ['trades'],
    queryFn: () => api.get('/api/trades', { params: { _ts: Date.now() } }).then(res => res.data),
    refetchInterval: 1000,
    refetchIntervalInBackground: true,
    refetchOnWindowFocus: true,
    staleTime: 0,
  });
const { data: riskData, isLoading: riskLoading } = useQuery({
    queryKey: ['risk-status'],
    queryFn: () => api.get('/api/risk-status', { params: { _ts: Date.now() } }).then(res => res.data),
    refetchInterval: 1000,
    refetchIntervalInBackground: true,
    refetchOnWindowFocus: true,
    staleTime: 0,
  });
const handleError = (error: unknown) => {
    console.error('Action failed:', error);
    setActionError(errorMessage(error));
  };
const closeTradeMutation = useMutation({
    mutationFn: (ticket: number) =>
      api.post(`/api/trades/${ticket}/close`).then(res => res.data),
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
    onError: handleError
  });
const closeAllTradesMutation = useMutation({
    mutationFn: () =>
      api.post('/api/trades/close-all').then(res => res.data),
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
    onError: handleError
  });
const modifyTradeMutation = useMutation({
    mutationFn: ({ ticket, sl, tp }: { ticket: number; sl?: number; tp?: number }) =>
      api.post(`/api/trades/${ticket}/modify`, { sl, tp }).then(res => res.data),
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      setModifyMode(false);
      setSelectedTrade(null);
      setNewSL('');
      setNewTP('');
    },
    onError: handleError
  });
const emergencyStopMutation = useMutation({
    mutationFn: () =>
      api.post('/api/emergency-stop').then(res => res.data),
    onSuccess: () => {
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['config'] });
    },
    onError: handleError
  });
const trades: Trade[] = tradesData?.trades || [];
const riskStatus: RiskStatus = riskData?.dashboard || {
    daily_loss: 0,
    daily_loss_limit: 0,
    total_open_positions: 0,
    total_margin_used: 0,
    account_balance: 0,
    account_equity: 0,
    risk_level: 'low',
  };
const handleCloseTrade = (ticket: number) => {
    setConfirmation({
      title: 'Close trade',
      message: 'Are you sure you want to close this trade?',
      confirmLabel: 'Close trade',
      action: () => closeTradeMutation.mutate(ticket),
    });
  };
const handleCloseAllTrades = () => {
    setConfirmation({
      title: 'Close all trades',
      message: 'This action cannot be undone. Do you want to close all open trades?',
      confirmLabel: 'Close all',
      action: () => closeAllTradesMutation.mutate(),
    });
  };
const handleEmergencyStop = () => {
    setConfirmation({
      title: 'Emergency stop',
      message: 'This will close all trades and stop automated trading.',
      confirmLabel: 'Emergency stop',
      action: () => emergencyStopMutation.mutate(),
    });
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
const confirmPendingAction = () => {
    if (!confirmation) return;
    confirmation.action();
    setConfirmation(null);
  };
return { selectedTrade, setSelectedTrade, modifyMode, setModifyMode, newSL, setNewSL, newTP, setNewTP, actionError, confirmation, setConfirmation, confirmPendingAction, queryClient, tradesData, tradesLoading, refetchTrades, riskData, riskLoading, handleError, closeTradeMutation, closeAllTradesMutation, modifyTradeMutation, emergencyStopMutation, trades, riskStatus, handleCloseTrade, handleCloseAllTrades, handleEmergencyStop, handleModifyTrade, submitModifyTrade, getRiskColor, getRiskBg };
}
