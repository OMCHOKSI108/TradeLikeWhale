'use client';


import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

import { AlertTriangle, Info, TrendingUp } from 'lucide-react';
import { NotificationSettings } from "./definitions";
import type { useNotificationsPageState } from "./useNotificationsPageState";

type Context = ReturnType<typeof useNotificationsPageState>;
export function NotificationsPageSection2({context}: {context: Context}) {
const { settings, updateSettingsMutation } = context;
if (!settings) return null;
return (<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {/* Notification Types */}
                <div className="space-y-4">
                  <Label className="text-[var(--terminal-gray-700)] font-medium">Notification Types</Label>

                  <div className="space-y-3">
                    {[
                      { key: 'trade_notifications', label: 'Trade Notifications', icon: TrendingUp },
                      { key: 'risk_notifications', label: 'Risk Alerts', icon: AlertTriangle },
                      { key: 'system_notifications', label: 'System Alerts', icon: Info },
                    ].map(({ key, label, icon: Icon }) => (
                      <div key={key} className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <Icon className="w-4 h-4 text-[var(--muted-foreground)]" />
                          <span className="text-[var(--terminal-gray-700)]">{label}</span>
                        </div>
                        <input
                          type="checkbox"
                          checked={settings[key as keyof NotificationSettings] as boolean}
                          onChange={(e) => updateSettingsMutation.mutate({ [key]: e.target.checked })}
                          className="rounded border-[var(--terminal-gray-300)] bg-[var(--card)]"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* Delivery Methods */}
                <div className="space-y-4">
                  <Label className="text-[var(--terminal-gray-700)] font-medium">Delivery Methods</Label>

                  <div className="space-y-3">
                    {[
                      { key: 'email_notifications', label: 'Email Notifications' },
                      { key: 'push_notifications', label: 'Push Notifications' },
                      { key: 'sound_notifications', label: 'Sound Alerts' },
                    ].map(({ key, label }) => (
                      <div key={key} className="flex items-center justify-between">
                        <span className="text-[var(--terminal-gray-700)]">{label}</span>
                        <input
                          type="checkbox"
                          checked={settings[key as keyof NotificationSettings] as boolean}
                          onChange={(e) => updateSettingsMutation.mutate({ [key]: e.target.checked })}
                          className="rounded border-[var(--terminal-gray-300)] bg-[var(--card)]"
                        />
                      </div>
                    ))}
                  </div>
                </div>

                {/* Frequency */}
                <div className="space-y-4">
                  <Label className="text-[var(--terminal-gray-700)] font-medium">Frequency</Label>

                  <Select
                    value={settings.notification_frequency}
                    onValueChange={(value) => updateSettingsMutation.mutate({ notification_frequency: value as 'immediate' | 'hourly' | 'daily' })}
                  >
                    <SelectTrigger className="bg-[var(--card)] border-[var(--terminal-gray-300)] text-[var(--terminal-gray-900)]">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent className="bg-[var(--card)] border-[var(--terminal-gray-200)]">
                      <SelectItem value="immediate">Immediate</SelectItem>
                      <SelectItem value="hourly">Hourly Summary</SelectItem>
                      <SelectItem value="daily">Daily Summary</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>);
}
