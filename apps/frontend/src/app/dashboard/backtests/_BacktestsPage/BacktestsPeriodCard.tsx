'use client';

import { money, percent, tone } from '../format';
import { type StatsBucket, compactValue } from './analytics';

export function BacktestsPeriodCard({
  title,
  description,
  firstColumn,
  rows,
}: {
  title: string;
  description: string;
  firstColumn: string;
  rows: StatsBucket[];
}) {
  return (
    <section className="terminal-card min-w-0 p-5">
      <h2 className="font-medium">{title}</h2>
      <p className="mt-1 text-xs text-[var(--muted-foreground)]">{description}</p>

      {rows.length === 0 ? (
        <p className="mt-4 text-xs text-[var(--muted-foreground)]">No closed trades yet.</p>
      ) : (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[var(--text-secondary)]">
              <tr>
                <th scope="col" className="p-2 font-medium">
                  {firstColumn}
                </th>
                <th scope="col" className="p-2 text-right font-medium">
                  Net P&amp;L
                </th>
                <th scope="col" className="p-2 text-right font-medium">
                  Points
                </th>
                <th scope="col" className="p-2 text-right font-medium">
                  Trades
                </th>
                <th scope="col" className="p-2 text-right font-medium">
                  Win rate
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map(row => (
                <tr key={row.key} className="border-t border-[var(--border-subtle)]">
                  <td className="p-2 font-medium">{row.label}</td>
                  <td className={`numeric p-2 text-right ${tone(row.net)}`}>{money(row.net)}</td>
                  <td className={`numeric p-2 text-right ${tone(row.points)}`}>
                    {compactValue(row.points, 'points')}
                  </td>
                  <td className="numeric p-2 text-right">{row.trades}</td>
                  <td className="numeric p-2 text-right">{percent(row.winRate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
