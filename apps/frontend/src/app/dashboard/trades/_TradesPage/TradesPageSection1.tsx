'use client';


import { Button } from '@/components/ui/button';
import { AlertTriangle, StopCircle, RefreshCw, BarChart3 } from 'lucide-react';

import type { useTradesPageState } from "./useTradesPageState";

type Context = ReturnType<typeof useTradesPageState>;
export function TradesPageSection1({context}: {context: Context}) {
const { tradesLoading, refetchTrades, closeAllTradesMutation, emergencyStopMutation, trades, actionError, confirmation, setConfirmation, confirmPendingAction, handleCloseAllTrades, handleEmergencyStop } = context;
return (<>
        <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
                <BarChart3 className="w-8 h-8 text-[var(--terminal-orange)]" />
                Trade Management
              </h1>
              <p className="text-[var(--terminal-gray-600)] mt-1">Monitor and control active positions</p>
          {actionError && <div role="alert" className="absolute right-6 top-20 z-10 border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">{actionError}</div>}
            </div>
            <div className="flex gap-3">
              <Button
                variant="terminal-secondary"
                onClick={() => refetchTrades()}
                disabled={tradesLoading}
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${tradesLoading ? 'animate-spin' : ''}`} />
                Refresh
              </Button>

              {trades.length > 0 && (
                <>
                  <Button
                    variant="terminal-secondary"
                    onClick={handleCloseAllTrades}
                    disabled={closeAllTradesMutation.isPending}
                  >
                    {closeAllTradesMutation.isPending ? (
                      <div className="w-4 h-4 border-2 border-[var(--terminal-orange)]/30 border-t-[var(--terminal-orange)] rounded-full animate-spin mr-2" />
                    ) : (
                      <StopCircle className="w-4 h-4 mr-2" />
                    )}
                    Close All
                  </Button>

                  <Button
                    variant="terminal-danger"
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
          {confirmation && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4" role="presentation">
              <div className="w-full max-w-md rounded-lg border border-[var(--terminal-gray-300)] bg-[var(--card)] p-6 shadow-xl" role="dialog" aria-modal="true" aria-labelledby="trade-confirmation-title">
                <h2 id="trade-confirmation-title" className="text-lg font-semibold text-[var(--terminal-gray-900)]">{confirmation.title}</h2>
                <p className="mt-2 text-sm text-[var(--terminal-gray-700)]">{confirmation.message}</p>
                <div className="mt-6 flex justify-end gap-3">
                  <Button type="button" variant="terminal-secondary" onClick={() => setConfirmation(null)}>Cancel</Button>
                  <Button type="button" variant="terminal-danger" onClick={confirmPendingAction}>{confirmation.confirmLabel}</Button>
                </div>
              </div>
            </div>
          )}
        </>);
}
