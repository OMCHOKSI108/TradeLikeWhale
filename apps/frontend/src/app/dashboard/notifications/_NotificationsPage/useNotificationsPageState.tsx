'use client';

import { useState } from 'react';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '@/lib/api';

import { Notification, NotificationSettings } from "./definitions";
export function useNotificationsPageState() {
const [typeFilter, setTypeFilter] = useState<string>('all');
const [priorityFilter, setPriorityFilter] = useState<string>('all');
const [readFilter, setReadFilter] = useState<string>('unread');
const [showSettings, setShowSettings] = useState<boolean>(false);
const [selectedNotifications, setSelectedNotifications] = useState<Set<number>>(new Set());
const queryClient = useQueryClient();
const { data: notifications = [], isLoading, refetch } = useQuery({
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
const { data: settings } = useQuery({
    queryKey: ['notification-settings'],
    queryFn: async () => {
      const response = await api.get('/api/notifications/settings');
      return response.data.settings as NotificationSettings;
    }
  });
const markAsReadMutation = useMutation({
    mutationFn: (notificationIds: number[]) =>
      api.post('/api/notifications/mark-read', { notification_ids: notificationIds }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      setSelectedNotifications(new Set());
    },
  });
const deleteNotificationsMutation = useMutation({
    mutationFn: (notificationIds: number[]) =>
      api.delete('/api/notifications', { data: { notification_ids: notificationIds } }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      setSelectedNotifications(new Set());
    },
  });
const updateSettingsMutation = useMutation({
    mutationFn: (newSettings: Partial<NotificationSettings>) =>
      api.post('/api/notifications/settings', newSettings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notification-settings'] });
    },
  });
const clearAllMutation = useMutation({
    mutationFn: () => api.delete('/api/notifications/clear-all'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
    },
  });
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
return { typeFilter, setTypeFilter, priorityFilter, setPriorityFilter, readFilter, setReadFilter, showSettings, setShowSettings, selectedNotifications, setSelectedNotifications, queryClient, notifications, isLoading, refetch, settings, markAsReadMutation, deleteNotificationsMutation, updateSettingsMutation, clearAllMutation, handleToggleSelection, handleSelectAll, handleMarkSelectedAsRead, handleDeleteSelected, handleClearAll, formatDate, unreadCount };
}
