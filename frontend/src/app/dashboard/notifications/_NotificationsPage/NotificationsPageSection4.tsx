'use client';


import { motion } from 'framer-motion';

import { Badge } from '@/components/ui/badge';

import { Eye, EyeOff } from 'lucide-react';
import { NOTIFICATION_TYPES, PRIORITY_COLORS } from "./definitions";
import type { useNotificationsPageState } from "./useNotificationsPageState";

type Context = ReturnType<typeof useNotificationsPageState>;
export function NotificationsPageSection4({context}: {context: Context}) {
const { selectedNotifications, notifications, handleToggleSelection, formatDate } = context;
return (<div className="space-y-3">
              {notifications.map((notification) => {
                const typeConfig = NOTIFICATION_TYPES[notification.type] || NOTIFICATION_TYPES.system_alert;
                const IconComponent = typeConfig.icon;

                return (
                  <motion.div
                    key={notification.id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className={`p-4 rounded-lg border transition-all duration-200 hover:bg-[var(--muted)]/50 ${notification.is_read
                        ? 'border-[var(--border)] bg-[var(--muted)]/20'
                        : 'border-gray-600 bg-[var(--muted)]/40'
                      } ${selectedNotifications.has(notification.id) ? 'ring-2 ring-cyan-500/50' : ''}`}
                  >
                    <div className="flex items-start gap-4">
                      {/* Selection checkbox */}
                      <input
                        type="checkbox"
                        checked={selectedNotifications.has(notification.id)}
                        onChange={() => handleToggleSelection(notification.id)}
                        className="mt-1 rounded border-gray-600 bg-[var(--muted)]"
                      />

                      {/* Icon */}
                      <div className={`p-2 rounded-lg ${typeConfig.bg}`}>
                        <IconComponent className={`w-5 h-5 ${typeConfig.color}`} />
                      </div>

                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between mb-1">
                          <h3 className={`font-medium ${notification.is_read ? 'text-[var(--muted-foreground)]' : 'text-white'}`}>
                            {notification.title}
                          </h3>
                          <div className="flex items-center gap-2">
                            <Badge className={`text-xs ${PRIORITY_COLORS[notification.priority]} bg-transparent border-current`}>
                              {notification.priority.toUpperCase()}
                            </Badge>
                            <span className="text-xs text-[var(--muted-foreground)]">
                              {formatDate(notification.created_at)}
                            </span>
                          </div>
                        </div>

                        <p className={`text-sm ${notification.is_read ? 'text-[var(--muted-foreground)]' : 'text-gray-300'}`}>
                          {notification.message}
                        </p>

                        {/* Additional data */}
                        {notification.trade_ticket && (
                          <div className="mt-2">
                            <Badge variant="outline" className="text-xs border-gray-600 text-[var(--muted-foreground)]">
                              Ticket: {notification.trade_ticket}
                            </Badge>
                          </div>
                        )}

                        {notification.data && Object.keys(notification.data).length > 0 && (
                          <div className="mt-2 text-xs text-[var(--muted-foreground)]">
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
                          <EyeOff className="w-4 h-4 text-[var(--muted-foreground)]" />
                        ) : (
                          <Eye className="w-4 h-4 text-cyan-400" />
                        )}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>);
}
