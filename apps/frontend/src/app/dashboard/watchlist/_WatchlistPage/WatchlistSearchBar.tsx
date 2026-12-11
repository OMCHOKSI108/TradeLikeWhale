'use client';

import { useEffect, useRef } from 'react';
import { Check, Plus, Search, X } from 'lucide-react';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { SymbolIcon, classifySymbol } from '@/components/SymbolIcon';
import type { useWatchlistPageState } from './useWatchlistPageState';

type Context = ReturnType<typeof useWatchlistPageState>;

export function WatchlistSearchBar({ context }: { context: Context }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const {
    searchQuery,
    setSearchQuery,
    dropdownOpen,
    setDropdownOpen,
    searchResult,
    pinnedSet,
    addMutation,
    handleAdd,
    source,
  } = context;

  useEffect(() => {
    const onPointerDown = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setDropdownOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [setDropdownOpen]);

  const matches = searchResult.data?.symbols ?? [];
  const totalAvailable = searchResult.data?.total_available ?? matches.length;

  return (
    <div ref={containerRef} className="relative w-full max-w-xl">
      <div className="relative flex items-center">
        <Search className="w-4 h-4 text-[var(--terminal-gray-500)] absolute left-3 pointer-events-none" />
        <Input
          type="search"
          aria-label={`Search ${source.toUpperCase()} symbols`}
          placeholder={`Search available ${source.toUpperCase()} symbols...`}
          value={searchQuery}
          onFocus={() => setDropdownOpen(true)}
          onChange={(e) => {
            setSearchQuery(e.target.value);
            setDropdownOpen(true);
          }}
          className="pl-9 pr-9 h-10 bg-[var(--bg-canvas)] border-[var(--border-subtle)]"
        />
        {searchQuery && (
          <button
            type="button"
            aria-label="Clear symbol search"
            onClick={() => setSearchQuery('')}
            className="absolute right-3 text-[var(--terminal-gray-500)] hover:text-[var(--terminal-gray-900)]"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {dropdownOpen && (
        <div className="absolute left-0 right-0 top-11 z-30 bg-[var(--bg-canvas)] border border-[var(--border-strong)] max-h-80 overflow-y-auto">
          <div className="px-3 py-2 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)] flex items-center justify-between text-[11px] uppercase tracking-wider text-[var(--text-secondary)]">
            <span>Available {source.toUpperCase()} Symbols ({totalAvailable})</span>
            <button type="button" onClick={() => setDropdownOpen(false)} className="hover:text-[var(--text-primary)]">
              Close
            </button>
          </div>
          {searchResult.isLoading ? (
            <div className="p-4 text-xs text-[var(--text-secondary)]">Searching broker symbols...</div>
          ) : matches.length === 0 ? (
            <div className="p-4 text-xs text-[var(--text-secondary)]">
              No matching {source.toUpperCase()} symbols found for &ldquo;{searchQuery}&rdquo;.
            </div>
          ) : (
            <ul className="divide-y divide-[var(--border-subtle)]">
              {matches.map((symbol) => {
                const pinned = pinnedSet.has(symbol);
                const { category } = classifySymbol(symbol);
                return (
                  <li key={symbol} className="px-3 py-2 flex items-center justify-between gap-3 hover:bg-[var(--bg-hover)]">
                    <div className="flex items-center gap-3 min-w-0">
                      <SymbolIcon symbol={symbol} size={26} />
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-[var(--text-primary)] truncate numeric">{symbol}</p>
                        <p className="text-[11px] text-[var(--text-secondary)]">{category}</p>
                      </div>
                    </div>
                    <Button
                      type="button"
                      size="sm"
                      variant={pinned ? 'terminal-secondary' : 'terminal-primary'}
                      disabled={pinned || addMutation.isPending}
                      onClick={() => handleAdd(symbol)}
                      className="h-7 px-2.5 text-xs shrink-0"
                    >
                      {pinned ? (
                        <><Check className="w-3.5 h-3.5 mr-1" /> Added</>
                      ) : (
                        <><Plus className="w-3.5 h-3.5 mr-1" /> Add</>
                      )}
                    </Button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
