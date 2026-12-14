'use client';


import { useTradeHistoryPageState } from "./_TradeHistoryPage/useTradeHistoryPageState";
import { TradeHistoryPageSection6 } from "./_TradeHistoryPage/TradeHistoryPageSection6";
import CenteredLoader from '@/components/CenteredLoader';
export default function TradeHistoryPage() {
const context = useTradeHistoryPageState();
const { isLoading }=context;
if (isLoading) {
    return <CenteredLoader label="Loading trade history…" />;
  }
return ((
    <TradeHistoryPageSection6 context={context} />
  ));
}
