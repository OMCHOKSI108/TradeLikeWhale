'use client';


import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

import { Download, History, Filter, RefreshCw, BarChart3 } from 'lucide-react';

import type { useTradeHistoryPageState } from "./useTradeHistoryPageState";
import { TradeHistoryPageSection1 } from "./TradeHistoryPageSection1";
import { TradeHistoryPageSection3 } from "./TradeHistoryPageSection3";
import { TradeHistoryPageSection5 } from "./TradeHistoryPageSection5";
type Context = ReturnType<typeof useTradeHistoryPageState>;
export function TradeHistoryPageSection6({context}: {context: Context}) {
const { symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit, showFilters, setShowFilters, selectedTrade, setSelectedTrade, refetch, handleExportCSV, handleClearFilters, trades, pagination } = context;
return (<motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
            <History className="w-8 h-8 text-[var(--terminal-orange)]" />
            Trade History
          </h1>
          <p className="text-[var(--terminal-gray-600)]">Complete trading history with detailed analytics</p>
        </div>

        <div className="flex gap-3">
          <Button
            onClick={() => setShowFilters(!showFilters)}
            variant="terminal-secondary"
            size="sm"
          >
            <Filter className="w-4 h-4 mr-2" />
            Filters
          </Button>

          <Button
            onClick={handleExportCSV}
            variant="terminal-secondary"
            size="sm"
          >
            <Download className="w-4 h-4 mr-2" />
            Export CSV
          </Button>

          <Button
            onClick={() => refetch()}
            variant="terminal-secondary"
            size="sm"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Filters Panel */}
      {showFilters && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: 'auto', opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          transition={{ duration: 0.3 }}
        >
          <Card className="terminal-card">
            <CardHeader>
              <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                <Filter className="w-5 h-5" />
                Filters
              </CardTitle>
            </CardHeader>
            <CardContent>
              <TradeHistoryPageSection1 context={context} />

              <div className="flex justify-end gap-3 mt-4">
                <Button
                  onClick={handleClearFilters}
                  variant="terminal-secondary"
                  size="sm"
                >
                  Clear All
                </Button>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Summary Stats */}
      {pagination && (
        <Card className="terminal-card">
          <CardContent className="pt-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
              <div>
                <div className="text-xs text-[var(--terminal-gray-600)]">Total Trades</div>
                <div className="text-2xl font-bold text-[var(--terminal-gray-900)]">{pagination.total}</div>
              </div>
              <div>
                <div className="text-xs text-[var(--terminal-gray-600)]">Showing</div>
                <div className="text-2xl font-bold text-[var(--terminal-light-blue)]">
                  {((pagination.page - 1) * pagination.per_page) + 1}-{Math.min(pagination.page * pagination.per_page, pagination.total)}
                </div>
              </div>
              <div>
                <div className="text-xs text-[var(--terminal-gray-600)]">Page</div>
                <div className="text-2xl font-bold text-[var(--terminal-gray-900)]">{pagination.page} of {pagination.total_pages}</div>
              </div>
              <div>
                <div className="text-xs text-[var(--terminal-gray-600)]">Active Filters</div>
                <div className="text-2xl font-bold text-[var(--terminal-orange)]">
                  {[symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit].filter(Boolean).length}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Trade History Table */}
      <Card className="terminal-card">
        <CardHeader>
          <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
            <BarChart3 className="w-5 h-5" />
            Trade History ({trades.length} {trades.length === 1 ? 'record' : 'records'})
          </CardTitle>
        </CardHeader>
        <TradeHistoryPageSection3 context={context} />
      </Card>

      {/* Trade Detail Modal */}
      {selectedTrade && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-[var(--card)] rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto border border-[var(--terminal-gray-200)]"
          >
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-xl font-bold text-[var(--terminal-gray-900)]">Trade Details</h3>
                <Button onClick={() => setSelectedTrade(null)} variant="terminal-secondary" size="sm">
                  ✕
                </Button>
              </div>

              <TradeHistoryPageSection5 context={context} />
            </div>
          </motion.div>
        </div>
      )}
    </motion.div>);
}
