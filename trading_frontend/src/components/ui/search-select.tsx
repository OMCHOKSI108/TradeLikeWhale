'use client';

import React, { useState, useRef, useEffect } from 'react';
import { Search, Plus, X } from 'lucide-react';

interface SearchSelectProps {
  options: string[];
  selectedOptions: string[];
  onAdd: (symbol: string) => void;
  onRemove: (symbol: string) => void;
  placeholder?: string;
  className?: string;
}

export function SearchSelect({
  options,
  selectedOptions,
  onAdd,
  onRemove,
  placeholder = "Search symbols...",
  className = ""
}: SearchSelectProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [highlightedIndex, setHighlightedIndex] = useState(-1);
  const searchRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const filteredOptions = options.filter(option => 
    option.toLowerCase().includes(searchTerm.toLowerCase()) &&
    !selectedOptions.includes(option)
  ).slice(0, 10); // Limit to 10 results for performance

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false);
        setHighlightedIndex(-1);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!isOpen) {
      if (e.key === 'ArrowDown' || e.key === 'Enter') {
        setIsOpen(true);
        e.preventDefault();
      }
      return;
    }

    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        setHighlightedIndex(prev => 
          prev < filteredOptions.length - 1 ? prev + 1 : prev
        );
        break;
      case 'ArrowUp':
        e.preventDefault();
        setHighlightedIndex(prev => prev > 0 ? prev - 1 : -1);
        break;
      case 'Enter':
        e.preventDefault();
        if (highlightedIndex >= 0 && highlightedIndex < filteredOptions.length) {
          handleAddSymbol(filteredOptions[highlightedIndex]);
        } else if (searchTerm && filteredOptions.includes(searchTerm.toUpperCase())) {
          handleAddSymbol(searchTerm.toUpperCase());
        }
        break;
      case 'Escape':
        e.preventDefault();
        setIsOpen(false);
        setHighlightedIndex(-1);
        break;
    }
  };

  const handleAddSymbol = (symbol: string) => {
    onAdd(symbol);
    setSearchTerm('');
    setIsOpen(false);
    setHighlightedIndex(-1);
    searchRef.current?.focus();
  };

  return (
    <div className={`relative ${className}`} ref={dropdownRef}>
      {/* Search Input */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
        <input
          ref={searchRef}
          type="text"
          value={searchTerm}
          onChange={(e) => {
            setSearchTerm(e.target.value);
            setIsOpen(true);
            setHighlightedIndex(-1);
          }}
          onFocus={() => setIsOpen(true)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          className="w-full pl-10 pr-12 py-2 border border-[#d5dbdb] rounded focus:outline-none focus:ring-2 focus:ring-[#ec7211] focus:border-transparent"
        />
        {searchTerm && (
          <button
            onClick={() => {
              if (filteredOptions.length > 0) {
                handleAddSymbol(filteredOptions[0]);
              }
            }}
            className="absolute right-2 top-1/2 transform -translate-y-1/2 p-1 text-[#ec7211] hover:bg-[#ec7211] hover:text-white rounded transition-colors"
            title="Add Symbol"
          >
            <Plus className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Dropdown */}
      {isOpen && searchTerm && (
        <div className="absolute z-50 w-full mt-1 bg-white border border-[#d5dbdb] rounded-md shadow-lg max-h-60 overflow-auto">
          {filteredOptions.length > 0 ? (
            <>
              <div className="px-3 py-2 text-xs text-[#545b64] border-b border-[#d5dbdb]">
                {filteredOptions.length} symbols found
              </div>
              {filteredOptions.map((option, index) => (
                <div
                  key={option}
                  onClick={() => handleAddSymbol(option)}
                  className={`px-3 py-2 cursor-pointer flex items-center justify-between transition-colors ${
                    index === highlightedIndex
                      ? 'bg-[#ec7211] text-white'
                      : 'hover:bg-[#f2f3f3] text-[#16191f]'
                  }`}
                >
                  <span className="font-medium">{option}</span>
                  <Plus className="w-4 h-4 opacity-60" />
                </div>
              ))}
            </>
          ) : (
            <div className="px-3 py-6 text-center text-[#545b64]">
              No symbols found matching "{searchTerm}"
            </div>
          )}
        </div>
      )}

      {/* Selected Symbols */}
      {selectedOptions.length > 0 && (
        <div className="mt-3">
          <div className="text-xs font-semibold text-[#545b64] mb-2">
            SELECTED SYMBOLS ({selectedOptions.length})
          </div>
          <div className="flex flex-wrap gap-2">
            {selectedOptions.map((symbol) => (
              <div
                key={symbol}
                className="inline-flex items-center gap-1 px-3 py-1 bg-[#ec7211] text-white text-sm rounded-full"
              >
                <span className="font-medium">{symbol}</span>
                <button
                  onClick={() => onRemove(symbol)}
                  className="ml-1 text-white hover:text-[#f2f3f3] transition-colors"
                  title={`Remove ${symbol}`}
                >
                  <X className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}