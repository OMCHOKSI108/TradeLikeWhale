'use client';


import React, { useCallback, useEffect, useState } from 'react';
import { Wifi, WifiOff, AlertCircle, RefreshCw } from 'lucide-react';
import api from '@/lib/api';

interface ConnectionStatusProps {
  source?: 'mt5' | 'delta';
}

interface ConnectionStatus {
  status: 'connected' | 'disconnected' | 'checking';
  lastCheck: Date;
  error?: string;
}

export default function ConnectionStatus({ source = 'mt5' }: ConnectionStatusProps) {
  const [connection, setConnection] = useState<ConnectionStatus>({
    status: 'checking',
    lastCheck: new Date(),
  });

  const checkConnection = useCallback(async () => {
    try {
      setConnection(prev => ({ ...prev, status: 'checking' }));
      const { data } = await api.get('/api/connection', { params: { source } });
      if (data?.status !== 'connected') {
        setConnection({
          status: 'disconnected',
          lastCheck: new Date(),
          error: data?.error || `${source.toUpperCase()} quote feed is stale`,
        });
        return;
      }
      setConnection({
        status: 'connected',
        lastCheck: new Date(),
      });
    } catch (error) {
      setConnection({
        status: 'disconnected',
        lastCheck: new Date(),
        error: error instanceof Error ? error.message : 'Unknown error',
      });
    }
  }, [source]);

  useEffect(() => {
    const initialCheck = window.setTimeout(() => {
      void checkConnection();
    }, 0);
    const interval = setInterval(checkConnection, 10000);
    const onRefresh = () => {
      void checkConnection();
    };
    window.addEventListener('tlw:refresh', onRefresh);
    return () => {
      window.clearTimeout(initialCheck);
      clearInterval(interval);
      window.removeEventListener('tlw:refresh', onRefresh);
    };
  }, [checkConnection]);

  const getStatusIcon = () => {
    switch (connection.status) {
      case 'connected':
        return <Wifi className="w-4 h-4 text-[var(--terminal-green)]" />;
      case 'disconnected':
        return <WifiOff className="w-4 h-4 text-[var(--terminal-red)]" />;
      case 'checking':
        return <div className="w-4 h-4 border-2 border-[var(--terminal-orange)] border-t-transparent rounded-full animate-spin" />;
      default:
        return <AlertCircle className="w-4 h-4 text-[var(--terminal-gray-500)]" />;
    }
  };

  const getStatusText = () => {
    switch (connection.status) {
      case 'connected':
        return 'Connected';
      case 'disconnected':
        return 'Not Connected';
      case 'checking':
        return 'Checking...';
      default:
        return 'Unknown';
    }
  };

  const getStatusColor = () => {
    switch (connection.status) {
      case 'connected':
        return 'text-[var(--terminal-green)]';
      case 'disconnected':
        return 'text-[var(--terminal-red)]';
      case 'checking':
        return 'text-[var(--terminal-orange)]';
      default:
        return 'text-[var(--terminal-gray-500)]';
    }
  };

  return (
    <div className="flex items-center gap-2 text-sm">
      {getStatusIcon()}
      <span className={getStatusColor()}>{getStatusText()}</span>
      <span className="text-[var(--terminal-gray-500)] text-xs">
        Last check: {connection.lastCheck.toLocaleTimeString()}
      </span>
      {connection.error && (
        <div className="group relative">
          <AlertCircle className="w-4 h-4 text-[var(--terminal-red)] cursor-help" />
          <div className="absolute bottom-full right-0 mb-2 w-48 p-2 bg-[var(--card)] border border-[var(--terminal-gray-200)] rounded-lg shadow-lg opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-50">
            <p className="text-xs text-[var(--terminal-gray-700)]">{connection.error}</p>
          </div>
        </div>
      )}
      {connection.status === 'disconnected' && (
        <button type="button" onClick={() => void checkConnection()} aria-label={`Reconnect ${source.toUpperCase()}`} className="rounded border border-[var(--terminal-gray-300)] p-1 text-[var(--terminal-gray-700)] hover:bg-[var(--terminal-gray-100)]">
          <RefreshCw className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
}
