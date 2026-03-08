'use client';

import React, { useEffect, useState } from 'react';
import { Wifi, WifiOff, AlertCircle } from 'lucide-react';
import { checkApiHealth } from '@/lib/api';

interface ConnectionStatus {
  status: 'connected' | 'disconnected' | 'checking';
  lastCheck: Date;
  error?: string;
}

export default function ConnectionStatus() {
  const [connection, setConnection] = useState<ConnectionStatus>({
    status: 'checking',
    lastCheck: new Date(),
  });

  useEffect(() => {
    const checkConnection = async () => {
      try {
        setConnection(prev => ({ ...prev, status: 'checking' }));
        await checkApiHealth();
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
    };

    // Initial check
    checkConnection();

    // Set up periodic health checks
    const interval = setInterval(checkConnection, 30000); // Check every 30 seconds

    return () => clearInterval(interval);
  }, []);

  const getStatusIcon = () => {
    switch (connection.status) {
      case 'connected':
        return <Wifi className="w-4 h-4 text-[var(--aws-green)]" />;
      case 'disconnected':
        return <WifiOff className="w-4 h-4 text-[var(--aws-red)]" />;
      case 'checking':
        return <div className="w-4 h-4 border-2 border-[var(--aws-orange)] border-t-transparent rounded-full animate-spin" />;
      default:
        return <AlertCircle className="w-4 h-4 text-[var(--aws-gray-500)]" />;
    }
  };

  const getStatusText = () => {
    switch (connection.status) {
      case 'connected':
        return 'Connected';
      case 'disconnected':
        return 'Disconnected';
      case 'checking':
        return 'Checking...';
      default:
        return 'Unknown';
    }
  };

  const getStatusColor = () => {
    switch (connection.status) {
      case 'connected':
        return 'text-[var(--aws-green)]';
      case 'disconnected':
        return 'text-[var(--aws-red)]';
      case 'checking':
        return 'text-[var(--aws-orange)]';
      default:
        return 'text-[var(--aws-gray-500)]';
    }
  };

  return (
    <div className="flex items-center gap-2 text-sm">
      {getStatusIcon()}
      <span className={getStatusColor()}>{getStatusText()}</span>
      <span className="text-[var(--aws-gray-500)] text-xs">
        Last check: {connection.lastCheck.toLocaleTimeString()}
      </span>
      {connection.error && (
        <div className="group relative">
          <AlertCircle className="w-4 h-4 text-[var(--aws-red)] cursor-help" />
          <div className="absolute bottom-full right-0 mb-2 w-48 p-2 bg-white border border-[var(--aws-gray-200)] rounded-lg shadow-lg opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-50">
            <p className="text-xs text-[var(--aws-gray-700)]">{connection.error}</p>
          </div>
        </div>
      )}
    </div>
  );
}
