# ETF, momentum/volatility and big-move strategy research

Status: **research-only**. This bundle preserves the exact original research source.
It is not advertised as a worker-executable or broker-validated strategy.

## Architecture and logic

The notebook is the authoritative specification for its data transformations, entry
conditions, exits, sizing assumptions, and simulation. `default.json` records its
source path, definitions, architecture, and source digest. `implementation.py` is a
read-only reference adapter; it does not execute cells or load serialized models.

Definitions: build_date_chunks, calc_rsi, assign_cause, RSI, ATR, VWAP_IND, VolMA, BarRange, RollMove, BigMoveMomentumRider.

Canonical notebook: `research/notebooks/experiments/AlgorithmicStrategies/NIFTY50_5min_BigMove_Strategy.ipynb`.

## Preserved implementation

```python
import os, warnings, time, datetime
warnings.filterwarnings('ignore')

import numpy  as np
import pandas as pd
pd.set_option('display.float_format', '{:.2f}'.format)

import matplotlib.pyplot  as plt
import matplotlib.ticker  as mtick
import matplotlib.dates   as mdates
from   matplotlib.gridspec import GridSpec
import seaborn             as sns
import yfinance            as yf

from backtesting      import Backtest, Strategy
from backtesting.test import SMA

for d in ['data', 'trades', 'plots', 'data/nifty5m']:
    os.makedirs(d, exist_ok=True)

# ── Constants ────────────────────────────────────────────────────────────
SYMBOL     = '^NSEI'
INTERVAL   = '5m'
MOVE_LOW   = 50
MOVE_HIGH  = 60
MASTER_CSV = 'data/NIFTY50_5m_master.csv'
CACHE_DIR  = 'data/nifty5m'

print('Folders ready.')
print(f'Symbol: {SYMBOL}  |  Interval: {INTERVAL}  |  Move: {MOVE_LOW}-{MOVE_HIGH} pts')

# ════════════════════════════════════════════════════════════════════
#  SECTION 1 — DOWNLOAD  (5m, 58-day chunks, cached)
# ════════════════════════════════════════════════════════════════════

CHUNK_DAYS = 58          # stay safely under the 60-day API limit
YEARS_BACK = 2           # yfinance 5m realistically goes back ~2 years

def build_date_chunks(years_back=YEARS_BACK, chunk_days=CHUNK_DAYS):
    """Return list of (start_str, end_str) date pairs, newest first."""
    end   = datetime.date.today()
    start = end - datetime.timedelta(days=365 * years_back)
    chunks = []
    cur = start
    while cur < end:
        nxt = min(cur + datetime.timedelta(days=chunk_days), end)
        chunks.append((cur.strftime('%Y-%m-%d'), nxt.strftime('%Y-%m-%d')))
        cur = nxt
    return chunks

# ── Load from master CSV if it already exists ─────────────────────
if os.path.exists(MASTER_CSV):
    print(f'Found cached master CSV → loading: {MASTER_CSV}')
    df1m = pd.read_csv(MASTER_CSV, index_col=0, parse_dates=True)
    if df1m.index.tz is not None:
        df1m.index = df1m.index.tz_localize(None)
    print(f'  Rows : {len(df1m):,}')
    print(f'  Range: {df1m.index[0]}  →  {df1m.index[-1]}')

else:
    # ── Download in chunks ────────────────────────────────────────
    chunks = build_date_chunks()
    print(f'Downloading {SYMBOL} at {INTERVAL} in {len(chunks)} chunks…')
    print('(Each chunk = 58 days; yfinance 5m limit = 60 days)')
    print('-' * 55)

    frames = []
    skipped = 0

    for i, (s, e) in enumerate(chunks):
        tag        = f'{s}_{e}'
        chunk_file = f'{CACHE_DIR}/chunk_{tag}.csv'

        # Use cached chunk if available
        if os.path.exists(chunk_file):
            tmp = pd.read_csv(chunk_file, index_col=0, parse_dates=True)
            if not tmp.empty:
                frames.append(tmp)
            print(f'  [{i+1:>3}/{len(chunks)}] {s} → {e}  cached  ({len(tmp):>5} rows)')
            continue

        # Download fresh
        try:
            tmp = yf.download(
                SYMBOL,
                start    = s,
                end      = e,
                interval = INTERVAL,
                progress = False,
                auto_adjust = True
            )

            # Flatten MultiIndex columns (yfinance >= 0.2.x)
            if isinstance(tmp.columns, pd.MultiIndex):
                tmp.columns = tmp.columns.get_level_values(0)

            # Keep only OHLCV
            tmp = tmp[['Open','High','Low','Close','Volume']].dropna()

            # Strip timezone for consistency
            if tmp.index.tz is not None:
                tmp.index = tmp.index.tz_localize(None)

            if tmp.empty:
                print(f'  [{i+1:>3}/{len(chunks)}] {s} → {e}  EMPTY (outside available history)')
                skipped += 1
            else:
                tmp.to_csv(chunk_file)
                frames.append(tmp)
                print(f'  [{i+1:>3}/{len(chunks)}] {s} → {e}  OK    ({len(tmp):>5} rows)')

            time.sleep(0.8)   # polite delay

        except Exception as ex:
            print(f'  [{i+1:>3}/{len(chunks)}] {s} → {e}  ERROR: {ex}')
            skipped += 1

    print('-' * 55)
    print(f'Chunks downloaded: {len(frames)}  |  Skipped/empty: {skipped}')

    # ── Validate we got something ─────────────────────────────────
    if not frames:
        raise RuntimeError(
            'No data returned by yfinance.\n'
            'Possible causes:\n'
            '  1. No internet connection.\n'
            '  2. ^NSEI is outside 5m history window (try NIFTY=F or put own CSV in data/).\n'
            '  3. yfinance rate-limited — wait 5 min and retry.\n'
            'WORKAROUND: Place your own OHLCV CSV at data/NIFTY50_5m_master.csv\n'
            '            Columns: Date (index), Open, High, Low, Close, Volume'
        )

    # ── Merge, deduplicate, save ──────────────────────────────────
    df1m = pd.concat(frames).sort_index()
    df1m = df1m[~df1m.index.duplicated(keep='first')]
    df1m = df1m[['Open','High','Low','Close','Volume']]

    df1m.to_csv(MASTER_CSV)
    print(f'\nMaster CSV saved → {MASTER_CSV}')
    print(f'Total rows : {len(df1m):,}')
    print(f'Date range : {df1m.index[0]}  →  {df1m.index[-1]}')

# ── Final info ────────────────────────────────────────────────────
print(f'\nData ready: {len(df1m):,} bars of {INTERVAL} NIFTY50')
df1m.tail(3)

# ── Sanity check ─────────────────────────────────────────────────
print('Shape      :', df1m.shape)
print('Columns    :', list(df1m.columns))
print('Nulls      :\n', df1m.isnull().sum())
print(f'Close range: {df1m["Close"].min():.0f}  →  {df1m["Close"].max():.0f}')
print(f'Date range : {df1m.index[0]}  →  {df1m.index[-1]}')

# Quick price chart
fig, ax = plt.subplots(figsize=(16, 4))
ax.plot(df1m.index, df1m['Close'], lw=0.6, color='steelblue')
ax.set_title(f'NIFTY50 — {INTERVAL} Close Price', fontsize=12, fontweight='bold')
ax.set_ylabel('Price (INR)')
ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('plots/nifty5m_price_overview.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved → plots/nifty5m_price_overview.png')

# ════════════════════════════════════════════════════════════════════
#  MOVE DETECTION
#  A big-move bar is detected if ANY of these are true:
#    A) Single 5-min bar range  (High - Low)  ∈ [50, 60]
#    B) 2-bar rolling net move  |Close.diff(2)| ∈ [50, 60]
#    C) 3-bar rolling net move  |Close.diff(3)| ∈ [50, 60]
# ════════════════════════════════════════════════════════════════════

df = df1m.copy()

df['bar_range']   = df['High'] - df['Low']
df['move_1b']     = df['Close'].diff(1)
df['move_2b']     = df['Close'].diff(2)
df['move_3b']     = df['Close'].diff(3)

df['is_bigmove'] = (
    df['bar_range'].between(MOVE_LOW, MOVE_HIGH)
    | df['move_2b'].abs().between(MOVE_LOW, MOVE_HIGH)
    | df['move_3b'].abs().between(MOVE_LOW, MOVE_HIGH)
)

df['move_dir'] = np.where(df['move_1b'] >= 0, 'UP', 'DOWN')

bigmoves = df[df['is_bigmove']].copy()

print(f'Total 5-min bars : {len(df):,}')
print(f'Big-move bars    : {len(bigmoves):,}  ({100*len(bigmoves)/len(df):.2f}% of all bars)')
print(f'  UP   moves     : {(bigmoves["move_dir"]=="UP").sum():,}')
print(f'  DOWN moves     : {(bigmoves["move_dir"]=="DOWN").sum():,}')
bigmoves[['Open','High','Low','Close','Volume','bar_range','move_1b','move_dir']].head(8)

# ── RSI ───────────────────────────────────────────────────────────
def calc_rsi(series, period=14):
    delta = series.diff()
    gain  = delta.where(delta > 0, 0.0).rolling(period).mean()
    loss  = (-delta.where(delta < 0, 0.0)).rolling(period).mean()
    rs    = gain / loss
    return 100 - (100 / (1 + rs))

df['rsi14']     = calc_rsi(df['Close'], 14)
df['vol_ma20']  = df['Volume'].rolling(20).mean()
df['vol_spike'] = df['Volume'] > 3 * df['vol_ma20']

# ── VWAP (daily reset) ───────────────────────────────────────────
df['_date']   = df.index.date
df['_tp']     = (df['High'] + df['Low'] + df['Close']) / 3
df['_tpv']    = df['_tp'] * df['Volume']
df['_cumtpv'] = df.groupby('_date')['_tpv'].cumsum()
df['_cumvol'] = df.groupby('_date')['Volume'].cumsum()
df['vwap']    = df['_cumtpv'] / df['_cumvol']

# ── Daily gap ────────────────────────────────────────────────────
daily_open       = df.groupby('_date')['Open'].first()
daily_prev_close = df.groupby('_date')['Close'].last().shift(1)
daily_gap        = (daily_open - daily_prev_close).rename('day_gap')
df['day_gap']    = df['_date'].map(daily_gap.to_dict())

# ── Time features ────────────────────────────────────────────────
df['_t_min']          = df.index.hour * 60 + df.index.minute
SESSION_START         = 9 * 60 + 15    # 555 min
SESSION_END           = 15 * 60 + 30   # 930 min
NEWS_TIMES            = [10*60, 12*60, 14*60]
df['is_open_drive']   = df['_t_min'].between(SESSION_START, SESSION_START + 15)
df['is_close_drive']  = df['_t_min'].between(SESSION_END - 15, SESSION_END)
df['is_news_window']  = df['_t_min'].apply(lambda t: any(abs(t - nt) <= 30 for nt in NEWS_TIMES))

# ── VWAP cross ───────────────────────────────────────────────────
df['vwap_cross'] = (
    ((df['Close'] > df['vwap']) & (df['Close'].shift(1) <= df['vwap'].shift(1)))
    | ((df['Close'] < df['vwap']) & (df['Close'].shift(1) >= df['vwap'].shift(1)))
)

print('Indicators computed.')
df[['Close','rsi14','vol_spike','vwap','day_gap']].dropna().tail(3)

# ── Pull indicator columns into bigmoves & tag causes ────────────
IND_COLS = ['rsi14','vol_spike','vwap_cross','day_gap',
            'is_open_drive','is_close_drive','is_news_window','_t_min','vwap']
bigmoves = bigmoves.join(df[IND_COLS], how='left')

def assign_cause(row):
    causes = []
    if row.get('is_open_drive'):                            causes.append('open_drive')
    if row.get('is_close_drive'):                           causes.append('close_drive')
    if row.get('vol_spike'):                                causes.append('volume_spike')
    if abs(row.get('day_gap') or 0) > 30:                  causes.append('gap_follow')
    rsi = row.get('rsi14')
    if rsi is not None and not np.isnan(rsi):
        if rsi < 30 or rsi > 70:                           causes.append('rsi_extreme')
    if row.get('vwap_cross'):                               causes.append('vwap_breakout')
    if row.get('is_news_window'):                           causes.append('news_window')
    if not causes:                                          causes.append('mid_session')
    return '|'.join(causes)

bigmoves['causes']        = bigmoves.apply(assign_cause, axis=1)
bigmoves['primary_cause'] = bigmoves['causes'].str.split('|').str[0]

print('Cause distribution (primary):')
print(bigmoves['primary_cause'].value_counts().to_string())
bigmoves[['Close','bar_range','move_1b','move_dir','primary_cause']].head(8)

# ── 4a. Forward returns (5, 10, 15 bars after move) ──────────────
for lag in [5, 10, 15]:
    bigmoves[f'fwd_{lag}b'] = df['Close'].shift(-lag).reindex(bigmoves.index) - bigmoves['Close']

# ── 4b. Cause frequency + direction + hour charts ────────────────
cause_counts = bigmoves['primary_cause'].value_counts()

fig, axes = plt.subplots(1, 3, figsize=(18, 5))
fig.suptitle(f'NIFTY50 {INTERVAL} — 50-60 Point Move Analysis', fontsize=13, fontweight='bold')

# Cause frequency
ax = axes[0]
bars = ax.barh(cause_counts.index, cause_counts.values,
               color=plt.cm.tab10.colors[:len(cause_counts)], alpha=0.85)
ax.set_xlabel('Count'); ax.set_title('Primary Cause of 50-60 pt Moves')
ax.grid(axis='x', alpha=0.3)
for i, v in enumerate(cause_counts.values):
    ax.text(v + 0.5, i, str(v), va='center', fontsize=9)

# UP vs DOWN per cause
ax2 = axes[1]
cause_dir = bigmoves.groupby(['primary_cause','move_dir']).size().unstack(fill_value=0)
cause_dir.plot(kind='barh', ax=ax2, color=['crimson','seagreen'], alpha=0.8)
ax2.set_title('Direction per Cause'); ax2.set_xlabel('Count'); ax2.grid(axis='x', alpha=0.3)

# Hour-of-day
ax3 = axes[2]
bigmoves.index.hour if hasattr(bigmoves.index, 'hour') else None
bigmoves['_hour'] = pd.to_datetime(bigmoves.index).hour
bigmoves['_hour'].value_counts().sort_index().plot(kind='bar', ax=ax3, color='steelblue', alpha=0.8)
ax3.set_title('Big Moves by Hour (IST)'); ax3.set_xlabel('Hour'); ax3.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig('plots/nifty_bigmove_analysis.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved → plots/nifty_bigmove_analysis.png')

# ── 4c. Follow-through distributions ─────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(18, 4))
fig.suptitle('Big-Move Follow-Through (5 / 10 / 15 bars forward)', fontsize=12, fontweight='bold')

for ax, lag in zip(axes, [5, 10, 15]):
    for direction, color in [('UP','seagreen'), ('DOWN','crimson')]:
        subset = bigmoves[bigmoves['move_dir'] == direction][f'fwd_{lag}b'].dropna()
        ax.hist(subset, bins=40, color=color, alpha=0.55, label=direction)
    ax.axvline(0, color='black', lw=1)
    ax.set_title(f'Fwd {lag}-bar Return')
    ax.set_xlabel('Points'); ax.legend(fontsize=8); ax.grid(alpha=0.3)

plt.tight_layout()
plt.savefig('plots/nifty_bigmove_followthrough.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved → plots/nifty_bigmove_followthrough.png')

# ── 4d. Summary stats per cause ───────────────────────────────────
summary = bigmoves.groupby('primary_cause').agg(
    count     = ('bar_range', 'count'),
    avg_range = ('bar_range', 'mean'),
    pct_up    = ('move_dir',  lambda x: round((x=='UP').mean()*100, 1)),
    fwd5_avg  = ('fwd_5b',   'mean'),
    fwd10_avg = ('fwd_10b',  'mean'),
    fwd15_avg = ('fwd_15b',  'mean'),
    rsi_avg   = ('rsi14',    'mean'),
).round(2)

print('\n=== Big-Move Summary per Root Cause ===')
print(summary.to_string())
summary.to_csv('trades/nifty_bigmove_cause_summary.csv')
print('\nSaved → trades/nifty_bigmove_cause_summary.csv')

# ── 4e. Heatmap: hour × day of week ───────────────────────────────
bigmoves['_dow']  = pd.to_datetime(bigmoves.index).day_name()
bigmoves['_hour'] = pd.to_datetime(bigmoves.index).hour
DOW_ORDER = ['Monday','Tuesday','Wednesday','Thursday','Friday']

pivot = bigmoves.groupby(['_dow','_hour']).size().unstack(fill_value=0)
pivot = pivot.reindex([d for d in DOW_ORDER if d in pivot.index])

fig, ax = plt.subplots(figsize=(14, 4))
sns.heatmap(pivot, cmap='YlOrRd', linewidths=0.4, linecolor='white',
            annot=True, fmt='d', ax=ax, cbar_kws={'label':'Count'})
ax.set_title('Big Move Frequency — Hour × Day of Week', fontsize=12, fontweight='bold')
ax.set_xlabel('Hour (IST)'); ax.set_ylabel('')
plt.tight_layout()
plt.savefig('plots/nifty_bigmove_heatmap.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved → plots/nifty_bigmove_heatmap.png')

# ── Helper functions (backtesting.py style) ────────────────────────
def RSI(series, period=14):
    series = pd.Series(series)
    delta  = series.diff()
    gain   = delta.where(delta > 0, 0).rolling(period).mean()
    loss   = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs     = gain / loss
    return (100 - (100 / (1 + rs))).values

def ATR(high, low, close, period=14):
    high, low, close = pd.Series(high), pd.Series(low), pd.Series(close)
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low  - close.shift()).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean().values

def VWAP_IND(high, low, close, volume):
    tp  = (pd.Series(high) + pd.Series(low) + pd.Series(close)) / 3
    vol = pd.Series(volume)
    return ((tp * vol).cumsum() / vol.cumsum()).values

def VolMA(volume, period=20):
    return pd.Series(volume).rolling(period).mean().values

def BarRange(high, low):
    return (pd.Series(high) - pd.Series(low)).values

def RollMove(close, n=3):
    return pd.Series(close).diff(n).values

print('Helper functions ready.')

class BigMoveMomentumRider(Strategy):
    """
    BMMR — rides continuation after confirmed 50-60 pt NIFTY50 move.
    All parameters are tuneable via bt.optimize().
    """
    move_lo        = 50
    move_hi        = 60
    rsi_long_thr   = 55
    rsi_short_thr  = 45
    vol_mult       = 1.5
    atr_sl_mult    = 1.5
    atr_tp_mult    = 2.5
    session_cutoff = 910     # 15:10 IST in minutes — close all positions after this

    def init(self):
        c = self.data.Close
        h = self.data.High
        l = self.data.Low
        v = self.data.Volume
        self.rsi     = self.I(RSI,       c,          14)
        self.atr     = self.I(ATR,       h, l, c,    14)
        self.vwap    = self.I(VWAP_IND,  h, l, c, v    )
        self.vol_ma  = self.I(VolMA,     v,          20)
        self.br      = self.I(BarRange,  h, l           )
        self.roll3   = self.I(RollMove,  c,           3 )

    def next(self):
        price   = self.data.Close[-1]
        rsi     = self.rsi[-1]
        atr     = self.atr[-1]
        vwap    = self.vwap[-1]
        vol     = self.data.Volume[-1]
        vol_ma  = self.vol_ma[-1]
        br      = self.br[-1]
        roll3   = self.roll3[-1]

        # skip warm-up
        if any(np.isnan(x) for x in [rsi, atr, vwap, vol_ma, br]):
            return

        # time filter — IST
        t     = self.data.index[-1]
        t_min = t.hour * 60 + t.minute
        if t_min >= self.session_cutoff:
            if self.position:
                self.position.close()
            return

        # big-move signal
        big = (
            (self.move_lo <= br    <= self.move_hi)
            or (self.move_lo <= abs(roll3) <= self.move_hi)
        )
        vol_ok = vol > self.vol_mult * vol_ma

        sl = self.atr_sl_mult * atr
        tp = self.atr_tp_mult * atr

        # LONG
        if big and vol_ok and rsi > self.rsi_long_thr and price > vwap and roll3 > 0:
            if not self.position:
                self.buy(sl=price - sl, tp=price + tp)

        # SHORT
        elif big and vol_ok and rsi < self.rsi_short_thr and price < vwap and roll3 < 0:
            if not self.position:
                self.sell(sl=price + sl, tp=price - tp)

print('Strategy class BigMoveMomentumRider defined.')

# ── Prepare backtest data ─────────────────────────────────────────
bt_data = df[['Open','High','Low','Close','Volume']].copy().dropna()
if bt_data.index.tz is not None:
    bt_data.index = bt_data.index.tz_localize(None)

print(f'Backtest data : {len(bt_data):,} bars | {bt_data.index[0]} → {bt_data.index[-1]}')

bt = Backtest(
    bt_data,
    BigMoveMomentumRider,
    cash             = 500_000,
    commission       = 0.0003,
    trade_on_close   = False,
    hedging          = False,
    exclusive_orders = True
)

stats = bt.run()
print(stats)

# ── Save outputs ──────────────────────────────────────────────────
trades_df = stats._trades.copy()

if not trades_df.empty:
    trades_df.to_csv('trades/BMMR_NIFTY50_5m_trade_history.csv', index=False)
    print(f'Saved → trades/BMMR_NIFTY50_5m_trade_history.csv  ({len(trades_df)} trades)')
else:
    print('WARNING: No trades executed. Check signal thresholds or data volume.')

bt.plot(filename='plots/BMMR_NIFTY50_5m_bt_chart.html', open_browser=False)
print('Saved → plots/BMMR_NIFTY50_5m_bt_chart.html')

# Key metrics
METRIC_COLS = ['Return [%]','Buy & Hold Return [%]','Sharpe Ratio',
               'Max. Drawdown [%]','Win Rate [%]','# Trades','Profit Factor']
print('\n=== BMMR — Key Metrics ===')
for m in METRIC_COLS:
    if m in stats.index:
        print(f'  {m:<32}: {stats[m]}')

# ── Outcome dashboard ─────────────────────────────────────────────
if not trades_df.empty:
    fig = plt.figure(figsize=(20, 12))
    fig.suptitle('BMMR Strategy — NIFTY50 5-Min Backtest Dashboard',
                 fontsize=14, fontweight='bold')
    gs = GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.35)

    # Equity curve
    ax1 = fig.add_subplot(gs[0, :])
    eq  = stats._equity_curve['Equity']
    ax1.plot(eq.index, eq, color='steelblue', lw=1.5)
    ax1.axhline(500_000, color='gray', lw=0.9, linestyle='--', label='Capital ₹5L')
    ax1.fill_between(eq.index, eq, 500_000, where=eq >= 500_000, alpha=0.15, color='seagreen')
    ax1.fill_between(eq.index, eq, 500_000, where=eq <  500_000, alpha=0.15, color='crimson')
    ax1.set_title('Equity Curve'); ax1.set_ylabel('Value (₹)')
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f'₹{x:,.0f}'))
    ax1.legend(fontsize=9); ax1.grid(alpha=0.3)

    # P&L histogram
    ax2 = fig.add_subplot(gs[1, 0])
    pnl = trades_df['PnL']
    ax2.hist(pnl[pnl < 0],  bins=30, color='crimson',  alpha=0.7, label=f'Loss ({(pnl<0).sum()})')
    ax2.hist(pnl[pnl >= 0], bins=30, color='seagreen', alpha=0.7, label=f'Win  ({(pnl>=0).sum()})')
    ax2.axvline(pnl.mean(), color='gold', lw=1.5, linestyle='--', label=f'Mean ₹{pnl.mean():.0f}')
    ax2.set_title('P&L Distribution'); ax2.legend(fontsize=8); ax2.grid(alpha=0.3)

    # Cumulative P&L
    ax3 = fig.add_subplot(gs[1, 1])
    cum = pnl.cumsum()
    ax3.plot(range(len(cum)), cum, color='steelblue', lw=1.8)
    ax3.fill_between(range(len(cum)), cum, 0, where=cum >= 0, alpha=0.2, color='seagreen')
    ax3.fill_between(range(len(cum)), cum, 0, where=cum <  0, alpha=0.2, color='crimson')
    ax3.axhline(0, color='black', lw=0.8)
    ax3.set_title(f'Cumulative P&L  (net ₹{cum.iloc[-1]:,.0f})')
    ax3.set_xlabel('Trade #')
    ax3.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f'₹{x:,.0f}'))
    ax3.grid(alpha=0.3)

    # Rolling 20-trade win rate
    ax4 = fig.add_subplot(gs[1, 2])
    rwr = (pnl > 0).rolling(20).mean() * 100
    ax4.plot(range(len(rwr)), rwr, color='darkorange', lw=1.5)
    ax4.axhline(50, color='gray', lw=1, linestyle='--', label='50% Breakeven')
    ax4.set_title('Rolling 20-Trade Win Rate')
    ax4.set_xlabel('Trade #'); ax4.set_ylabel('%')
    ax4.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax4.legend(fontsize=8); ax4.grid(alpha=0.3)

    # Cause-level win rate
    ax5 = fig.add_subplot(gs[2, :])
    if 'EntryBar' in trades_df.columns:
        ax5.text(0.5, 0.5, 'Trade-level cause mapping requires EntryBar merge\n(enable in advanced mode)',
                 ha='center', va='center', transform=ax5.transAxes, fontsize=10)
    else:
        cause_wr = bigmoves.groupby('primary_cause').apply(
            lambda g: (g['fwd_5b'] > 0).mean() * 100
        ).sort_values(ascending=False)
        colors_wr = ['seagreen' if v >= 50 else 'crimson' for v in cause_wr.values]
        ax5.bar(cause_wr.index, cause_wr.values, color=colors_wr, alpha=0.8)
        ax5.axhline(50, color='gray', lw=1, linestyle='--', label='50% Breakeven')
        ax5.set_title('5-Bar Forward Win Rate by Cause (%)')
        ax5.set_ylabel('Win Rate (%)')
        ax5.legend(fontsize=8); ax5.grid(axis='y', alpha=0.3)
        for i, (v, c) in enumerate(zip(cause_wr.values, cause_wr.index)):
            ax5.text(i, v + 0.5, f'{v:.1f}%', ha='center', fontsize=9)

    plt.savefig('plots/BMMR_outcome_dashboard.png', dpi=150, bbox_inches='tight')
    plt.show()
    print('Saved → plots/BMMR_outcome_dashboard.png')

# ── Optional: Parameter Optimisation ─────────────────────────────
# Uncomment to run — takes 5-20 min on 2 years of 5m data

'''
opt_stats, heatmap = bt.optimize(
    rsi_long_thr  = range(50, 65, 5),
    rsi_short_thr = range(35, 50, 5),
    atr_sl_mult   = [1.0, 1.5, 2.0],
    atr_tp_mult   = [2.0, 2.5, 3.0],
    vol_mult      = [1.0, 1.5, 2.0],
    maximize      = 'Sharpe Ratio',
    constraint    = lambda p: p.atr_tp_mult > p.atr_sl_mult,
    return_heatmap= True
)
print(opt_stats._strategy)
print(opt_stats[['Return [%]','Sharpe Ratio','Win Rate [%]','Max. Drawdown [%]']])
'''
print('Optimisation block ready — uncomment to run.')

# ── Final summary ─────────────────────────────────────────────────
print('\n' + '='*60)
print('  NIFTY50 BigMove Momentum Rider — Summary')
print('='*60)
print(f'  Interval        : {INTERVAL}  |  Move threshold: {MOVE_LOW}-{MOVE_HIGH} pts')
print(f'  Total bars      : {len(df):,}')
print(f'  Big moves found : {len(bigmoves):,}  ({100*len(bigmoves)/len(df):.2f}% of bars)')
print()
print('  Top 3 Causes:')
for cause, cnt in cause_counts.head(3).items():
    print(f'    {cause:<20}: {cnt:>5}  ({100*cnt/len(bigmoves):.1f}%)')
print()
if 'Return [%]' in stats.index:
    for m in ['Return [%]','Buy & Hold Return [%]','Sharpe Ratio',
              'Max. Drawdown [%]','Win Rate [%]','# Trades']:
        if m in stats.index:
            print(f'  {m:<30}: {stats[m]}')
print()
print('  Output files:')
for f in [
    MASTER_CSV,
    'trades/nifty_bigmove_cause_summary.csv',
    'trades/BMMR_NIFTY50_5m_trade_history.csv',
    'plots/nifty5m_price_overview.png',
    'plots/nifty_bigmove_analysis.png',
    'plots/nifty_bigmove_followthrough.png',
    'plots/nifty_bigmove_heatmap.png',
    'plots/BMMR_outcome_dashboard.png',
    'plots/BMMR_NIFTY50_5m_bt_chart.html'
]:
    print(f'    [{"OK" if os.path.exists(f) else "missing"}] {f}')
print('='*60)


```

## Promotion requirements

Extract a pure signal implementation, supply validated trading parameters, and test
its outputs against the notebook before registering it with the worker. Research
results alone do not establish broker compatibility or future profitability.
