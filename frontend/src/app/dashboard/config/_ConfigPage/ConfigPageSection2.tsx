'use client';


import { StrategyParamsEditor } from '@/components/StrategyParamsEditor';

import { Label } from '@/components/ui/label';

import type { useConfigPageState } from "./useConfigPageState";

type Context = ReturnType<typeof useConfigPageState>;
export function ConfigPageSection2({context}: {context: Context}) {
const { selectedSymbols, paramsScope, setParamsScope, updateConfigMutation, getScopedParams, setScopedParams, handleStrategyUpdate } = context;
return (<div className="terminal-card p-6 mt-6">
            <h2 className="text-xl font-semibold text-[var(--terminal-gray-900)] mb-6">Advanced Strategy Parameters</h2>
            <p className="text-[var(--terminal-yellow)] text-sm mb-4">
              ⚠️ Warning: Changes apply immediately while bot is running. Only modify if you understand technical analysis.
            </p>

            <div className="mb-6">
              <Label className="text-[var(--terminal-gray-700)]">Edit Parameters For</Label>
              <div className="mt-2 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setParamsScope('global')}
                  className={`px-3 py-2 rounded border text-sm transition-colors ${
                    paramsScope === 'global'
                      ? 'bg-[var(--terminal-orange)]/10 border-[var(--terminal-orange)]/20 text-[var(--terminal-orange)]'
                      : 'bg-[var(--card)] border-[var(--terminal-gray-200)] text-[var(--terminal-gray-700)] hover:bg-[var(--terminal-gray-50)]'
                  }`}
                >
                  Global
                </button>

                {selectedSymbols.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => setParamsScope(s)}
                    className={`px-3 py-2 rounded border text-sm transition-colors ${
                      paramsScope === s
                        ? 'bg-[var(--terminal-orange)]/10 border-[var(--terminal-orange)]/20 text-[var(--terminal-orange)]'
                        : 'bg-[var(--card)] border-[var(--terminal-gray-200)] text-[var(--terminal-gray-700)] hover:bg-[var(--terminal-gray-50)]'
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
              <p className="mt-2 text-xs text-[var(--terminal-gray-600)]">
                Global params apply to all symbols. Symbol-specific params override global values for that symbol.
              </p>
            </div>

            <StrategyParamsEditor
              params={getScopedParams()}
              onChange={setScopedParams}
              onSave={handleStrategyUpdate}
              isLoading={updateConfigMutation.isPending}
            />
          </div>);
}
