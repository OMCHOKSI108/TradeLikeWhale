'use client';


import { CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

import { FileText, ArrowLeft, ArrowRight } from 'lucide-react';

import type { useTradeHistoryPageState } from "./useTradeHistoryPageState";
import { TradeHistoryPageSection2 } from "./TradeHistoryPageSection2";
type Context = ReturnType<typeof useTradeHistoryPageState>;
export function TradeHistoryPageSection3({context}: {context: Context}) {
const { symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit, currentPage, setCurrentPage, handleClearFilters, trades, pagination } = context;
return (<CardContent>
          {trades.length === 0 ? (
            <div className="text-center py-8">
              <FileText className="w-16 h-16 text-[var(--terminal-gray-400)] mx-auto mb-4" />
              <p className="text-[var(--terminal-gray-600)]">No trade history found</p>
              {[symbolFilter, typeFilter, statusFilter, startDate, endDate, minProfit, maxProfit].filter(Boolean).length > 0 && (
                <Button
                  onClick={handleClearFilters}
                  variant="terminal-secondary"
                  size="sm"
                  className="mt-4"
                >
                  Clear Filters
                </Button>
              )}
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <TradeHistoryPageSection2 context={context} />
              </div>

              {/* Pagination */}
              {pagination && pagination.total_pages > 1 && (
                <div className="flex items-center justify-between mt-6 pt-4 border-t border-[var(--terminal-gray-200)]">
                  <div className="text-sm text-[var(--terminal-gray-600)]">
                    Showing {((pagination.page - 1) * pagination.per_page) + 1} to{' '}
                    {Math.min(pagination.page * pagination.per_page, pagination.total)} of{' '}
                    {pagination.total} results
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                      disabled={currentPage === 1}
                      variant="terminal-secondary"
                      size="sm"
                    >
                      <ArrowLeft className="w-4 h-4" />
                    </Button>

                    <span className="text-sm text-[var(--terminal-gray-700)] px-4">
                      Page {currentPage} of {pagination.total_pages}
                    </span>

                    <Button
                      onClick={() => setCurrentPage(Math.min(pagination.total_pages, currentPage + 1))}
                      disabled={currentPage === pagination.total_pages}
                      variant="terminal-secondary"
                      size="sm"
                    >
                      <ArrowRight className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              )}
            </>
          )}
        </CardContent>);
}
