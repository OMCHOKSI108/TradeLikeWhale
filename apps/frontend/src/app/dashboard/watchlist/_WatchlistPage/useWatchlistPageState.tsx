'use client';

import { useState } from 'react';
import { errorMessage } from '@/lib/errors';
import {
  useAddWatchlistSymbol,
  useRemoveWatchlistSymbol,
  useSymbolSearch,
  useWatchlist,
} from '@/hooks/useWatchlist';

export function useWatchlistPageState() {
  const [searchQuery, setSearchQuery] = useState('');
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const watchlistQuery = useWatchlist();
  const { source, setSource } = watchlistQuery;
  const searchResult = useSymbolSearch(searchQuery, source);
  const addMutation = useAddWatchlistSymbol(source);
  const removeMutation = useRemoveWatchlistSymbol(source);

  const data = watchlistQuery.data;
  const pinnedSet = new Set(data?.symbols ?? []);
  const items = (data?.items ?? []).filter((item) => {
    if (!searchQuery.trim()) return true;
    const needle = searchQuery.trim().toUpperCase();
    return (
      item.symbol.toUpperCase().includes(needle) ||
      (item.broker_symbol ?? '').toUpperCase().includes(needle) ||
      (item.description ?? '').toUpperCase().includes(needle)
    );
  });

  const handleAdd = async (symbol: string) => {
    setActionError(null);
    try {
      await addMutation.mutateAsync(symbol);
    } catch (err) {
      setActionError(errorMessage(err));
    }
  };

  const handleRemove = async (symbol: string) => {
    setActionError(null);
    try {
      await removeMutation.mutateAsync(symbol);
    } catch (err) {
      setActionError(errorMessage(err));
    }
  };

  return {
    searchQuery,
    setSearchQuery,
    dropdownOpen,
    setDropdownOpen,
    actionError,
    setActionError,
    watchlistQuery,
    searchResult,
    addMutation,
    removeMutation,
    pinnedSet,
    items,
    data,
    source,
    setSource,
    handleAdd,
    handleRemove,
  };
}
