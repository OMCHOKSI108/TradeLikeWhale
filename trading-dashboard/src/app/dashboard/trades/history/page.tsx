'use client';

import React, { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import {
  Calendar,
  Download,
  History,
  TrendingUp,
  TrendingDown,
  DollarSign,
  Target,
  Filter,
  Search,
  RefreshCw,
  FileText,
  ArrowLeft,
  ArrowRight,
  BarChart3,
  Clock,
  Eye
} from 'lucide-react';

interface TradeHistory {
  id: number;
  ticket: number;
  symbol: string;
  trade_type: 'buy' | 'sell';
  volume: number;
  open_price: number;
  close_price?: number;
  sl?: number;
  tp?: number;
  profit: number;
  commission?: number;
  swap?: number;
  comment: string;
  open_time: string;
  close_time?: string;
  duration?: number;
  status: 'open' | 'closed' | 'cancelled';
}

interface PaginationInfo {
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

interface TradeHistoryResponse {
  trades: TradeHistory[];
  pagination: PaginationInfo;
  filters: {
    symbol?: string;
    trade_type?: string;
    status?: string;
    start_date?: string;
    end_date?: string;
    min_profit?: number;
    max_profit?: number;
  };
}

export default function TradeHistoryPage() {
  // State for filtering
  const [symbolFilter, setSymbolFilter] = useState<string>('');
  const [typeFilter, setTypeFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [startDate, setStartDate] = useState<string>('');
  const [endDate, setEndDate] = useState<string>('');
  const [minProfit, setMinProfit] = useState<string>('');
  const [maxProfit, setMaxProfit] = useState<string>('');
  
  // Pagination
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [perPage, setPerPage] = useState<number>(50);
  
  // UI state
  const [showFilters, setShowFilters] = useState<boolean>(false);
  const [selectedTrade, setSelectedTrade] = useState<TradeHistory | null>(null);
  
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Build query parameters
  const buildQueryParams = () => {
    const params: Record<string, string | number> = {
      page: currentPage,
      per_page: perPage,
    };
    
    if (symbolFilter) params.symbol = symbolFilter;
    if (typeFilter) params.trade_type = typeFilter;
    if (statusFilter) params.status = statusFilter;
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    if (minProfit) params.min_profit = parseFloat(minProfit);
    if (maxProfit) params.max_profit = parseFloat(maxProfit);
    
    return new URLSearchParams(params as Record<string, string>).toString();
  };

  // Fetch trade history
  const { data: historyData, isLoading, refetch } = useQuery({
    queryKey: ['trade-history', currentPage, perPage, symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit],
    queryFn: async () => {
      const queryParams = buildQueryParams();
      const response = await api.get(`/api/history/trades?${queryParams}`);
      return response.data as TradeHistoryResponse;
    }
  });

  // Export to CSV
  const handleExportCSV = async () => {
    try {
      const queryParams = buildQueryParams();
      const response = await api.get(`/api/history/export/csv?${queryParams}`, {
        responseType: 'blob',
      });
      
      const blob = new Blob([response.data], { type: 'text/csv' });
      const url = window.URL.createObjectURL(blob);
      
      const link = document.createElement('a');
      link.href = url;
      link.download = `trade_history_${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Export failed:', error);
    }
  };

  // Clear filters
  const handleClearFilters = () => {
    setSymbolFilter('');
    setTypeFilter('');
    setStatusFilter('');
    setStartDate('');
    setEndDate('');
    setMinProfit('');
    setMaxProfit('');
    setCurrentPage(1);
  };

  // Format duration
  const formatDuration = (minutes: number) => {
    if (!minutes) return '-';
    
    const days = Math.floor(minutes / (60 * 24));
    const hours = Math.floor((minutes % (60 * 24)) / 60);
    const mins = Math.floor(minutes % 60);
    
    if (days > 0) return `${days}d ${hours}h ${mins}m`;
    if (hours > 0) return `${hours}h ${mins}m`;
    return `${mins}m`;
  };

  // Format date
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const trades = historyData?.trades || [];
  const pagination = historyData?.pagination;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-cyan-500"></div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white flex items-center gap-3">
            <History className="w-8 h-8 text-cyan-400" />
            Trade History
          </h1>
          <p className="text-gray-400">Complete trading history with detailed analytics</p>
        </div>

        <div className="flex gap-3">
          <Button
            onClick={() => setShowFilters(!showFilters)}
            variant="outline"
            size="sm"
            className="border-gray-600 text-gray-300 hover:bg-gray-700/50"
          >
            <Filter className="w-4 h-4 mr-2" />
            Filters
          </Button>
          
          <Button
            onClick={handleExportCSV}
            variant="outline"
            size="sm"
            className="border-green-500/50 text-green-400 hover:bg-green-500/10"
          >
            <Download className="w-4 h-4 mr-2" />
            Export CSV
          </Button>

          <Button
            onClick={() => refetch()}
            variant="outline"
            size="sm"
            className="border-gray-600 text-gray-300 hover:bg-gray-700/50"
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
          <Card className="glass-card border-0">
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                <Filter className="w-5 h-5" />
                Filters
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {/* Symbol Filter */}
                <div>
                  <Label className="text-gray-300">Symbol</Label>
                  <Input
                    value={symbolFilter}
                    onChange={(e) => setSymbolFilter(e.target.value)}
                    placeholder="e.g., EURUSD"
                    className="bg-gray-800 border-gray-600 text-white"
                  />
                </div>

                {/* Type Filter */}
                <div>
                  <Label className="text-gray-300">Trade Type</Label>
                  <Select value={typeFilter} onValueChange={setTypeFilter}>
                    <SelectTrigger className="bg-gray-800 border-gray-600 text-white">
                      <SelectValue placeholder="All Types" />
                    </SelectTrigger>
                    <SelectContent className="bg-gray-800 border-gray-600">
                      <SelectItem value="">All Types</SelectItem>
                      <SelectItem value="buy">Buy</SelectItem>
                      <SelectItem value="sell">Sell</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Status Filter */}
                <div>
                  <Label className="text-gray-300">Status</Label>
                  <Select value={statusFilter} onValueChange={setStatusFilter}>
                    <SelectTrigger className="bg-gray-800 border-gray-600 text-white">
                      <SelectValue placeholder="All Status" />
                    </SelectTrigger>
                    <SelectContent className="bg-gray-800 border-gray-600">
                      <SelectItem value="">All Status</SelectItem>
                      <SelectItem value="open">Open</SelectItem>
                      <SelectItem value="closed">Closed</SelectItem>
                      <SelectItem value="cancelled">Cancelled</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Per Page */}
                <div>
                  <Label className="text-gray-300">Results per page</Label>
                  <Select value={perPage.toString()} onValueChange={(value) => {
                    setPerPage(parseInt(value));
                    setCurrentPage(1);
                  }}>
                    <SelectTrigger className="bg-gray-800 border-gray-600 text-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-gray-800 border-gray-600">
                      <SelectItem value="25">25</SelectItem>
                      <SelectItem value="50">50</SelectItem>
                      <SelectItem value="100">100</SelectItem>
                      <SelectItem value="200">200</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Date Range */}
                <div>
                  <Label className="text-gray-300">Start Date</Label>
                  <Input
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="bg-gray-800 border-gray-600 text-white"
                  />
                </div>

                <div>
                  <Label className="text-gray-300">End Date</Label>
                  <Input
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="bg-gray-800 border-gray-600 text-white"
                  />
                </div>

                {/* Profit Range */}
                <div>
                  <Label className="text-gray-300">Min Profit ($)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    value={minProfit}
                    onChange={(e) => setMinProfit(e.target.value)}
                    placeholder="e.g., -100"
                    className="bg-gray-800 border-gray-600 text-white"
                  />
                </div>

                <div>
                  <Label className="text-gray-300">Max Profit ($)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    value={maxProfit}
                    onChange={(e) => setMaxProfit(e.target.value)}
                    placeholder="e.g., 1000"
                    className="bg-gray-800 border-gray-600 text-white"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 mt-4">
                <Button
                  onClick={handleClearFilters}
                  variant="outline"
                  size="sm"
                  className="border-gray-600 text-gray-300 hover:bg-gray-700/50"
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
        <Card className="glass-card border-0">
          <CardContent className="pt-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
              <div>
                <div className="text-xs text-gray-400">Total Trades</div>
                <div className="text-2xl font-bold text-white">{pagination.total}</div>
              </div>
              <div>
                <div className="text-xs text-gray-400">Showing</div>
                <div className="text-2xl font-bold text-cyan-400">
                  {((pagination.page - 1) * pagination.per_page) + 1}-{Math.min(pagination.page * pagination.per_page, pagination.total)}
                </div>
              </div>
              <div>
                <div className="text-xs text-gray-400">Page</div>
                <div className="text-2xl font-bold text-blue-400">{pagination.page} of {pagination.total_pages}</div>
              </div>
              <div>
                <div className="text-xs text-gray-400">Active Filters</div>
                <div className="text-2xl font-bold text-purple-400">
                  {[symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit].filter(Boolean).length}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Trade History Table */}
      <Card className="glass-card border-0">
        <CardHeader>
          <CardTitle className="text-white flex items-center gap-2">
            <BarChart3 className="w-5 h-5" />
            Trade History ({trades.length} {trades.length === 1 ? 'record' : 'records'})
          </CardTitle>
        </CardHeader>
        <CardContent>
          {trades.length === 0 ? (
            <div className="text-center py-8">
              <FileText className="w-16 h-16 text-gray-600 mx-auto mb-4" />
              <p className="text-gray-400">No trade history found</p>
              {[symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit].filter(Boolean).length > 0 && (
                <Button
                  onClick={handleClearFilters}
                  variant="outline"
                  size="sm"
                  className="mt-4 border-gray-600 text-gray-300 hover:bg-gray-700/50"
                >
                  Clear Filters
                </Button>
              )}
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-gray-700">
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Ticket</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Symbol</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Type</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Volume</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Open Price</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Close Price</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">P&L</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Duration</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Status</th>
                      <th className="text-left py-3 px-2 text-gray-400 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {trades.map((trade) => (
                      <tr key={trade.id} className="border-b border-gray-800 hover:bg-gray-800/30">
                        <td className="py-3 px-2 text-white font-mono text-sm">{trade.ticket}</td>
                        <td className="py-3 px-2 text-white font-medium">{trade.symbol}</td>
                        <td className="py-3 px-2">
                          <Badge className={trade.trade_type === 'buy' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}>
                            {trade.trade_type.toUpperCase()}
                          </Badge>
                        </td>
                        <td className="py-3 px-2 text-gray-300">{trade.volume}</td>
                        <td className="py-3 px-2 text-gray-300 font-mono text-sm">{trade.open_price.toFixed(5)}</td>
                        <td className="py-3 px-2 text-gray-300 font-mono text-sm">
                          {trade.close_price ? trade.close_price.toFixed(5) : '-'}
                        </td>
                        <td className="py-3 px-2">
                          <span className={trade.profit >= 0 ? 'text-green-400 font-semibold' : 'text-red-400 font-semibold'}>
                            {trade.profit >= 0 ? '+' : ''}${trade.profit.toFixed(2)}
                          </span>
                        </td>
                        <td className="py-3 px-2 text-gray-300 text-sm">{formatDuration(trade.duration || 0)}</td>
                        <td className="py-3 px-2">
                          <Badge className={
                            trade.status === 'open' ? 'bg-blue-500/20 text-blue-400' :
                            trade.status === 'closed' ? 'bg-green-500/20 text-green-400' :
                            'bg-gray-500/20 text-gray-400'
                          }>
                            {trade.status.toUpperCase()}
                          </Badge>
                        </td>
                        <td className="py-3 px-2">
                          <Button
                            onClick={() => setSelectedTrade(trade)}
                            size="sm"
                            variant="outline"
                            className="border-blue-500/50 text-blue-400 hover:bg-blue-500/10"
                          >
                            <Eye className="w-3 h-3" />
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              {pagination && pagination.total_pages > 1 && (
                <div className="flex items-center justify-between mt-6 pt-4 border-t border-gray-700">
                  <div className="text-sm text-gray-400">
                    Showing {((pagination.page - 1) * pagination.per_page) + 1} to{' '}
                    {Math.min(pagination.page * pagination.per_page, pagination.total)} of{' '}
                    {pagination.total} results
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                      disabled={currentPage === 1}
                      variant="outline"
                      size="sm"
                      className="border-gray-600 text-gray-300 hover:bg-gray-700/50 disabled:opacity-50"
                    >
                      <ArrowLeft className="w-4 h-4" />
                    </Button>

                    <span className="text-sm text-gray-300 px-4">
                      Page {currentPage} of {pagination.total_pages}
                    </span>

                    <Button
                      onClick={() => setCurrentPage(Math.min(pagination.total_pages, currentPage + 1))}
                      disabled={currentPage === pagination.total_pages}
                      variant="outline"
                      size="sm"
                      className="border-gray-600 text-gray-300 hover:bg-gray-700/50 disabled:opacity-50"
                    >
                      <ArrowRight className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>
      </Card>

      {/* Trade Detail Modal */}
      {selectedTrade && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-gray-900 rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto"
          >
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-xl font-bold text-white">Trade Details</h3>
                <Button onClick={() => setSelectedTrade(null)} variant="ghost" size="sm">
                  ✕
                </Button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-3">
                  <div>
                    <Label className="text-gray-400">Ticket</Label>
                    <div className="text-white font-mono">{selectedTrade.ticket}</div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Symbol</Label>
                    <div className="text-white font-semibold">{selectedTrade.symbol}</div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Type</Label>
                    <Badge className={selectedTrade.trade_type === 'buy' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}>
                      {selectedTrade.trade_type.toUpperCase()}
                    </Badge>
                  </div>

                  <div>
                    <Label className="text-gray-400">Volume</Label>
                    <div className="text-white">{selectedTrade.volume}</div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Open Price</Label>
                    <div className="text-white font-mono">{selectedTrade.open_price.toFixed(5)}</div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Close Price</Label>
                    <div className="text-white font-mono">
                      {selectedTrade.close_price ? selectedTrade.close_price.toFixed(5) : 'Still Open'}
                    </div>
                  </div>
                </div>

                <div className="space-y-3">
                  <div>
                    <Label className="text-gray-400">Profit/Loss</Label>
                    <div className={`text-lg font-bold ${selectedTrade.profit >= 0 ? 'text-green-400' : 'text-red-400'}`}>
                      {selectedTrade.profit >= 0 ? '+' : ''}${selectedTrade.profit.toFixed(2)}
                    </div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Commission</Label>
                    <div className="text-white">${(selectedTrade.commission || 0).toFixed(2)}</div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Swap</Label>
                    <div className="text-white">${(selectedTrade.swap || 0).toFixed(2)}</div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Stop Loss</Label>
                    <div className="text-white font-mono">
                      {selectedTrade.sl ? selectedTrade.sl.toFixed(5) : 'Not Set'}
                    </div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Take Profit</Label>
                    <div className="text-white font-mono">
                      {selectedTrade.tp ? selectedTrade.tp.toFixed(5) : 'Not Set'}
                    </div>
                  </div>

                  <div>
                    <Label className="text-gray-400">Status</Label>
                    <Badge className={
                      selectedTrade.status === 'open' ? 'bg-blue-500/20 text-blue-400' :
                      selectedTrade.status === 'closed' ? 'bg-green-500/20 text-green-400' :
                      'bg-gray-500/20 text-gray-400'
                    }>
                      {selectedTrade.status.toUpperCase()}
                    </Badge>
                  </div>
                </div>

                <div className="col-span-1 md:col-span-2 space-y-3">
                  <div>
                    <Label className="text-gray-400">Open Time</Label>
                    <div className="text-white flex items-center gap-2">
                      <Clock className="w-4 h-4" />
                      {formatDate(selectedTrade.open_time)}
                    </div>
                  </div>

                  {selectedTrade.close_time && (
                    <div>
                      <Label className="text-gray-400">Close Time</Label>
                      <div className="text-white flex items-center gap-2">
                        <Clock className="w-4 h-4" />
                        {formatDate(selectedTrade.close_time)}
                      </div>
                    </div>
                  )}

                  <div>
                    <Label className="text-gray-400">Duration</Label>
                    <div className="text-white">{formatDuration(selectedTrade.duration || 0)}</div>
                  </div>

                  {selectedTrade.comment && (
                    <div>
                      <Label className="text-gray-400">Comment</Label>
                      <div className="text-white bg-gray-800 p-3 rounded border border-gray-700">
                        {selectedTrade.comment}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </motion.div>
  );
}