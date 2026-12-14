'use client';

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import type { EquityPoint } from '../definitions';
import { money } from '../format';

export function BacktestsEquityChart({ points }: { points: EquityPoint[] }) {
  return (
    <section className="terminal-card min-w-0 p-5">
      <div className="flex items-center justify-between gap-3">
        <h2 className="font-medium">Equity curve</h2>
        <span className="text-xs text-[var(--muted-foreground)]">{points.length} points</span>
      </div>
      {points.length === 0 ? (
        <p className="mt-4 text-sm text-[var(--muted-foreground)]">No equity points stored.</p>
      ) : (
        <div className="mt-4 h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={points} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="simpleEquity" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00C4F4" stopOpacity={0.7} />
                  <stop offset="95%" stopColor="#00C4F4" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis
                dataKey="time"
                stroke="#9CA3AF"
                fontSize={11}
                minTickGap={48}
                tickFormatter={value => new Date(String(value)).toLocaleDateString()}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                width={80}
                domain={['auto', 'auto']}
                tickFormatter={value => money(Number(value))}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1F2937',
                  border: '1px solid #374151',
                  borderRadius: '6px',
                  color: '#F9FAFB',
                }}
                formatter={value => money(Number(value))}
                labelFormatter={value => new Date(String(value)).toLocaleString()}
              />
              <Area
                type="monotone"
                dataKey="equity"
                stroke="#00C4F4"
                fill="url(#simpleEquity)"
                dot={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  );
}
