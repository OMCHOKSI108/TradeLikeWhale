'use client';


import { Button } from '@/components/ui/button';

import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

import { Trash2, Check } from 'lucide-react';

import type { useNotificationsPageState } from "./useNotificationsPageState";

type Context = ReturnType<typeof useNotificationsPageState>;
export function NotificationsPageSection3({context}: {context: Context}) {
const { typeFilter, setTypeFilter, priorityFilter, setPriorityFilter, readFilter, setReadFilter, selectedNotifications, markAsReadMutation, deleteNotificationsMutation, handleMarkSelectedAsRead, handleDeleteSelected } = context;
return (<div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Type Filter */}
            <div>
              <Label className="text-[var(--terminal-gray-900)] font-medium">Type</Label>
              <Select value={typeFilter} onValueChange={setTypeFilter}>
                <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                  <SelectValue className="text-[var(--terminal-gray-700)]" placeholder="All Types" />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)] text-[var(--terminal-gray-900)]">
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
              <Label className="text-[var(--terminal-gray-900)] font-medium">Priority</Label>
              <Select value={priorityFilter} onValueChange={setPriorityFilter}>
                <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                  <SelectValue className="text-[var(--terminal-gray-700)]" placeholder="All Priorities" />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)] text-[var(--terminal-gray-900)]">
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
              <Label className="text-[var(--terminal-gray-900)] font-medium">Status</Label>
              <Select value={readFilter} onValueChange={setReadFilter}>
                <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                  <SelectValue className="text-[var(--terminal-gray-700)]" />
                </SelectTrigger>
                <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)] text-[var(--terminal-gray-900)]">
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
          </div>);
}
