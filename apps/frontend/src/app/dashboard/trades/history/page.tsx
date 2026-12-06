'use client';


import { useTradeHistoryPageState } from "./_TradeHistoryPage/useTradeHistoryPageState";
import { TradeHistoryPageSection6 } from "./_TradeHistoryPage/TradeHistoryPageSection6";
export default function TradeHistoryPage() {
const context = useTradeHistoryPageState();
const { isLoading }=context;
if (isLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--terminal-orange)] border-t-transparent" />
      </div>
    );
  }
return ((
    <TradeHistoryPageSection6 context={context} />
  ));
}
