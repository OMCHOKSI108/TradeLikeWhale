'use client';
import { errorMessage } from '@/lib/errors';


import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Shield, AlertTriangle, TrendingDown, DollarSign } from 'lucide-react';

export default function RiskPage() {
  const [symbol, setSymbol] = useState('EURUSD');
  const [riskPercent, setRiskPercent] = useState(2.0);
  const [slDistance, setSlDistance] = useState(0.001);
  const [calculatedLot, setCalculatedLot] = useState<number | null>(null);

  const { data: riskStatus, isLoading } = useQuery({
    queryKey: ['risk-status'],
    queryFn: () => api.get('/risk/status').then(res => res.data),
    refetchInterval: 5000,
  });

  const calculatePositionSize = async () => {
    try {
      const response = await api.post('/api/risk/position-size', {
        symbol,
        risk_percent: riskPercent,
        sl_distance: slDistance
      });
      setCalculatedLot(response.data.lot_size);
    } catch (error) {
      alert(`Error: ${errorMessage(error)}`);
    }
  };

  const handleEmergencyStop = async () => {
    if (confirm('⚠️ EMERGENCY STOP: This will close ALL positions and disable trading. Continue?')) {
      try {
        const response = await api.post('/api/emergency-stop');
        alert(response.data.message);
      } catch (error) {
        alert(`Error: ${errorMessage(error)}`);
      }
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--terminal-orange)] border-t-transparent"></div>
      </div>
    );
  }

  const getRiskStatusColor = (status: string) => {
    switch (status) {
      case 'normal': return 'text-[var(--terminal-green)] bg-green-50 border-green-200';
      case 'warning': return 'text-[var(--terminal-yellow)] bg-yellow-50 border-yellow-200';
      case 'limit_exceeded': return 'text-[var(--terminal-red)] bg-red-50 border-red-200';
      case 'margin_warning': return 'text-[var(--terminal-orange)] bg-orange-50 border-orange-200';
      default: return 'text-[var(--terminal-gray-700)] bg-[var(--terminal-gray-50)] border-[var(--terminal-gray-200)]';
    }
  };

  return (
    <div className="w-full h-full overflow-x-hidden">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
        <div className="bg-[var(--card)] border-b border-[var(--terminal-gray-200)] px-6 py-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
                <Shield className="w-8 h-8 text-[var(--terminal-orange)]" />
                Risk Management
              </h1>
              <p className="text-[var(--terminal-gray-600)] mt-1">Risk monitoring and position sizing tools</p>
            </div>
            <Button onClick={handleEmergencyStop} variant="terminal-danger">
              <AlertTriangle className="w-4 h-4 mr-2" />
              Emergency Stop
            </Button>
          </div>
        </div>

        <div className="px-6 pb-6">

      {/* Risk Status Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mt-6">
        <div className="terminal-card p-6">
          <div className="flex items-center gap-3 mb-2">
            <DollarSign className="w-5 h-5 text-[var(--terminal-light-blue)]" />
            <h3 className="text-sm font-medium text-[var(--terminal-gray-600)]">Balance</h3>
          </div>
          <p className="text-2xl font-bold text-[var(--terminal-gray-900)]">${riskStatus?.balance?.toFixed(2)}</p>
        </div>

        <div className="terminal-card p-6">
          <div className="flex items-center gap-3 mb-2">
            <TrendingDown className="w-5 h-5 text-[var(--terminal-green)]" />
            <h3 className="text-sm font-medium text-[var(--terminal-gray-600)]">Equity</h3>
          </div>
          <p className="text-2xl font-bold text-[var(--terminal-gray-900)]">${riskStatus?.equity?.toFixed(2)}</p>
        </div>

        <div className="terminal-card p-6">
          <div className="flex items-center gap-3 mb-2">
            <AlertTriangle className="w-5 h-5 text-[var(--terminal-yellow)]" />
            <h3 className="text-sm font-medium text-[var(--terminal-gray-600)]">Daily P&L</h3>
          </div>
          <p className={`text-2xl font-bold ${riskStatus?.current_pnl >= 0 ? 'text-[var(--terminal-green)]' : 'text-[var(--terminal-red)]'}`}>
            ${riskStatus?.current_pnl?.toFixed(2)}
          </p>
        </div>

        <div className="terminal-card p-6">
          <div className="flex items-center gap-3 mb-2">
            <Shield className="w-5 h-5 text-[var(--terminal-light-blue)]" />
            <h3 className="text-sm font-medium text-[var(--terminal-gray-600)]">Margin Level</h3>
          </div>
          <p className="text-2xl font-bold text-[var(--terminal-gray-900)]">{riskStatus?.margin_level?.toFixed(0)}%</p>
        </div>
      </div>

      {/* Risk Status Alert */}
      <div className={`terminal-card p-6 border mt-6 ${getRiskStatusColor(riskStatus?.risk_status || 'normal')}`}>
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold mb-1">Risk Status: {riskStatus?.risk_status?.toUpperCase()}</h3>
            <p className="text-sm">
              Daily Loss Limit: ${riskStatus?.daily_loss_limit} |
              Current P&L: ${riskStatus?.current_pnl?.toFixed(2)} |
              Open Positions: {riskStatus?.open_positions}
            </p>
          </div>
          {riskStatus?.risk_status === 'limit_exceeded' && (
            <AlertTriangle className="w-8 h-8 animate-pulse" />
          )}
        </div>
      </div>

      {/* Position Size Calculator */}
      <div className="terminal-card p-6 mt-6">
        <h2 className="text-xl font-semibold text-[var(--terminal-gray-900)] mb-6">Position Size Calculator</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <Label className="text-[var(--terminal-gray-700)]">Symbol</Label>
            <Input
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
              placeholder="EURUSD"
            />
          </div>
          <div>
            <Label className="text-[var(--terminal-gray-700)]">Risk % per Trade</Label>
            <Input
              type="number"
              step="0.1"
              value={riskPercent}
              onChange={(e) => setRiskPercent(parseFloat(e.target.value))}
              className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
            />
          </div>
          <div>
            <Label className="text-[var(--terminal-gray-700)]">SL Distance (pips)</Label>
            <Input
              type="number"
              step="0.0001"
              value={slDistance}
              onChange={(e) => setSlDistance(parseFloat(e.target.value))}
              className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
            />
          </div>
        </div>
        <div className="mt-6 flex items-center gap-4">
          <Button
            onClick={calculatePositionSize}
            variant="terminal-primary"
          >
            Calculate Lot Size
          </Button>
          {calculatedLot !== null && (
            <div className="text-[var(--terminal-gray-900)]">
              <span className="text-[var(--terminal-gray-600)]">Recommended Lot Size:</span>
              <span className="text-2xl font-bold ml-2 text-[var(--terminal-light-blue)]">{calculatedLot.toFixed(2)}</span>
            </div>
          )}
        </div>
      </div>
        </div>
      </motion.div>
    </div>
  );
}
