'use client';

import { Switch } from '@/components/ui/switch';
import type { StrategySummary } from '@/lib/domain';

interface Props {
  strategy: StrategySummary;
  symbols: string[];
  isRunning: boolean;
  liveStatus: StrategySummary['live_status'];
  busy: boolean;
  onToggleSymbol: (symbol: string) => void;
  onToggleLive: (enabled: boolean) => void;
}

export function StrategyDeployControls({
  strategy,
  symbols,
  isRunning,
  liveStatus,
  busy,
  onToggleSymbol,
  onToggleLive,
}: Props) {
  const transitional = liveStatus === 'starting' || liveStatus === 'stopping';
  const label = liveStatus === 'running' ? 'Running / Scanning' : liveStatus === 'error' ? 'Error' : transitional ? liveStatus : 'Stopped';

  return (
    <div className="mt-auto space-y-3 border-t border-[var(--terminal-gray-200)] pt-3">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold uppercase tracking-wide text-[var(--terminal-gray-500)]">Scanning symbols</span>
          <span className="text-[11px] text-[var(--terminal-gray-500)]">{symbols.length}/{strategy.symbols?.length ?? 0}</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {(strategy.symbols ?? []).map((symbol) => {
            const on = symbols.includes(symbol);
            return (
              <button
                key={symbol}
                type="button"
                onClick={() => onToggleSymbol(symbol)}
                disabled={isRunning || transitional || busy}
                className={`rounded border px-2 py-1 font-mono text-xs transition-colors ${on ? 'border-cyan-500 bg-cyan-500/10 text-cyan-500' : 'border-[var(--terminal-gray-300)] text-[var(--terminal-gray-500)] hover:border-[var(--terminal-gray-500)]'} ${(isRunning || transitional || busy) ? 'cursor-not-allowed opacity-60' : ''}`}
              >
                {symbol}
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-bold text-[var(--terminal-gray-900)]">Live</div>
          <div className="text-[11px] text-[var(--terminal-gray-500)]">{label}</div>
        </div>
        <Switch
          aria-label={`Toggle live scanning for ${strategy.name}`}
          checked={isRunning || transitional}
          onCheckedChange={onToggleLive}
          disabled={busy || transitional}
        />
      </div>
      {strategy.live_error && <div className="text-xs text-[var(--terminal-red)]">{strategy.live_error}</div>}
    </div>
  );
}
