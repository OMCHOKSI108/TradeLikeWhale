'use client';


import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

import type { useTradeHistoryPageState } from "./useTradeHistoryPageState";

type Context = ReturnType<typeof useTradeHistoryPageState>;
export function TradeHistoryPageSection1({context}: {context: Context}) {
const { symbolFilter, setSymbolFilter, typeFilter, setTypeFilter, statusFilter, setStatusFilter, startDate, setStartDate, endDate, setEndDate, minProfit, setMinProfit, maxProfit, setMaxProfit, setCurrentPage, perPage, setPerPage } = context;
return (<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {/* Symbol Filter */}
                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Symbol</Label>
                  <Input
                    value={symbolFilter}
                    onChange={(e) => setSymbolFilter(e.target.value)}
                    placeholder="e.g., EURUSD"
                    className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  />
                </div>

                {/* Type Filter */}
                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Trade Type</Label>
                  <Select value={typeFilter || 'all'} onValueChange={(v) => setTypeFilter(v === 'all' ? '' : v)}>
                    <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                      <SelectValue placeholder="All Types" />
                    </SelectTrigger>
                    <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)]">
                      <SelectItem value="all">All Types</SelectItem>
                      <SelectItem value="buy">Buy</SelectItem>
                      <SelectItem value="sell">Sell</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Status Filter */}
                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Status</Label>
                  <Select value={statusFilter || 'all'} onValueChange={(v) => setStatusFilter(v === 'all' ? '' : v)}>
                    <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                      <SelectValue placeholder="All Status" />
                    </SelectTrigger>
                    <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)]">
                      <SelectItem value="all">All Status</SelectItem>
                      <SelectItem value="open">Open</SelectItem>
                      <SelectItem value="closed">Closed</SelectItem>
                      <SelectItem value="cancelled">Cancelled</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Per Page */}
                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Results per page</Label>
                  <Select value={perPage.toString()} onValueChange={(value) => {
                    setPerPage(parseInt(value));
                    setCurrentPage(1);
                  }}>
                    <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)]">
                      <SelectItem value="25">25</SelectItem>
                      <SelectItem value="50">50</SelectItem>
                      <SelectItem value="100">100</SelectItem>
                      <SelectItem value="200">200</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                {/* Date Range */}
                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Start Date</Label>
                  <Input
                    type="date"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  />
                </div>

                <div>
                  <Label className="text-[var(--terminal-gray-700)]">End Date</Label>
                  <Input
                    type="date"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  />
                </div>

                {/* Profit Range */}
                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Min Profit ($)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    value={minProfit}
                    onChange={(e) => setMinProfit(e.target.value)}
                    placeholder="e.g., -100"
                    className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  />
                </div>

                <div>
                  <Label className="text-[var(--terminal-gray-700)]">Max Profit ($)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    value={maxProfit}
                    onChange={(e) => setMaxProfit(e.target.value)}
                    placeholder="e.g., 1000"
                    className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]"
                  />
                </div>
              </div>);
}
