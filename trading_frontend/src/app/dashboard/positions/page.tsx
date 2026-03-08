'use client';

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { useBotStats, useCloseTrade, useCloseAllTrades, useModifyTrade } from '@/hooks/useTradeData';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Trash2, Edit2, Save, X, TrendingUp, TrendingDown } from 'lucide-react';

export default function PositionsPage() {
  const { data: statsData, isLoading: loading } = useBotStats();
  const closeTradeMutation = useCloseTrade();
  const closeAllMutation = useCloseAllTrades();
  const modifyTradeMutation = useModifyTrade();

  const [editingPosition, setEditingPosition] = useState<number | null>(null);
  const [modifyData, setModifyData] = useState<{ sl: number; tp: number }>({ sl: 0, tp: 0 });

  const handleStartEdit = (position: any) => {
    setEditingPosition(position.ticket);
    setModifyData({ sl: position.sl, tp: position.tp });
  };

  const handleCancelEdit = () => {
    setEditingPosition(null);
    setModifyData({ sl: 0, tp: 0 });
  };

  const handleSaveModify = async (ticket: number) => {
    try {
      await modifyTradeMutation.mutateAsync({
        ticket,
        sl: modifyData.sl,
        tp: modifyData.tp
      });
      alert('Position modified successfully!');
      setEditingPosition(null);
    } catch (error: any) {
      alert(`Failed to modify: ${error.response?.data?.detail || error.message}`);
    }
  };

  const handleClosePosition = async (ticket: number) => {
    if (confirm('Are you sure you want to close this position?')) {
      try {
        await closeTradeMutation.mutateAsync(ticket);
        alert('Position closed successfully!');
      } catch (error: any) {
        alert(`Failed to close: ${error.response?.data?.detail || error.message}`);
      }
    }
  };

  const handleCloseAll = async () => {
    if (confirm('Are you sure you want to close ALL positions?')) {
      try {
        const response = await closeAllMutation.mutateAsync();
        alert(response.message || 'All positions closed');
      } catch (error: any) {
        alert(`Failed to close all: ${error.response?.data?.detail || error.message}`);
      }
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent"></div>
      </div>
    );
  }

  const openPositions = statsData?.open_positions || [];

  return (
    <div className="w-full h-full overflow-x-hidden">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
        <div className="bg-white border-b border-[var(--aws-gray-200)] px-6 py-4">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-[var(--aws-gray-900)]">Position Management</h1>
              <p className="text-[var(--aws-gray-600)] mt-1">Manage open positions and modify SL/TP</p>
            </div>
            {openPositions.length > 0 && (
              <Button onClick={handleCloseAll} variant="aws-danger">
                <Trash2 className="w-4 h-4 mr-2" />
                Close All Positions
              </Button>
            )}
          </div>
        </div>

        <div className="px-6 pb-6">
          <div className="aws-card p-6 mt-6">
            <h2 className="text-xl font-semibold text-[var(--aws-gray-900)] mb-6">Open Positions</h2>

            {openPositions.length === 0 ? (
              <div className="text-center py-8">
                <p className="text-[var(--aws-gray-600)]">No open positions</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-[var(--aws-gray-200)]">
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">Symbol</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">Type</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">Volume</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">Entry</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">S/L</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">T/P</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">P&L</th>
                      <th className="text-left py-3 px-4 text-sm font-medium text-[var(--aws-gray-600)]">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {openPositions.map((position: any) => (
                      <motion.tr
                        key={position.ticket}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="border-b border-[var(--aws-gray-100)] hover:bg-[var(--aws-gray-50)]"
                      >
                        <td className="py-4 px-4 text-[var(--aws-gray-900)] font-medium">{position.symbol}</td>
                        <td className="py-4 px-4">
                          <span
                            className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                              position.type === 'BUY' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                            }`}
                          >
                            {position.type === 'BUY' ? (
                              <TrendingUp className="w-3 h-3 mr-1" />
                            ) : (
                              <TrendingDown className="w-3 h-3 mr-1" />
                            )}
                            {position.type}
                          </span>
                        </td>
                        <td className="py-4 px-4 text-[var(--aws-gray-700)]">{position.volume}</td>
                        <td className="py-4 px-4 text-[var(--aws-gray-700)]">{position.price.toFixed(5)}</td>
                        <td className="py-4 px-4">
                          {editingPosition === position.ticket ? (
                            <Input
                              type="number"
                              step="0.00001"
                              value={modifyData.sl}
                              onChange={(e) => setModifyData({ ...modifyData, sl: parseFloat(e.target.value) })}
                              className="w-24 bg-white border-[var(--aws-gray-300)] text-[var(--aws-gray-900)] text-sm"
                            />
                          ) : (
                            <span className="text-[var(--aws-gray-700)]">{position.sl.toFixed(5)}</span>
                          )}
                        </td>
                        <td className="py-4 px-4">
                          {editingPosition === position.ticket ? (
                            <Input
                              type="number"
                              step="0.00001"
                              value={modifyData.tp}
                              onChange={(e) => setModifyData({ ...modifyData, tp: parseFloat(e.target.value) })}
                              className="w-24 bg-white border-[var(--aws-gray-300)] text-[var(--aws-gray-900)] text-sm"
                            />
                          ) : (
                            <span className="text-[var(--aws-gray-700)]">{position.tp.toFixed(5)}</span>
                          )}
                        </td>
                        <td className={`py-4 px-4 font-medium ${position.profit >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                          ${position.profit.toFixed(2)}
                        </td>
                        <td className="py-4 px-4">
                          <div className="flex gap-2">
                            {editingPosition === position.ticket ? (
                              <>
                                <button
                                  onClick={() => handleSaveModify(position.ticket)}
                                  disabled={modifyTradeMutation.isPending}
                                  className="p-2 text-[var(--aws-green)] hover:bg-green-50 rounded-lg transition-colors"
                                  title="Save"
                                >
                                  <Save className="w-4 h-4" />
                                </button>
                                <button
                                  onClick={handleCancelEdit}
                                  className="p-2 text-[var(--aws-gray-600)] hover:bg-[var(--aws-gray-50)] rounded-lg transition-colors"
                                  title="Cancel"
                                >
                                  <X className="w-4 h-4" />
                                </button>
                              </>
                            ) : (
                              <>
                                <button
                                  onClick={() => handleStartEdit(position)}
                                  className="p-2 text-[var(--aws-light-blue)] hover:bg-blue-50 rounded-lg transition-colors"
                                  title="Edit TP/SL"
                                >
                                  <Edit2 className="w-4 h-4" />
                                </button>
                                <button
                                  onClick={() => handleClosePosition(position.ticket)}
                                  className="p-2 text-[var(--aws-red)] hover:bg-red-50 rounded-lg transition-colors"
                                  title="Close Position"
                                >
                                  <Trash2 className="w-4 h-4" />
                                </button>
                              </>
                            )}
                          </div>
                        </td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </motion.div>
    </div>
  );
}
