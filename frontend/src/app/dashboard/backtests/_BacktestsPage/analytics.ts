import type { BacktestTrade } from '../definitions';

export interface StatsBucket {
  key: string;
  label: string;
  net: number;
  points: number;
  trades: number;
  wins: number;
  losses: number;
  winRate: number;
}

export interface MonthCell {
  net: number;
  points: number;
  trades: number;
}

export interface MonthMatrix {
  years: string[];
  cells: Record<string, MonthCell[]>;
}

export interface DayCell {
  key: string;
  day: number;
  net: number;
  points: number;
  trades: number;
}

export type BreakdownMetric = 'net' | 'points';

export const MONTH_LABELS = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];

export const WEEKDAY_LABELS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

function closeDate(trade: BacktestTrade): Date | null {
  const raw = trade.exit_time || trade.entry_time;
  if (!raw) return null;
  const parsed = new Date(raw.includes('T') ? raw : raw.replace(' ', 'T'));
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

export function monthKey(trade: BacktestTrade): string | null {
  const date = closeDate(trade);
  if (!date) return null;
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
}

export function capturedPoints(trade: BacktestTrade): number {
  const value = Number(trade.points);
  return Number.isFinite(value) ? value : 0;
}

function emptyBucket(key: string, label: string): StatsBucket {
  return { key, label, net: 0, points: 0, trades: 0, wins: 0, losses: 0, winRate: 0 };
}

function addTrade(bucket: StatsBucket, trade: BacktestTrade): void {
  const net = Number(trade.net_pnl) || 0;
  bucket.trades += 1;
  bucket.net += net;
  bucket.points += capturedPoints(trade);
  if (net > 0) bucket.wins += 1;
  if (net < 0) bucket.losses += 1;
}

function finish(bucket: StatsBucket): StatsBucket {
  bucket.winRate = bucket.trades ? (bucket.wins / bucket.trades) * 100 : 0;
  return bucket;
}

export function byYear(trades: BacktestTrade[]): StatsBucket[] {
  const buckets = new Map<string, StatsBucket>();
  for (const trade of trades) {
    const date = closeDate(trade);
    if (!date) continue;
    const key = String(date.getFullYear());
    const bucket = buckets.get(key) ?? emptyBucket(key, key);
    buckets.set(key, bucket);
    addTrade(bucket, trade);
  }
  return [...buckets.values()]
    .map(finish)
    .sort((left, right) => right.key.localeCompare(left.key));
}

export function byWeekday(trades: BacktestTrade[]): StatsBucket[] {
  const buckets = WEEKDAY_LABELS.map((label, index) => emptyBucket(String(index), label));
  for (const trade of trades) {
    const date = closeDate(trade);
    if (!date) continue;
    addTrade(buckets[(date.getDay() + 6) % 7], trade);
  }
  return buckets.map(finish);
}

export function byMonth(trades: BacktestTrade[]): MonthMatrix {
  const cells: Record<string, MonthCell[]> = {};
  const years = new Set<string>();
  for (const trade of trades) {
    const key = monthKey(trade);
    if (!key) continue;
    const year = key.slice(0, 4);
    years.add(year);
    const row = (cells[year] ??= Array.from({ length: 12 }, () => ({
      net: 0,
      points: 0,
      trades: 0,
    })));
    const cell = row[Number(key.slice(5, 7)) - 1];
    cell.net += Number(trade.net_pnl) || 0;
    cell.points += capturedPoints(trade);
    cell.trades += 1;
  }
  return {
    years: [...years].sort((left, right) => right.localeCompare(left)),
    cells,
  };
}

export function byDay(trades: BacktestTrade[], month: string): DayCell[] {
  const [year, monthNumber] = month.split('-').map(Number);
  if (!year || !monthNumber || monthNumber < 1 || monthNumber > 12) return [];

  const daysInMonth = new Date(year, monthNumber, 0).getDate();
  const cells = Array.from({ length: daysInMonth }, (_, index) => {
    const day = index + 1;
    return {
      key: `${month}-${String(day).padStart(2, '0')}`,
      day,
      net: 0,
      points: 0,
      trades: 0,
    };
  });
  const byKey = new Map(cells.map(cell => [cell.key, cell]));

  for (const trade of trades) {
    const date = closeDate(trade);
    if (!date) continue;
    const key = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
      date.getDate(),
    ).padStart(2, '0')}`;
    const cell = byKey.get(key);
    if (!cell) continue;
    cell.net += Number(trade.net_pnl) || 0;
    cell.points += capturedPoints(trade);
    cell.trades += 1;
  }

  return cells;
}

function compact(value: number): string {
  const magnitude = Math.abs(value);
  if (magnitude >= 1_000_000) return `${(magnitude / 1_000_000).toFixed(1)}m`;
  if (magnitude >= 1_000) return `${(magnitude / 1_000).toFixed(1)}k`;
  if (magnitude >= 10) return magnitude.toFixed(0);
  // Never round a real move down to "0.00": keep significant digits for
  // sub-0.01 values so a small negative still shows its sign and magnitude.
  if (magnitude > 0 && magnitude < 0.01) return magnitude.toPrecision(2);
  return magnitude.toFixed(2);
}

export function compactValue(value: number, metric: BreakdownMetric): string {
  const sign = value < 0 ? '-' : '';
  const body = compact(Math.abs(value));
  return metric === 'net' ? `${sign}$${body}` : `${sign}${body}pt`;
}
