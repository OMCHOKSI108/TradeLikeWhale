'use client';


import { motion } from 'framer-motion';

import { SYMBOL_COUNT } from '@/lib/symbols';
import { Settings } from 'lucide-react';

import { useConfigPageState } from "./_ConfigPage/useConfigPageState";
import { ConfigPageSection3 } from "./_ConfigPage/ConfigPageSection3";
export default function ConfigPage() {
const context = useConfigPageState();
const { currentConfig }=context;
if (!currentConfig) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--terminal-orange)] border-t-transparent"></div>
      </div>
    );
  }
return ((
    <div className="w-full h-full overflow-x-hidden">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="w-full max-w-full">
        <div className="bg-[var(--card)] border-b border-[var(--terminal-gray-200)] px-6 py-4">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
                <Settings className="w-8 h-8 text-[var(--terminal-orange)]" />
                Bot Configuration
              </h1>
              <p className="text-[var(--terminal-gray-600)] mt-1">Symbols, risk settings, and strategy parameters</p>
            </div>
            <div className="terminal-card px-4 py-3">
              <div className="text-xs text-[var(--terminal-gray-600)]">Available Symbols</div>
              <div className="text-sm font-mono text-[var(--terminal-light-blue)]">{SYMBOL_COUNT.toLocaleString()}</div>
            </div>
          </div>
        </div>

        <ConfigPageSection3 context={context} />
      </motion.div>
    </div>
  ));
}
