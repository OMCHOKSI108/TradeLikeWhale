'use client';
import { useRouter } from 'next/navigation';



import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

import { Target, Activity, Settings } from 'lucide-react';


export function DashboardPageSection3() {
const router = useRouter();
return (<Card className="terminal-card mt-6">
            <CardHeader>
              <CardTitle className="text-[var(--terminal-gray-900)] flex items-center gap-2">
                <Settings className="w-5 h-5" />
                Quick Actions
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Button
                  variant="terminal-secondary"
                  className="h-auto p-4 justify-start"
                  onClick={() => router.push('/dashboard/strategies')}
                >
                  <div className="text-left">
                    <Target className="w-5 h-5 mb-2 text-[var(--terminal-gray-700)]" />
                    <div className="font-medium text-[var(--terminal-gray-900)]">Manage Strategies</div>
                    <div className="text-xs text-[var(--terminal-gray-600)]">Configure and activate trading strategies</div>
                  </div>
                </Button>

                <Button
                  variant="terminal-secondary"
                  className="h-auto p-4 justify-start"
                  onClick={() => router.push('/dashboard/trades')}
                >
                  <div className="text-left">
                    <Activity className="w-5 h-5 mb-2 text-[var(--terminal-gray-700)]" />
                    <div className="font-medium text-[var(--terminal-gray-900)]">Trade Management</div>
                    <div className="text-xs text-[var(--terminal-gray-600)]">Monitor and control active positions</div>
                  </div>
                </Button>

                <Button
                  variant="terminal-secondary"
                  className="h-auto p-4 justify-start"
                  onClick={() => router.push('/dashboard/config')}
                >
                  <div className="text-left">
                    <Settings className="w-5 h-5 mb-2 text-[var(--terminal-gray-700)]" />
                    <div className="font-medium text-[var(--terminal-gray-900)]">System Config</div>
                    <div className="text-xs text-[var(--terminal-gray-600)]">Adjust risk settings and parameters</div>
                  </div>
                </Button>
              </div>
            </CardContent>
          </Card>);
}
