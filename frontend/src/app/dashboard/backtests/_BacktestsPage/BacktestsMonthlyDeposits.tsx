'use client';

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import type { BacktestSummary } from '../definitions';
import { money, number, percent, tone } from '../format';

export function BacktestsMonthlyDeposits({
  summary,
  selectedMonth,
  onSelectMonth,
}: {
  summary?: BacktestSummary;
  selectedMonth: string | null;
  onSelectMonth: (month: string) => void;
}) {
  const rows = summary?.monthly ?? [];
  if (rows.length === 0) return null;

  const isAdvanced = summary?.mode === 'ADVANCED_MONTHLY_RESET';
  const resetBalance = summary?.monthly_reset_balance ?? summary?.initial_balance ?? 0;
  const chartData = rows.map((row, idx) => ({
    month: row.month,
    startBalance: Number(row.start_balance ?? resetBalance),
    endingBalance: Number(row.end_balance ?? 0),
    deposit: Number(row.deposit ?? (!isAdvanced && idx === 0 ? summary?.initial_balance ?? 0 : 0)),
    withdrawal: Number(row.withdrawal ?? 0),
  }));
  const totalDeposit = chartData.reduce((sum, item) => sum + item.deposit, 0);
  const totalWithdrawal = chartData.reduce((sum, item) => sum + item.withdrawal, 0);
  const totalPnl = rows.reduce((sum, row) => sum + Number(row.net_pnl || 0), 0);

  return (
    <section className="terminal-card min-w-0 p-5" aria-label="Monthly balance and deposits">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-medium">
            {isAdvanced
              ? `Month-by-month deposit & reset (${money(resetBalance)}/mo)`
              : 'Month-by-month balance & deposit summary'}
          </h2>
          <p className="mt-1 text-xs text-[var(--muted-foreground)]">
            {isAdvanced
              ? `Each calendar month starts at ${money(resetBalance)}. Surplus is withdrawn; shortfalls are deposited for the next month.`
              : `Initial balance ${money(summary?.initial_balance)} compounded month by month to overall balance ${money(summary?.overall_balance ?? summary?.final_balance)}.`}
          </p>
        </div>
        <div className="flex flex-wrap gap-4 text-xs">
          <span>
            Total deposits: <strong>{money(totalDeposit)}</strong>
          </span>
          {isAdvanced && (
            <span>
              Total withdrawals:{' '}
              <strong className={tone(totalWithdrawal)}>{money(totalWithdrawal)}</strong>
            </span>
          )}
          <span>
            Overall balance:{' '}
            <strong>{money(summary?.overall_balance ?? summary?.final_balance)}</strong>
          </span>
        </div>
      </div>

      <div className="mt-4 h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="month" stroke="#9CA3AF" fontSize={11} />
            <YAxis
              stroke="#9CA3AF"
              fontSize={11}
              width={80}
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
            />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            <Bar
              dataKey="endingBalance"
              name="Ending balance"
              fill="#00C4F4"
              isAnimationActive={false}
            />
            <Bar dataKey="deposit" name="Deposit" fill="#F59E0B" isAnimationActive={false} />
            {isAdvanced && (
              <Bar
                dataKey="withdrawal"
                name="Withdrawal"
                fill="#22C55E"
                isAnimationActive={false}
              />
            )}
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-[var(--text-secondary)]">
            <tr>
              <th className="p-2 font-medium">Month</th>
              <th className="p-2 text-right font-medium">
                {isAdvanced ? 'Start / Reset' : 'Start Balance'}
              </th>
              <th className="p-2 text-right font-medium">Ending Balance</th>
              <th className="p-2 text-right font-medium">Net P&amp;L</th>
              <th className="p-2 text-right font-medium">Deposit</th>
              {isAdvanced && <th className="p-2 text-right font-medium">Withdrawal</th>}
              <th className="p-2 text-right font-medium">Return</th>
              <th className="p-2 text-right font-medium">Trades</th>
              <th className="p-2 text-right font-medium">Win rate</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, idx) => {
              const depositVal = chartData[idx]?.deposit ?? 0;
              const withdrawalVal = chartData[idx]?.withdrawal ?? 0;
              const selected = selectedMonth === row.month;
              return (
                <tr
                  key={row.month}
                  onClick={() => onSelectMonth(row.month)}
                  className={`cursor-pointer border-t border-[var(--border-subtle)] transition ${
                    selected ? 'bg-[var(--muted)]' : 'hover:bg-[var(--terminal-gray-50)]'
                  }`}
                >
                  <td className="p-2 font-medium">{row.month}</td>
                  <td className="numeric p-2 text-right">{money(row.start_balance)}</td>
                  <td className="numeric p-2 text-right">{money(row.end_balance)}</td>
                  <td className={`numeric p-2 text-right ${tone(row.net_pnl)}`}>
                    {money(row.net_pnl)}
                  </td>
                  <td className="numeric p-2 text-right text-[var(--terminal-orange)]">
                    {money(depositVal)}
                  </td>
                  {isAdvanced && (
                    <td className={`numeric p-2 text-right ${tone(withdrawalVal)}`}>
                      {money(withdrawalVal)}
                    </td>
                  )}
                  <td className={`numeric p-2 text-right ${tone(row.return_pct)}`}>
                    {percent(row.return_pct)}
                  </td>
                  <td className="numeric p-2 text-right">{number(row.trades, 0)}</td>
                  <td className="numeric p-2 text-right">{percent(row.win_rate)}</td>
                </tr>
              );
            })}
          </tbody>
          <tfoot>
            <tr className="border-t-2 border-[var(--border)] font-semibold">
              <td className="p-2">Total / Overall</td>
              <td className="numeric p-2 text-right">{money(resetBalance)}</td>
              <td className="numeric p-2 text-right">
                {money(summary?.overall_balance ?? summary?.final_balance)}
              </td>
              <td className={`numeric p-2 text-right ${tone(totalPnl)}`}>{money(totalPnl)}</td>
              <td className="numeric p-2 text-right text-[var(--terminal-orange)]">
                {money(totalDeposit)}
              </td>
              {isAdvanced && (
                <td className={`numeric p-2 text-right ${tone(totalWithdrawal)}`}>
                  {money(totalWithdrawal)}
                </td>
              )}
              <td className={`numeric p-2 text-right ${tone(summary?.return_pct)}`}>
                {percent(summary?.return_pct)}
              </td>
              <td className="numeric p-2 text-right">{number(summary?.total_trades, 0)}</td>
              <td className="numeric p-2 text-right">{percent(summary?.win_rate)}</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </section>
  );
}
