'use client';

import { useState, useRef } from 'react';

import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';

import { TradeHistory, TradeHistoryResponse } from "./definitions";
export function useTradeHistoryPageState() {
const [symbolFilter, setSymbolFilter] = useState<string>('');
const [typeFilter, setTypeFilter] = useState<string>('');
const [statusFilter, setStatusFilter] = useState<string>('');
const [startDate, setStartDate] = useState<string>('');
const [endDate, setEndDate] = useState<string>('');
const [minProfit, setMinProfit] = useState<string>('');
const [maxProfit, setMaxProfit] = useState<string>('');
const [currentPage, setCurrentPage] = useState<number>(1);
const [perPage, setPerPage] = useState<number>(50);
const [showFilters, setShowFilters] = useState<boolean>(false);
const [selectedTrade, setSelectedTrade] = useState<TradeHistory | null>(null);
const fileInputRef = useRef<HTMLInputElement>(null);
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
const { data: historyData, isLoading, refetch } = useQuery({
    queryKey: ['trade-history', currentPage, perPage, symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit],
    queryFn: async () => {
      const queryParams = buildQueryParams();
      const response = await api.get(`/api/history/trades?${queryParams}`);
      return response.data as TradeHistoryResponse;
    }
  });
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
const formatDuration = (minutes: number) => {
    if (!minutes) return '-';

    const days = Math.floor(minutes / (60 * 24));
    const hours = Math.floor((minutes % (60 * 24)) / 60);
    const mins = Math.floor(minutes % 60);

    if (days > 0) return `${days}d ${hours}h ${mins}m`;
    if (hours > 0) return `${hours}h ${mins}m`;
    return `${mins}m`;
  };
const formatDateShort = (dateString: string) => {
    return new Date(dateString).toLocaleString('en-US', {
      timeZone: 'Asia/Kolkata',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false
    });
  };
const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString('en-US', {
      timeZone: 'Asia/Kolkata',
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  };
const trades = historyData?.trades || [];
const pagination = historyData?.pagination;
return { symbolFilter, setSymbolFilter, typeFilter, setTypeFilter, statusFilter, setStatusFilter, startDate, setStartDate, endDate, setEndDate, minProfit, setMinProfit, maxProfit, setMaxProfit, currentPage, setCurrentPage, perPage, setPerPage, showFilters, setShowFilters, selectedTrade, setSelectedTrade, fileInputRef, buildQueryParams, historyData, isLoading, refetch, handleExportCSV, handleClearFilters, formatDuration, formatDateShort, formatDate, trades, pagination };
}
