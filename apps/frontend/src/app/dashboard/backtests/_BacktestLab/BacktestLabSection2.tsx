'use client';

import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import type { useBacktests } from '../useBacktests';
import { money, num, pct, stamp, tone } from '../format';

type Context = ReturnType<typeof useBacktests>;

function Metric({
  label,
  value,
  sign,
  hint,
}: {
  label: string;
  value: string;
  sign?: number | null;
  hint?: string;
}) {
  return (
    <div className="border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
      <div className="text-[10px] uppercase tracking-[0.06em] text-[var(--text-muted)]">
        {label}
      </div>
      <div className={`numeric mt-1 text-lg font-semibold ${tone(sign)}`}>{value}</div>
      {hint ? (
        <div className="mt-1 text-[11px] text-[var(--text-secondary)]">{hint}</div>
      ) : null}
    </div>
  );
}

export function BacktestLabSection2({ context }: { context: Context }) {
  const { detail } = context;
  const run = detail.data;

  if (detail.isLoading) {
    return (
      <Card className="terminal-card">
        <CardContent className="flex items-center gap-3 py-10 text-sm text-[var(--text-secondary)]">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-[var(--terminal-orange)] border-t-transparent" />
          Loading the stored run…
        </CardContent>
      </Card>
    );
  }

  if (!run) {
    return (
      <Card className="terminal-card">
        <CardContent className="py-10 text-center text-sm text-[var(--text-secondary)]">
          Pick a stored backtest above, or run a new one, to load its full breakdown.
        </CardContent>
      </Card>
    );
  }

  const { manifest, summary, equity } = run;
  const net = summary.net_profit;

  return (
    <div className="space-y-4">
      <Card className="terminal-card">
        <CardHeader className="pb-2">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <CardTitle className="text-lg text-[var(--terminal-gray-900)]">
                {manifest.strategy}
              </CardTitle>
              <p className="mt-1 text-xs text-[var(--text-secondary)]">
                {manifest.symbol} · {manifest.timeframe} · preset <code>{manifest.preset}</code> ·
                stored {stamp(manifest.created_at)}
              </p>
              <p className="text-xs text-[var(--text-secondary)]">
                Data {stamp(summary.data_start)} → {stamp(summary.data_end)} ·{' '}
                {summary.rows.toLocaleString()} bars · {summary.skipped} entries skipped
              </p>
              {summary.rules?.weekend_handling ? (
                <p className="text-xs text-[var(--text-secondary)]">
                  Rule: {summary.rules.weekend_handling}
                  {summary.rules.no_trade_weekdays?.length
                    ? ` (weekdays ${summary.rules.no_trade_weekdays.join(', ')}, UTC)`
                    : ''}
                </p>
              ) : null}
            </div>
            <div className="text-right">
              <div className={`numeric text-2xl font-bold ${tone(net)}`}>{money(net)}</div>
              <div className={`numeric text-xs ${tone(net)}`}>
                {pct(summary.return_pct)} on {money(summary.initial_balance, 0)} →{' '}
                {money(summary.final_balance, 0)}
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="mb-2 flex items-center gap-4 text-[11px] text-[var(--text-secondary)]">
            <span className="inline-flex items-center gap-1">
              <span className="inline-block h-2 w-2 bg-[#0f766e]" /> Equity
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="inline-block h-2 w-2 bg-[#52525b]" /> Balance
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="inline-block h-2 w-2 bg-[#be123c]" /> Drawdown
            </span>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={equity} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
                <defs>
                  <linearGradient id="btEquity" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#0f766e" stopOpacity={0.28} />
                    <stop offset="100%" stopColor="#0f766e" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="btDrawdown" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#be123c" stopOpacity={0.05} />
                    <stop offset="100%" stopColor="#be123c" stopOpacity={0.3} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#e4e4e7" strokeDasharray="2 4" vertical={false} />
                <XAxis
                  dataKey="time"
                  tick={{ fontSize: 10, fill: '#a1a1aa' }}
                  tickFormatter={value => String(value).slice(0, 10)}
                  minTickGap={48}
                  tickLine={false}
                />
                <YAxis
                  yAxisId="price"
                  tick={{ fontSize: 10, fill: '#a1a1aa' }}
                  tickFormatter={value => `$${Math.round(Number(value) / 1000)}k`}
                  width={46}
                  tickLine={false}
                  domain={['auto', 'auto']}
                />
                <YAxis
                  yAxisId="dd"
                  orientation="right"
                  tick={{ fontSize: 10, fill: '#a1a1aa' }}
                  tickFormatter={value => `${Number(value).toFixed(0)}%`}
                  width={40}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    background: '#fafafa',
                    border: '1px solid #e4e4e7',
                    fontSize: 11,
                    fontFamily: 'var(--font-mono)',
                  }}
                  labelFormatter={value => stamp(String(value))}
                  formatter={(value, name) => {
                    const key = String(name);
                    if (key === 'Drawdown') return [pct(Number(value)), 'Drawdown'];
                    return [money(Number(value)), key];
                  }}
                />
                <ReferenceLine yAxisId="dd" y={0} stroke="#e4e4e7" />
                <Area
                  yAxisId="dd"
                  type="monotone"
                  dataKey="drawdown_pct"
                  name="Drawdown"
                  stroke="#be123c"
                  strokeWidth={1}
                  fill="url(#btDrawdown)"
                  dot={false}
                  isAnimationActive={false}
                />
                <Area
                  yAxisId="price"
                  type="monotone"
                  dataKey="equity"
                  name="Equity"
                  stroke="#0f766e"
                  strokeWidth={1.6}
                  fill="url(#btEquity)"
                  dot={false}
                  isAnimationActive={false}
                />
                <Area
                  yAxisId="price"
                  type="stepAfter"
                  dataKey="balance"
                  name="Balance"
                  stroke="#52525b"
                  strokeWidth={1}
                  fill="transparent"
                  dot={false}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      <Card className="terminal-card">
        <CardHeader className="pb-2">
          <CardTitle className="text-sm uppercase tracking-[0.06em] text-[var(--text-secondary)]">
            Whole result
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <Metric label="Net profit" value={money(net)} sign={net} hint={`${pct(summary.return_pct)} return`} />
            <Metric
              label="Profit factor"
              value={num(summary.profit_factor, 3)}
              sign={summary.profit_factor - 1}
              hint={`${money(summary.gross_profit, 0)} / ${money(summary.gross_loss, 0)}`}
            />
            <Metric
              label="Max drawdown"
              value={money(summary.max_drawdown)}
              sign={summary.max_drawdown}
              hint={`${pct(summary.max_drawdown_pct)} peak→trough`}
            />
            <Metric
              label="Win rate"
              value={pct(summary.win_rate)}
              hint={`${summary.wins}W / ${summary.losses}L of ${summary.total_trades}`}
            />
            <Metric
              label="Expectancy"
              value={money(summary.expectancy)}
              sign={summary.expectancy}
              hint={`${num(summary.total_r)}R total · ${num(summary.avg_bars_held, 1)} bars avg`}
            />
            <Metric
              label="Sharpe"
              value={num(summary.sharpe)}
              sign={summary.sharpe}
              hint={`${pct(summary.exposure_pct)} time in market`}
            />
            <Metric
              label="Avg win / loss"
              value={`${money(summary.avg_win)} / ${money(summary.avg_loss)}`}
              hint={`payoff ${num(summary.avg_win / Math.abs(summary.avg_loss || 1))}`}
            />
            <Metric
              label="Best / worst trade"
              value={`${money(summary.best_trade)} / ${money(summary.worst_trade)}`}
            />
            <Metric
              label="Positive months"
              value={`${summary.positive_months} / ${summary.total_months}`}
              sign={summary.positive_months - summary.total_months / 2}
            />
            <Metric
              label="Max losing streak"
              value={`${summary.max_losing_streak} trades`}
              sign={-1}
              hint={money(summary.max_losing_streak_pnl)}
            />
            <Metric
              label="Max winning streak"
              value={`${summary.max_winning_streak} trades`}
              sign={1}
            />
            <Metric label="Commission" value={money(summary.commission)} hint="modelled cost" />
          </div>
          <p className="mt-3 text-[11px] text-[var(--text-secondary)]">
            Drawdown window: {stamp(summary.max_drawdown_peak)} → {stamp(summary.max_drawdown_trough)}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
