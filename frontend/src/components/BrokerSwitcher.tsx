'use client';

import ConnectionStatus from '@/components/ConnectionStatus';
import { useConfig, useUpdateConfig } from '@/hooks/useTradeData';
import type { UserConfiguration } from '@/lib/domain';
import Image from 'next/image';

const MT5_LOGO_URL = 'https://upload.wikimedia.org/wikipedia/commons/f/fa/MetaTrader_5_Clear_240px.png';
const DELTA_LOGO_URL = 'https://canada1.discourse-cdn.com/flex004/uploads/deltaexchange/original/1X/e090433b68c9cdc697399924d0261ab7b633ee44.png';

function DeltaExchangeMark() {
  return <Image src={DELTA_LOGO_URL} alt="Delta Exchange" width={20} height={20} unoptimized />;
}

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
      {provider === 'delta' ? (
        <DeltaExchangeMark />
      ) : (
        <Image src={MT5_LOGO_URL} alt="MetaTrader 5" width={20} height={20} unoptimized />
      )}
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
