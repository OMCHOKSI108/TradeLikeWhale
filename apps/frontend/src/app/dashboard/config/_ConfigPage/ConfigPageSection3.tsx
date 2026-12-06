'use client';


import { motion } from 'framer-motion';

import { SearchSelect } from '@/components/ui/search-select';

import { Button } from '@/components/ui/button';

import TimeDisplay from '@/components/TimeDisplay';
import { MT5_SYMBOLS, SYMBOL_COUNT, getSymbolCategories } from '@/lib/symbols';
import { Shield, Search, BarChart3 } from 'lucide-react';

import type { useConfigPageState } from "./useConfigPageState";
import { ConfigPageSection1 } from "./ConfigPageSection1";
import { ConfigPageSection2 } from "./ConfigPageSection2";
type Context = ReturnType<typeof useConfigPageState>;
export function ConfigPageSection3({context}: {context: Context}) {
const { selectedSymbols, riskConfig, updateConfigMutation, handleSymbolAdd, handleSymbolRemove, handleRiskUpdate } = context;
return (<div className="px-6 pb-6">

          {/* Advanced Symbol Selection */}
          <div className="terminal-card p-6 mt-6">
            <div className="flex items-center gap-3 mb-6">
              <Search className="w-6 h-6 text-[var(--terminal-light-blue)]" />
              <h2 className="text-xl font-semibold text-[var(--terminal-gray-900)]">Symbol Selection</h2>
              <div className="flex-1 flex justify-end">
                <div className="text-sm text-[var(--terminal-gray-600)]">
                  {selectedSymbols.length} symbols selected
                </div>
              </div>
            </div>

            <div className="space-y-4">
              <div className="text-sm text-[var(--terminal-gray-700)]">
                Select trading symbols from {SYMBOL_COUNT.toLocaleString()} available MT5 instruments
              </div>

              <SearchSelect
                options={MT5_SYMBOLS}
                selectedOptions={selectedSymbols}
                onAdd={handleSymbolAdd}
                onRemove={handleSymbolRemove}
                placeholder="Search and select trading symbols..."
              />

              {/* Quick Category Stats */}
              {selectedSymbols.length > 0 && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-4 border-t border-[var(--terminal-gray-200)]">
                  {Object.entries(getSymbolCategories()).map(([category, symbols]) => {
                    const selectedInCategory = symbols.filter(s => selectedSymbols.includes(s));
                    if (selectedInCategory.length === 0) return null;
                    return (
                      <div key={category} className="text-center p-3 bg-[var(--terminal-gray-50)] rounded-lg border border-[var(--terminal-gray-200)]">
                        <div className="text-xs text-[var(--terminal-gray-600)] uppercase">{category}</div>
                        <div className="text-sm font-medium text-[var(--terminal-gray-900)]">{selectedInCategory.length}</div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Risk Controls */}
          <div className="terminal-card p-6 mt-6">
            <div className="flex items-center gap-3 mb-6">
              <Shield className="w-6 h-6 text-[var(--terminal-red)]" />
              <h2 className="text-xl font-semibold text-[var(--terminal-gray-900)]">Risk Management</h2>
            </div>
            <ConfigPageSection1 context={context} />
            <div className="mt-6">
              <Button
                onClick={handleRiskUpdate}
                disabled={updateConfigMutation.isPending}
                variant="terminal-danger"
              >
                {updateConfigMutation.isPending ? 'Saving...' : 'Update Risk Settings'}
              </Button>
            </div>
          </div>

          {/* Strategy Parameters */}
          <ConfigPageSection2 context={context} />

          {/* System Status and Performance */}
          <div className="terminal-card p-6 mt-6">
            <div className="flex items-center gap-3 mb-6">
              <BarChart3 className="w-6 h-6 text-[var(--terminal-light-blue)]" />
              <h2 className="text-xl font-semibold text-[var(--terminal-gray-900)]">System Status</h2>
            </div>
            <div className="space-y-4">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="p-4 bg-green-50 border border-green-200 rounded-lg"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-[var(--terminal-green)] font-medium">System Online</p>
                    <p className="text-[var(--terminal-gray-700)] text-sm">All systems operational • {selectedSymbols.length} symbols active</p>
                  </div>
                  <span className="text-xs text-[var(--terminal-gray-600)]">
                    <TimeDisplay />
                  </span>
                </div>
              </motion.div>

              {/* Configuration Status */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="p-4 bg-blue-50 border border-blue-200 rounded-lg"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-[var(--terminal-light-blue)] font-medium">Configuration Status</p>
                    <p className="text-[var(--terminal-gray-700)] text-sm">
                      Trading {selectedSymbols.length} symbols • Risk limit: ${riskConfig.dailyLossLimit}
                    </p>
                  </div>
                  <span className="text-xs text-[var(--terminal-gray-600)]">
                    Updated
                  </span>
                </div>
              </motion.div>
            </div>
          </div>
        </div>);
}
