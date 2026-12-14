'use client';


import { motion } from 'framer-motion';

import { useTradesPageState } from "./_TradesPage/useTradesPageState";
import { TradesPageSection1 } from "./_TradesPage/TradesPageSection1";
import { TradesPageSection3 } from "./_TradesPage/TradesPageSection3";
import { TradesPageSection4 } from "./_TradesPage/TradesPageSection4";
import CenteredLoader from '@/components/CenteredLoader';
export default function TradesPage() {
const context = useTradesPageState();
const { selectedTrade, modifyMode, tradesLoading }=context;
if (tradesLoading) {
    return <CenteredLoader label="Loading positions…" />;
  }
return ((
    <div className="w-full h-full overflow-x-hidden relative">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="w-full max-w-full"
      >
        {/* Header */}
        <div className="bg-[var(--card)] border-b border-[var(--terminal-gray-200)] px-6 py-4">
          <TradesPageSection1 context={context} />
        </div>

        {/* Main Content */}
        <TradesPageSection3 context={context} />
      </motion.div>

      {/* Modify Trade Modal */}
      {modifyMode && selectedTrade && (
        <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
          <TradesPageSection4 context={context} />
        </div>
      )}
    </div>
  ));
}
