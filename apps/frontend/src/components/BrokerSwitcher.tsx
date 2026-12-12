'use client';

import ConnectionStatus from '@/components/ConnectionStatus';
import DeltaExchangeMark from '@/components/DeltaExchangeMark';
import { useConfig, useUpdateConfig } from '@/hooks/useTradeData';
import type { UserConfiguration } from '@/lib/domain';

export default function BrokerSwitcher() {
  const { data: config } = useConfig();
  const updateConfig = useUpdateConfig();
  const provider = config?.trading_provider ?? 'mt5';

  const switchProvider = (next: UserConfiguration['trading_provider']) => {
    if (!config || next === provider) return;
    updateConfig.mutate({ ...config, trading_provider: next });
  };

  return (
    <div className="flex flex-wrap items-center gap-2" aria-label="Broker market source">
      {provider === 'delta' ? <DeltaExchangeMark /> : <span className="flex h-5 w-5 items-center justify-center border border-[var(--terminal-gray-900)] text-xs font-bold" aria-label="MetaTrader 5">M</span>}
      <div className="flex rounded border border-[var(--terminal-gray-300)] p-0.5" role="group" aria-label="Broker">
        {(['mt5', 'delta'] as const).map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => switchProvider(value)}
            disabled={!config || updateConfig.isPending}
            aria-pressed={provider === value}
            className={`px-2 py-1 text-xs font-semibold ${provider === value
              ? 'bg-[var(--terminal-orange)] text-white'
              : 'text-[var(--terminal-gray-600)] hover:bg-[var(--terminal-gray-100)]'}`}
          >
            {value === 'mt5' ? 'MT5' : 'Delta'}
          </button>
        ))}
      </div>
      <ConnectionStatus source={provider} />
    </div>
  );
}
