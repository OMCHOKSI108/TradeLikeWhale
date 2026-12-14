'use client';

import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import { useBotStats } from '@/hooks/useTradeData';
import { useWatchlist } from '@/hooks/useWatchlist';

export function ManualOrderTicket() {
  const [symbol, setSymbol] = useState('BTCUSD');
  const [side, setSide] = useState<'BUY' | 'SELL'>('BUY');
  const [volume, setVolume] = useState('0.01');
  const [riskPercent, setRiskPercent] = useState('1');
  const [price, setPrice] = useState('');
  const [sl, setSl] = useState('');
  const [tp, setTp] = useState('');
  const [message, setMessage] = useState('');
  const queryClient = useQueryClient();
  const stats = useBotStats();
  const quotes = useWatchlist();
  const symbols = quotes.data?.symbols ?? quotes.data?.items.map((item) => item.symbol) ?? [];
  const quote = quotes.data?.items.find((item) => item.broker_symbol === symbol || item.symbol === symbol);
  const entry = Number(price) > 0 ? Number(price) : (side === 'BUY' ? quote?.ask : quote?.bid);
  const riskAmount = (Number(stats.data?.equity ?? stats.data?.balance ?? 0) * Number(riskPercent || 0)) / 100;
  const estimatedMargin = (entry ?? 0) * Number(volume || 0) / 100;
  const rr = (() => {
    if (!entry || !Number(sl) || !Number(tp)) return null;
    const risk = Math.abs(entry - Number(sl));
    const reward = Math.abs(Number(tp) - entry);
    return risk > 0 ? reward / risk : null;
  })();
  const order = useMutation({
    mutationFn: async () => (await api.post('/api/trades/order', {
      symbol, action: side, volume: Number(volume), stop_loss: Number(sl || 0), take_profit: Number(tp || 0),
      price: Number(price || 0),
    })).data,
    onSuccess: () => {
      setMessage('Order accepted. Positions will update shortly.');
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      queryClient.invalidateQueries({ queryKey: ['stats'] });
    },
    onError: (error: Error) => setMessage(error.message || 'Order rejected'),
  });
  return (
    <section className="terminal-card p-5 space-y-4">
      <div><h2 className="text-xl font-bold">Order Ticket</h2><p className="text-xs text-[var(--text-secondary)]">{quotes.source === 'delta' ? 'Delta Exchange real account' : 'MT5 account'} · market or pending (limit/stop) execution</p></div>
      <div className="grid grid-cols-2 gap-2">
        <button type="button" onClick={() => setSide('BUY')} className={`h-10 font-bold ${side === 'BUY' ? 'bg-[var(--trade-long)] text-white' : 'border border-[var(--trade-long)] text-[var(--trade-long)]'}`}>BUY {quote?.ask?.toFixed(2) ?? '—'}</button>
        <button type="button" onClick={() => setSide('SELL')} className={`h-10 font-bold ${side === 'SELL' ? 'bg-[var(--trade-short)] text-white' : 'border border-[var(--trade-short)] text-[var(--trade-short)]'}`}>SELL {quote?.bid?.toFixed(2) ?? '—'}</button>
      </div>
      <div className="grid gap-3 md:grid-cols-6">
        <label className="text-xs">Symbol<select value={symbol} onChange={(e) => setSymbol(e.target.value)} className="mt-1 h-9 w-full border p-2 text-sm">{symbols.map((item) => <option key={item}>{item}</option>)}</select></label>
        <label className="text-xs">Lot size<input value={volume} onChange={(e) => setVolume(e.target.value)} type="number" min="0.01" step="0.01" className="mt-1 h-9 w-full border p-2 text-sm" /></label>
        <label className="text-xs">Balance risk %<input value={riskPercent} onChange={(e) => setRiskPercent(e.target.value)} type="number" min="0.01" step="0.1" className="mt-1 h-9 w-full border p-2 text-sm" /></label>
        <label className="text-xs">Price<input value={price} onChange={(e) => setPrice(e.target.value)} type="number" step="0.01" placeholder="Market" className="mt-1 h-9 w-full border p-2 text-sm" /></label>
        <label className="text-xs">Stop Loss<input value={sl} onChange={(e) => setSl(e.target.value)} type="number" step="0.01" placeholder="optional" className="mt-1 h-9 w-full border p-2 text-sm" /></label>
        <label className="text-xs">Take Profit<input value={tp} onChange={(e) => setTp(e.target.value)} type="number" step="0.01" placeholder="optional" className="mt-1 h-9 w-full border p-2 text-sm" /></label>
      </div>
      <div className="grid grid-cols-3 gap-3 border-t pt-3 text-xs"><span>Risk budget<strong className="block text-sm">${riskAmount.toFixed(2)}</strong></span><span>Est. margin<strong className="block text-sm">${estimatedMargin.toFixed(2)}</strong></span><span>R:R<strong className="block text-sm">{rr ? `1:${rr.toFixed(2)}` : '—'}</strong></span></div>
      {message && <div role="status" className="border border-[var(--border-subtle)] bg-[var(--bg-hover)] p-2 text-xs">{message}</div>}
      <button type="button" disabled={order.isPending || !entry} onClick={() => order.mutate()} className="h-10 w-full bg-[var(--text-primary)] text-sm font-bold text-white disabled:opacity-50">{order.isPending ? 'Submitting…' : `Place ${side} ${Number(price) > 0 ? 'pending' : 'market'} order`}</button>
    </section>
  );
}
