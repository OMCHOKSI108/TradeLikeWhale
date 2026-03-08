'use client';

import { motion } from 'framer-motion';
import { TrendingUp, TrendingDown, DollarSign, Activity } from 'lucide-react';

interface KPICardProps {
  title: string;
  value: string | number;
  change?: number;
  icon: React.ReactNode;
  color: string;
}

function KPICard({ title, value, change, icon, color }: KPICardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass-card p-6"
    >
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-400">{title}</p>
          <p className="text-2xl font-bold text-white mt-1">{value}</p>
          {change !== undefined && (
            <div className={`flex items-center mt-2 text-sm ${
              change >= 0 ? 'text-green-400' : 'text-red-400'
            }`}>
              {change >= 0 ? (
                <TrendingUp className="h-4 w-4 mr-1" />
              ) : (
                <TrendingDown className="h-4 w-4 mr-1" />
              )}
              {Math.abs(change)}%
            </div>
          )}
        </div>
        <div className={`p-3 rounded-lg ${color}`}>
          {icon}
        </div>
      </div>
    </motion.div>
  );
}

interface KPIGridProps {
  equity: number;
  balance: number;
  dailyPnL: number;
  activeTrades: number;
}

export default function KPIGrid({ equity, balance, dailyPnL, activeTrades }: KPIGridProps) {
  const pnlChange = ((dailyPnL / balance) * 100);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      <KPICard
        title="Equity"
        value={`$${equity.toLocaleString()}`}
        icon={<DollarSign className="h-6 w-6 text-white" />}
        color="bg-blue-500/20"
      />
      <KPICard
        title="Balance"
        value={`$${balance.toLocaleString()}`}
        icon={<DollarSign className="h-6 w-6 text-white" />}
        color="bg-green-500/20"
      />
      <KPICard
        title="Daily P&L"
        value={`$${dailyPnL.toFixed(2)}`}
        change={pnlChange}
        icon={<TrendingUp className="h-6 w-6 text-white" />}
        color={dailyPnL >= 0 ? "bg-green-500/20" : "bg-red-500/20"}
      />
      <KPICard
        title="Active Trades"
        value={activeTrades}
        icon={<Activity className="h-6 w-6 text-white" />}
        color="bg-purple-500/20"
      />
    </div>
  );
}