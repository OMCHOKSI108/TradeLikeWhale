'use client';


import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

import { Bell, BellRing, Settings } from 'lucide-react';

import type { useNotificationsPageState } from "./useNotificationsPageState";
import { NotificationsPageSection1 } from "./NotificationsPageSection1";
import { NotificationsPageSection2 } from "./NotificationsPageSection2";
import { NotificationsPageSection3 } from "./NotificationsPageSection3";
import { NotificationsPageSection4 } from "./NotificationsPageSection4";
type Context = ReturnType<typeof useNotificationsPageState>;
export function NotificationsPageSection5({context}: {context: Context}) {
const { showSettings, selectedNotifications, notifications, settings, handleSelectAll } = context;
return (<motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <NotificationsPageSection1 context={context} />

      {/* Settings Panel */}
      {showSettings && settings && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: 'auto', opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          transition={{ duration: 0.3 }}
        >
          <Card className="terminal-card">
            <CardHeader>
              <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                <Settings className="w-5 h-5" />
                Notification Settings
              </CardTitle>
            </CardHeader>
            <CardContent>
              <NotificationsPageSection2 context={context} />
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Filters */}
      <Card className="glass-card border-0">
        <CardContent className="pt-6">
          <NotificationsPageSection3 context={context} />
        </CardContent>
      </Card>

      {/* Notifications List */}
      <Card className="glass-card border-0">
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-white flex items-center gap-2">
              <BellRing className="w-5 h-5" />
              Recent Notifications ({notifications?.length || 0})
            </CardTitle>

            {notifications && notifications.length > 0 && (
              <Button
                onClick={handleSelectAll}
                variant="outline"
                size="sm"
                className="border-gray-600 text-gray-300 hover:bg-gray-700/50"
              >
                {selectedNotifications.size === notifications.length ? 'Deselect All' : 'Select All'}
              </Button>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {!notifications || notifications.length === 0 ? (
            <div className="text-center py-8">
              <Bell className="w-16 h-16 text-[var(--muted-foreground)] mx-auto mb-4" />
              <p className="text-[var(--muted-foreground)]">No notifications found</p>
              <p className="text-sm text-[var(--muted-foreground)]">You&apos;re all caught up!</p>
            </div>
          ) : (
            <NotificationsPageSection4 context={context} />
          )}
        </CardContent>
      </Card>
    </motion.div>);
}
