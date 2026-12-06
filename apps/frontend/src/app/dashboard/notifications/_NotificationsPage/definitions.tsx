'use client';


import { Settings, AlertTriangle, Info, DollarSign, TrendingUp, TrendingDown } from 'lucide-react';
export interface Notification {
  id: number;
  user_id: number;
  type: 'trade_opened' | 'trade_closed' | 'profit_target' | 'stop_loss' | 'risk_alert' | 'system_alert' | 'strategy_update';
  title: string;
  message: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  is_read: boolean;
  trade_ticket?: number;
  data?: Record<string, unknown>;
  created_at: string;
  read_at?: string;
}

export interface NotificationSettings {
  trade_notifications: boolean;
  risk_notifications: boolean;
  system_notifications: boolean;
  email_notifications: boolean;
  push_notifications: boolean;
  sound_notifications: boolean;
  notification_frequency: 'immediate' | 'hourly' | 'daily';
}

export const NOTIFICATION_TYPES = {
  'trade_opened': { icon: TrendingUp, color: 'text-green-400', bg: 'bg-green-500/10' },
  'trade_closed': { icon: TrendingDown, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  'profit_target': { icon: DollarSign, color: 'text-green-400', bg: 'bg-green-500/10' },
  'stop_loss': { icon: AlertTriangle, color: 'text-red-400', bg: 'bg-red-500/10' },
  'risk_alert': { icon: AlertTriangle, color: 'text-orange-400', bg: 'bg-orange-500/10' },
  'system_alert': { icon: Info, color: 'text-blue-400', bg: 'bg-blue-500/10' },
  'strategy_update': { icon: Settings, color: 'text-purple-400', bg: 'bg-purple-500/10' },
};

export const PRIORITY_COLORS = {
  'low': 'text-[var(--muted-foreground)]',
  'medium': 'text-yellow-400',
  'high': 'text-orange-400',
  'critical': 'text-red-400',
};