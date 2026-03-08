'use client';

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';
import {
  Bell,
  BellRing,
  Settings,
  Trash2,
  Check,
  X,
  AlertTriangle,
  Info,
  CheckCircle,
  DollarSign,
  TrendingUp,
  TrendingDown,
  RefreshCw,
  Filter,
  MoreHorizontal,
  Clock,
  Eye,
  EyeOff
} from 'lucide-react';

interface Notification {
  id: number;
  user_id: number;
  type: 'trade_opened' | 'trade_closed' | 'profit_target' | 'stop_loss' | 'risk_alert' | 'system_alert' | 'strategy_update';
  title: string;
  message: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  is_read: boolean;
  trade_ticket?: number;
  data?: Record<string, any>;
  created_at: string;
  read_at?: string;
}

interface NotificationSettings {
  trade_notifications: boolean;
  risk_notifications: boolean;
  system_notifications: boolean;
  email_notifications: boolean;
  push_notifications: boolean;
  sound_notifications: boolean;
  notification_frequency: 'immediate' | 'hourly' | 'daily';
}

const NOTIFICATION_TYPES = {
  'trade_opened': { icon: TrendingUp, color: 'text-green-400', bg: 'bg-green-500/10' },
  'trade_closed': { icon: TrendingDown, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  'profit_target': { icon: DollarSign, color: 'text-green-400', bg: 'bg-green-500/10' },
  'stop_loss': { icon: AlertTriangle, color: 'text-red-400', bg: 'bg-red-500/10' },
  'risk_alert': { icon: AlertTriangle, color: 'text-orange-400', bg: 'bg-orange-500/10' },
  'system_alert': { icon: Info, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  'strategy_update': { icon: Settings, color: 'text-purple-400', bg: 'bg-purple-500/10' },
};

const PRIORITY_COLORS = {
  'low': 'text-gray-400',
  'medium': 'text-yellow-400',
  'high': 'text-orange-400',
  'critical': 'text-red-400',
};

export default function NotificationsPage() {
  // State
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  const [readFilter, setReadFilter] = useState<string>('unread');
  const [showSettings, setShowSettings] = useState<boolean>(false);
  const [selectedNotifications, setSelectedNotifications] = useState<Set<number>>(new Set());

  const queryClient = useQueryClient();

  // Fetch notifications
  const { data: notifications, isLoading, refetch } = useQuery({
    queryKey: ['notifications', typeFilter, priorityFilter, readFilter],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (typeFilter && typeFilter !== 'all') params.append('type', typeFilter);
      if (priorityFilter && priorityFilter !== 'all') params.append('priority', priorityFilter);
      if (readFilter === 'read') params.append('is_read', 'true');
      if (readFilter === 'unread') params.append('is_read', 'false');

      const response = await api.get(`/api/notifications?${params.toString()}`);
      return response.data.notifications as Notification[];
    },
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  // Fetch notification settings
  const { data: settings } = useQuery({
    queryKey: ['notification-settings'],
    queryFn: async () => {
      const response = await api.get('/api/notifications/settings');
      return response.data.settings as NotificationSettings;
    }
  });

  // Mark as read mutation
  const markAsReadMutation = useMutation({
    mutationFn: (notificationIds: number[]) =>
      api.post('/api/notifications/mark-read', { notification_ids: notificationIds }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      setSelectedNotifications(new Set());
    },
  });

  // Delete notifications mutation
  const deleteNotificationsMutation = useMutation({
    mutationFn: (notificationIds: number[]) =>
      api.delete('/api/notifications', { data: { notification_ids: notificationIds } }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      setSelectedNotifications(new Set());
    },
  });

  // Update settings mutation
  const updateSettingsMutation = useMutation({
    mutationFn: (newSettings: Partial<NotificationSettings>) =>
      api.post('/api/notifications/settings', newSettings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-settings'] });
    },
  });

  // Clear all notifications mutation
  const clearAllMutation = useMutation({
    mutationFn: () => api.delete('/api/notifications/clear-all'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    },
  });

  // Handle notification selection
  const handleToggleSelection = (notificationId: number) => {
    const newSelected = new Set(selectedNotifications);
    if (newSelected.has(notificationId)) {
      newSelected.delete(notificationId);
    } else {
      newSelected.add(notificationId);
    }
    setSelectedNotifications(newSelected);
  };

  const handleSelectAll = () => {
    if (selectedNotifications.size === notifications?.length) {
      setSelectedNotifications(new Set());
    } else {
      setSelectedNotifications(new Set(notifications?.map(n => n.id) || []));
    }
  };

  // Handle bulk actions
  const handleMarkSelectedAsRead = () => {
    if (selectedNotifications.size > 0) {
      markAsReadMutation.mutate(Array.from(selectedNotifications));
    }
  };

  const handleDeleteSelected = () => {
    if (selectedNotifications.size > 0) {
      if (confirm(`Are you sure you want to delete ${selectedNotifications.size} notification(s)?`)) {
        deleteNotificationsMutation.mutate(Array.from(selectedNotifications));
      }
    }
  };

  const handleClearAll = () => {
    if (confirm('Are you sure you want to clear all notifications? This action cannot be undone.')) {
      clearAllMutation.mutate();
    }
  };

  // Format date
  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / (1000 * 60));
    const diffHours = Math.floor(diffMins / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  const unreadCount = notifications?.filter(n => !n.is_read).length || 0;

  if (isLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--aws-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--aws-orange)] border-t-transparent" />
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-[var(--aws-gray-900)] flex items-center gap-3">
            <Bell className="w-8 h-8 text-[var(--aws-orange)]" />
            Notifications
            {unreadCount > 0 && (
              <Badge className="bg-[var(--aws-red)]/10 text-[var(--aws-red)] border border-[var(--aws-red)]/20">
                {unreadCount} unread
              </Badge>
            )}
          </h1>
          <p className="text-[var(--aws-gray-600)]">Stay informed about trading activities and system events</p>
        </div>

        <div className="flex gap-3">
          <Button
            onClick={() => setShowSettings(!showSettings)}
            variant="aws-secondary"
            size="sm"
          >
            <Settings className="w-4 h-4 mr-2" />
            Settings
          </Button>

          {notifications && notifications.length > 0 && (
            <Button
              onClick={handleClearAll}
              disabled={clearAllMutation.isPending}
              variant="aws-danger"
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
            variant="aws-secondary"
            size="sm"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Settings Panel */}
      {showSettings && settings && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: 'auto', opacity: 1 }}
          exit={{ height: 0, opacity: 0 }}
          transition={{ duration: 0.3 }}
        >
          <Card className="aws-card">
            <CardHeader>
              <CardTitle className="text-[var(--aws-gray-900)] flex items-center gap-2">
                <Settings className="w-5 h-5" />
                Notification Settings
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {/* Notification Types */}
                <div className="space-y-4">
                  <Label className="text-[var(--aws-gray-700)] font-medium">Notification Types</Label>

                  <div className="space-y-3">
                    {[
                      { key: 'trade_notifications', label: 'Trade Notifications', icon: TrendingUp },
                      { key: 'risk_notifications', label: 'Risk Alerts', icon: AlertTriangle },
                      { key: 'system_notifications', label: 'System Alerts', icon: Info },
                    ].map(({ key, label, icon: Icon }) => (
                      <div key={key} className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <Icon className="w-4 h-4 text-gray-400" />
                          <span className="text-[var(--aws-gray-700)]">{label}</span>
                        </div>
                        <input
                          type="checkbox"
                          checked={settings[key as keyof NotificationSettings] as boolean}
                          onChange={(e) => updateSettingsMutation.mutate({ [key]: e.target.checked })}
                          className="rounded border-[var(--aws-gray-300)] bg-white"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* Delivery Methods */}
                <div className="space-y-4">
                  <Label className="text-[var(--aws-gray-700)] font-medium">Delivery Methods</Label>

                  <div className="space-y-3">
                    {[
                      { key: 'email_notifications', label: 'Email Notifications' },
                      { key: 'push_notifications', label: 'Push Notifications' },
                      { key: 'sound_notifications', label: 'Sound Alerts' },
                    ].map(({ key, label }) => (
                      <div key={key} className="flex items-center justify-between">
                        <span className="text-[var(--aws-gray-700)]">{label}</span>
                        <input
                          type="checkbox"
                          checked={settings[key as keyof NotificationSettings] as boolean}
                          onChange={(e) => updateSettingsMutation.mutate({ [key]: e.target.checked })}
                          className="rounded border-[var(--aws-gray-300)] bg-white"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* Frequency */}
                <div className="space-y-4">
                  <Label className="text-[var(--aws-gray-700)] font-medium">Frequency</Label>

                  <Select
                    value={settings.notification_frequency}
                    onValueChange={(value) => updateSettingsMutation.mutate({ notification_frequency: value as 'immediate' | 'hourly' | 'daily' })}
                  >
                    <SelectTrigger className="bg-white border-[var(--aws-gray-300)] text-[var(--aws-gray-900)]">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-white border-[var(--aws-gray-200)]">
                      <SelectItem value="immediate">Immediate</SelectItem>
                      <SelectItem value="hourly">Hourly Summary</SelectItem>
                      <SelectItem value="daily">Daily Summary</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      )}

      {/* Filters */}
      <Card className="glass-card border-0">
        <CardContent className="pt-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Type Filter */}
            <div>
              <Label className="text-gray-300">Type</Label>
              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className="bg-gray-800 border-gray-600 text-white">
                  <SelectValue placeholder="All Types" />
                </SelectTrigger>
                <SelectContent className="bg-gray-800 border-gray-600">
                  <SelectItem value="all">All Types</SelectItem>
                  <SelectItem value="trade_opened">Trade Opened</SelectItem>
                  <SelectItem value="trade_closed">Trade Closed</SelectItem>
                  <SelectItem value="profit_target">Profit Target</SelectItem>
                  <SelectItem value="stop_loss">Stop Loss</SelectItem>
                  <SelectItem value="risk_alert">Risk Alert</SelectItem>
                  <SelectItem value="system_alert">System Alert</SelectItem>
                  <SelectItem value="strategy_update">Strategy Update</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Priority Filter */}
            <div>
              <Label className="text-gray-300">Priority</Label>
              <Select value={priorityFilter} onValueChange={setPriorityFilter}>
                <SelectTrigger className="bg-gray-800 border-gray-600 text-white">
                  <SelectValue placeholder="All Priorities" />
                </SelectTrigger>
                <SelectContent className="bg-gray-800 border-gray-600">
                  <SelectItem value="all">All Priorities</SelectItem>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="critical">Critical</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Read Status Filter */}
            <div>
              <Label className="text-gray-300">Status</Label>
              <Select value={readFilter} onValueChange={setReadFilter}>
                <SelectTrigger className="bg-gray-800 border-gray-600 text-white">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-gray-800 border-gray-600">
                  <SelectItem value="all">All</SelectItem>
                  <SelectItem value="unread">Unread Only</SelectItem>
                  <SelectItem value="read">Read Only</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Bulk Actions */}
            <div className="flex items-end gap-2">
              {selectedNotifications.size > 0 && (
                <>
                  <Button
                    onClick={handleMarkSelectedAsRead}
                    disabled={markAsReadMutation.isPending}
                    size="sm"
                    variant="outline"
                    className="border-green-500/50 text-green-400 hover:bg-green-500/10"
                  >
                    <Check className="w-4 h-4" />
                  </Button>
                  <Button
                    onClick={handleDeleteSelected}
                    disabled={deleteNotificationsMutation.isPending}
                    size="sm"
                    variant="outline"
                    className="border-red-500/50 text-red-400 hover:bg-red-500/10"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </>
              )}
            </div>
          </div>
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
              <Bell className="w-16 h-16 text-gray-600 mx-auto mb-4" />
              <p className="text-gray-400">No notifications found</p>
              <p className="text-sm text-gray-500">You're all caught up!</p>
            </div>
          ) : (
            <div className="space-y-3">
              {notifications.map((notification) => {
                const typeConfig = NOTIFICATION_TYPES[notification.type] || NOTIFICATION_TYPES.system_alert;
                const IconComponent = typeConfig.icon;

                return (
                  <motion.div
                    key={notification.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`p-4 rounded-lg border transition-all duration-200 hover:bg-gray-800/50 ${notification.is_read
                        ? 'border-gray-700 bg-gray-800/20'
                        : 'border-gray-600 bg-gray-800/40'
                      } ${selectedNotifications.has(notification.id) ? 'ring-2 ring-cyan-500/50' : ''}`}
                  >
                    <div className="flex items-start gap-4">
                      {/* Selection checkbox */}
                      <input
                        type="checkbox"
                        checked={selectedNotifications.has(notification.id)}
                        onChange={() => handleToggleSelection(notification.id)}
                        className="mt-1 rounded border-gray-600 bg-gray-800"
                      />

                      {/* Icon */}
                      <div className={`p-2 rounded-lg ${typeConfig.bg}`}>
                        <IconComponent className={`w-5 h-5 ${typeConfig.color}`} />
                      </div>

                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between mb-1">
                          <h3 className={`font-medium ${notification.is_read ? 'text-gray-400' : 'text-white'}`}>
                            {notification.title}
                          </h3>
                          <div className="flex items-center gap-2">
                            <Badge className={`text-xs ${PRIORITY_COLORS[notification.priority]} bg-transparent border-current`}>
                              {notification.priority.toUpperCase()}
                            </Badge>
                            <span className="text-xs text-gray-500">
                              {formatDate(notification.created_at)}
                            </span>
                          </div>
                        </div>

                        <p className={`text-sm ${notification.is_read ? 'text-gray-500' : 'text-gray-300'}`}>
                          {notification.message}
                        </p>

                        {/* Additional data */}
                        {notification.trade_ticket && (
                          <div className="mt-2">
                            <Badge variant="outline" className="text-xs border-gray-600 text-gray-400">
                              Ticket: {notification.trade_ticket}
                            </Badge>
                          </div>
                        )}

                        {notification.data && Object.keys(notification.data).length > 0 && (
                          <div className="mt-2 text-xs text-gray-500">
                            {Object.entries(notification.data).map(([key, value]) => (
                              <span key={key} className="mr-4">
                                {key}: {String(value)}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>

                      {/* Read status */}
                      <div className="flex items-center gap-2">
                        {!notification.is_read && (
                          <div className="w-2 h-2 rounded-full bg-cyan-400"></div>
                        )}
                        {notification.is_read ? (
                          <EyeOff className="w-4 h-4 text-gray-500" />
                        ) : (
                          <Eye className="w-4 h-4 text-cyan-400" />
                        )}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
