'use client';


import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

import { Bell, Settings, Trash2, RefreshCw } from 'lucide-react';

import type { useNotificationsPageState } from "./useNotificationsPageState";

type Context = ReturnType<typeof useNotificationsPageState>;
export function NotificationsPageSection1({context}: {context: Context}) {
const { showSettings, setShowSettings, notifications, refetch, clearAllMutation, handleClearAll, unreadCount } = context;
return (<div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-[var(--terminal-gray-900)] flex items-center gap-3">
            <Bell className="w-8 h-8 text-[var(--terminal-orange)]" />
            Notifications
            {unreadCount > 0 && (
              <Badge className="bg-[var(--terminal-red)]/10 text-[var(--terminal-red)] border border-[var(--terminal-red)]/20">
                {unreadCount} unread
              </Badge>
            )}
          </h1>
          <p className="text-[var(--terminal-gray-600)]">Stay informed about trading activities and system events</p>
        </div>

        <div className="flex gap-3">
          <Button
            onClick={() => setShowSettings(!showSettings)}
            variant="terminal-secondary"
            size="sm"
          >
            <Settings className="w-4 h-4 mr-2" />
            Settings
          </Button>

          {notifications && notifications.length > 0 && (
            <Button
              onClick={handleClearAll}
              disabled={clearAllMutation.isPending}
              variant="terminal-danger"
              size="sm"
            >
              {clearAllMutation.isPending ? (
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />
              ) : (
                <Trash2 className="w-4 h-4 mr-2" />
              )}
              Clear All
            </Button>
          )}

          <Button
            onClick={() => refetch()}
            variant="terminal-secondary"
            size="sm"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>);
}
