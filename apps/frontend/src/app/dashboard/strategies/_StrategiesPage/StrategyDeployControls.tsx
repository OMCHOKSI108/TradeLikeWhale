'use client';

import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Play, CheckCircle, ShieldOff } from 'lucide-react';

import type { StrategySummary } from '@/lib/domain';

interface Props {
  strategy: StrategySummary;
  symbols: string[];
  isActive: boolean;
  isDeployed: boolean;
  isRunning: boolean;
  isAnotherRunning: boolean;
  busy: boolean;
  selected: boolean;
  showFlatten: boolean;
  flattenPending: boolean;
  activatePending: boolean;
  onToggleSymbol: (symbol: string) => void;
  onDeploy: (enabled: boolean) => void;
  onFlatten: () => void;
  onSelect: () => void;
}

export function StrategyDeployControls({
  strategy,
  symbols,
  isActive,
  isDeployed,
  isRunning,
  isAnotherRunning,
  busy,
  selected,
  showFlatten,
  flattenPending,
  activatePending,
  onToggleSymbol,
  onDeploy,
  onFlatten,
  onSelect,
}: Props) {
  return (
    <div className="mt-auto pt-3 space-y-3 border-t border-[var(--terminal-gray-200)]">
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold text-[var(--terminal-gray-500)] uppercase tracking-wide">
            Deploy symbols
          </span>
          <span className="text-[11px] text-[var(--terminal-gray-500)]">
            {symbols.length}/{strategy.symbols?.length ?? 0}
          </span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {(strategy.symbols ?? []).map((symbol: string) => {
            const on = symbols.includes(symbol);
            return (
              <button
                key={symbol}
                type="button"
                onClick={() => onToggleSymbol(symbol)}
                disabled={isDeployed || busy}
                className={`px-2 py-1 rounded text-xs font-mono border transition-colors ${
                  on
                    ? 'bg-cyan-500/10 border-cyan-500 text-cyan-500'
                    : 'border-[var(--terminal-gray-300)] text-[var(--terminal-gray-500)] hover:border-[var(--terminal-gray-500)]'
                } ${(isDeployed || busy) ? 'opacity-60 cursor-not-allowed' : ''}`}
              >
                {symbol}
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-bold text-[var(--terminal-gray-900)]">
            Live deployment
          </div>
          <div className="text-[11px] text-[var(--terminal-gray-500)]">
            {isRunning
              ? 'Entries are live on MT5'
              : isDeployed
                ? 'Worker starting — entries gated'
                : 'Off — no new entries'}
          </div>
        </div>
        <Switch
          checked={isDeployed}
          onCheckedChange={onDeploy}
          disabled={busy || isAnotherRunning}
        />
      </div>

      {showFlatten && (
        <Button
          variant="outline"
          onClick={onFlatten}
          disabled={flattenPending}
          className="w-full border-[var(--terminal-red)] text-[var(--terminal-red)] hover:bg-[var(--terminal-red)]/5"
        >
          <ShieldOff className="w-4 h-4 mr-2" />
          Flatten positions
        </Button>
      )}

      <Button
        variant={isActive ? 'outline' : 'terminal-primary'}
        onClick={onSelect}
        disabled={isActive || isDeployed || activatePending}
        className={`w-full ${isActive ? 'border-[var(--terminal-green)] text-[var(--terminal-green)] hover:bg-[var(--terminal-green)]/5 hover:text-[var(--terminal-green)]' : ''}`}
      >
        {activatePending && selected ? (
          <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
        ) : isActive ? (
          <>
            <CheckCircle className="w-4 h-4 mr-2" />
            Selected Strategy
          </>
        ) : (
          <>
            <Play className="w-4 h-4 mr-2" />
            Select Strategy
          </>
        )}
      </Button>
    </div>
  );
}
