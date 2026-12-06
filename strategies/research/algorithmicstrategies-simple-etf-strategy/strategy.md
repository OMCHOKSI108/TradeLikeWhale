# ETF, momentum/volatility and big-move strategy research

Status: **research-only**. This bundle preserves the exact original research source.
It is not advertised as a worker-executable or broker-validated strategy.

## Architecture and logic

The notebook is the authoritative specification for its data transformations, entry
conditions, exits, sizing assumptions, and simulation. `default.json` records its
source path, definitions, architecture, and source digest. `implementation.py` is a
read-only reference adapter; it does not execute cells or load serialized models.

Definitions: RSI, ATR, LeveragedForTheLongRun, MomentumVolatilityStrategy.

Canonical notebook: `research/notebooks/experiments/AlgorithmicStrategies/Simple_ETF_Strategy.ipynb`.

## Preserved implementation

```python
import os
import warnings
warnings.filterwarnings('ignore')

import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import matplotlib.dates as mdates
from matplotlib.gridspec import GridSpec

from backtesting import Backtest, Strategy
from backtesting.lib import crossover
from backtesting.test import SMA

# ── Create output folders ──────────────────────────────────────────────────
os.makedirs('data',   exist_ok=True)   # raw OHLCV CSVs
os.makedirs('trades', exist_ok=True)   # trade history CSVs
os.makedirs('plots',  exist_ok=True)   # saved PNG charts

print('Folders ready:  data/   trades/   plots/')

symbols    = ['AAPL', 'GOOGL', 'NVDA', 'QQQ','^NSEI']
start_date = '2010-01-01'
end_date   = '2023-01-01'

data = {}

for symbol in symbols:
    print(f'Downloading {symbol}...')

    df = yf.download(symbol, start=start_date, end=end_date, progress=False)

    if df.empty:
        print(f'  WARNING: {symbol} returned empty data, skipping.')
        continue

    # Flatten MultiIndex columns produced by yfinance >= 0.2.x
    # e.g. ('Close', 'AAPL') -> 'Close'
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df[['Open', 'High', 'Low', 'Close', 'Volume']].dropna()

    # ── Save OHLCV to data/ folder ─────────────────────────────────────────
    csv_path = f'data/{symbol}_OHLCV.csv'
    df.to_csv(csv_path)
    print(f'  Saved -> {csv_path}  ({len(df)} rows)')

    data[symbol] = df

print('\nAll data downloaded and saved to data/ folder.')

COLORS = {'AAPL': '#1f77b4', 'GOOGL': '#ff7f0e', 'NVDA': '#2ca02c', 'QQQ': '#9467bd','^NSEI': '#1c77b4'}

for symbol, df in data.items():
    color = COLORS.get(symbol, '#333333')

    sma50     = df['Close'].rolling(50).mean()
    sma200    = df['Close'].rolling(200).mean()
    daily_ret = df['Close'].pct_change() * 100
    cum_ret   = (1 + daily_ret / 100).cumprod() - 1

    fig = plt.figure(figsize=(16, 10))
    fig.suptitle(f'{symbol}  |  Price, Volume & Returns  ({start_date} to {end_date})',
                 fontsize=14, fontweight='bold', y=0.98)
    gs = GridSpec(3, 2, figure=fig, hspace=0.45, wspace=0.35)

    # Panel 1: Close + SMAs
    ax1 = fig.add_subplot(gs[0, :])
    ax1.plot(df.index, df['Close'], color=color,    lw=1,   label='Close')
    ax1.plot(df.index, sma50,       color='orange', lw=1.2, linestyle='--', label='SMA 50')
    ax1.plot(df.index, sma200,      color='red',    lw=1.2, linestyle='--', label='SMA 200')
    ax1.set_ylabel('Price (USD)')
    ax1.set_title('Close Price with SMA 50 / SMA 200')
    ax1.legend(loc='upper left', fontsize=8)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax1.grid(alpha=0.3)

    # Panel 2: Volume
    ax2 = fig.add_subplot(gs[1, :])
    ax2.bar(df.index, df['Volume'] / 1e6, color=color, alpha=0.55, width=1)
    ax2.set_ylabel('Volume (M shares)')
    ax2.set_title('Daily Volume')
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax2.grid(alpha=0.3)

    # Panel 3: Daily return distribution
    ax3 = fig.add_subplot(gs[2, 0])
    ax3.hist(daily_ret.dropna(), bins=80, color=color, alpha=0.7, edgecolor='none')
    ax3.axvline(0, color='black', lw=1)
    ax3.axvline(daily_ret.mean(), color='gold', lw=1.5, linestyle='--',
                label=f'Mean {daily_ret.mean():.2f}%')
    ax3.set_xlabel('Daily Return (%)')
    ax3.set_ylabel('Frequency')
    ax3.set_title('Daily Return Distribution')
    ax3.legend(fontsize=8)
    ax3.grid(alpha=0.3)

    # Panel 4: Cumulative return
    ax4 = fig.add_subplot(gs[2, 1])
    ax4.plot(df.index, cum_ret * 100, color=color, lw=1.5)
    ax4.fill_between(df.index, cum_ret * 100, 0, alpha=0.15, color=color)
    ax4.axhline(0, color='black', lw=0.8, linestyle='--')
    ax4.set_ylabel('Cumulative Return (%)')
    ax4.set_title('Cumulative Return (Buy & Hold)')
    ax4.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax4.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax4.grid(alpha=0.3)

    out = f'plots/{symbol}_data_overview.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.show()
    print(f'  Saved -> {out}')

def RSI(series, period=14):
    """
    Relative Strength Index.
    FIXED: wraps input in pd.Series() so .diff() and .rolling() work.
    backtesting.py passes _Array which has no pandas methods.
    """
    series = pd.Series(series)
    delta  = series.diff()
    gain   = delta.where(delta > 0, 0).rolling(period).mean()
    loss   = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs     = gain / loss
    return (100 - (100 / (1 + rs))).values


def ATR(high, low, close, period=14):
    """
    Average True Range.
    FIXED: wraps all inputs in pd.Series() for the same reason as RSI.
    pd.concat also fails on _Array objects.
    """
    high  = pd.Series(high)
    low   = pd.Series(low)
    close = pd.Series(close)
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low  - close.shift()).abs()
    ], axis=1).max(axis=1)
    return tr.rolling(period).mean().values

class LeveragedForTheLongRun(Strategy):
    """
    SMA Trend-Following.
    Buy when price > SMA-100; close position when price < SMA-100.
    FIXED: uses self.data.Close (not broken self.data.df['Close_SPY']).
    """
    n = 100

    def init(self):
        self.sma = self.I(SMA, self.data.Close, self.n)

    def next(self):
        price = self.data.Close[-1]
        sma   = self.sma[-1]
        if price > sma:
            if not self.position:
                self.buy()
        else:
            if self.position:
                self.position.close()


class MomentumVolatilityStrategy(Strategy):
    """
    Momentum + Low-Volatility Filter.
    Entry : price > SMA200  AND  RSI > 55  AND  ATR14 < ATR50
    Exit  : price < SMA200  OR   RSI < 45
    Risk  : SL = 2xATR,  TP = 3xATR
    """
    sma_period = 200

    def init(self):
        close = self.data.Close
        self.sma      = self.I(SMA, close, self.sma_period)
        self.rsi      = self.I(RSI, close, 14)
        self.atr      = self.I(ATR, self.data.High, self.data.Low, close, 14)
        self.atr_long = self.I(ATR, self.data.High, self.data.Low, close, 50)

    def next(self):
        price    = self.data.Close[-1]
        sma      = self.sma[-1]
        rsi      = self.rsi[-1]
        atr      = self.atr[-1]
        atr_long = self.atr_long[-1]

        # Skip during indicator warm-up period
        if any(np.isnan(v) for v in [sma, rsi, atr, atr_long]):
            return

        if price > sma and rsi > 55 and atr < atr_long:
            if not self.position:
                self.buy(sl=price - 2*atr, tp=price + 3*atr)
        elif price < sma or rsi < 45:
            if self.position:
                self.position.close()

STRATEGIES = {
    'LeveragedForTheLongRun':     LeveragedForTheLongRun,
    'MomentumVolatilityStrategy': MomentumVolatilityStrategy,
}

all_results = {}   # { strategy_name: { symbol: stats } }

for strat_name, strat_class in STRATEGIES.items():
    all_results[strat_name] = {}
    print(f'\n{"="*62}')
    print(f'  Strategy: {strat_name}')
    print(f'{"="*62}')

    for symbol in symbols:
        if symbol not in data:
            continue

        print(f'\n  [{symbol}] running...')

        bt = Backtest(
            data[symbol],
            strat_class,
            cash=100_000,
            commission=0.0005,
            trade_on_close=False
        )

        stats = bt.run()          # run() MUST be called before plot()
        all_results[strat_name][symbol] = stats

        # ── Save trade history CSV ─────────────────────────────────────
        trades_df = stats._trades.copy()
        if not trades_df.empty:
            csv_path = f'trades/{strat_name}_{symbol}_trade_history.csv'
            trades_df.to_csv(csv_path, index=False)
            print(f'    Saved trade history -> {csv_path}  ({len(trades_df)} trades)')
        else:
            print(f'    No trades executed for {symbol}.')

        # ── Save interactive backtest chart ────────────────────────────
        html_path = f'plots/{strat_name}_{symbol}_bt_chart.html'
        bt.plot(filename=html_path, open_browser=False)
        print(f'    Saved backtest chart  -> {html_path}')

        # Quick inline summary
        print(f'    Return: {stats["Return [%]"]:.1f}%  |  '
              f'Sharpe: {stats["Sharpe Ratio"]:.2f}  |  '
              f'MaxDD: {stats["Max. Drawdown [%]"]:.1f}%  |  '
              f'Trades: {stats["# Trades"]}')

print('\nAll backtests complete.')

METRIC_COLS = [
    'Return [%]', 'Buy & Hold Return [%]',
    'Sharpe Ratio', 'Max. Drawdown [%]',
    'Win Rate [%]', '# Trades'
]

for strat_name, results in all_results.items():
    if not results:
        continue
    df_cmp = pd.DataFrame(results).T
    show   = [c for c in METRIC_COLS if c in df_cmp.columns]
    print(f'\n=== {strat_name} ===')
    print(df_cmp[show].to_string())

n_strats = len(STRATEGIES)
fig, axes = plt.subplots(1, n_strats, figsize=(8 * n_strats, 5), sharey=False)
axes = [axes] if n_strats == 1 else list(axes)

for ax, (strat_name, results) in zip(axes, all_results.items()):
    if not results:
        continue
    syms      = list(results.keys())
    strat_ret = [results[s]['Return [%]']           for s in syms]
    bnh_ret   = [results[s]['Buy & Hold Return [%]'] for s in syms]
    x, w      = np.arange(len(syms)), 0.35

    b1 = ax.bar(x - w/2, strat_ret, w, label='Strategy',   color='steelblue',  alpha=0.85)
    b2 = ax.bar(x + w/2, bnh_ret,   w, label='Buy & Hold', color='darkorange', alpha=0.85)
    ax.set_title(strat_name, fontsize=10, fontweight='bold')
    ax.set_xticks(x); ax.set_xticklabels(syms)
    ax.set_ylabel('Total Return (%)')
    ax.axhline(0, color='black', lw=0.8)
    ax.legend(fontsize=8); ax.grid(axis='y', alpha=0.3)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.annotate(f'{h:.0f}%', xy=(bar.get_x() + bar.get_width()/2, h),
                    xytext=(0, 3), textcoords='offset points',
                    ha='center', va='bottom', fontsize=7)

fig.suptitle('Strategy Return vs Buy-and-Hold', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig('plots/outcome_return_comparison.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved -> plots/outcome_return_comparison.png')

fig, axes = plt.subplots(2, n_strats, figsize=(8 * n_strats, 8))
axes = axes.reshape(2, n_strats) if n_strats > 1 else axes.reshape(2, 1)

for col, (strat_name, results) in enumerate(all_results.items()):
    if not results:
        continue
    syms    = list(results.keys())
    sharpes = [results[s]['Sharpe Ratio']          for s in syms]
    drawdns = [abs(results[s]['Max. Drawdown [%]']) for s in syms]

    # Sharpe
    ax_s = axes[0, col]
    sc   = ['seagreen' if v >= 1 else 'goldenrod' if v >= 0 else 'crimson' for v in sharpes]
    ax_s.bar(syms, sharpes, color=sc, alpha=0.85, edgecolor='white')
    ax_s.axhline(1, color='seagreen', lw=1.2, linestyle='--', label='Sharpe = 1 (good)')
    ax_s.axhline(0, color='black',    lw=0.8)
    ax_s.set_title(f'{strat_name}\nSharpe Ratio', fontsize=9, fontweight='bold')
    ax_s.set_ylabel('Sharpe Ratio'); ax_s.legend(fontsize=7); ax_s.grid(axis='y', alpha=0.3)
    for i, v in enumerate(sharpes):
        ax_s.text(i, v + 0.02, f'{v:.2f}', ha='center', va='bottom', fontsize=9)

    # Drawdown
    ax_d = axes[1, col]
    ax_d.bar(syms, drawdns, color='crimson', alpha=0.75, edgecolor='white')
    ax_d.set_title('Max Drawdown (%)', fontsize=9, fontweight='bold')
    ax_d.set_ylabel('Drawdown (%)'); ax_d.grid(axis='y', alpha=0.3)
    for i, v in enumerate(drawdns):
        ax_d.text(i, v + 0.3, f'{v:.1f}%', ha='center', va='bottom', fontsize=9)

fig.suptitle('Sharpe Ratio & Max Drawdown per Strategy', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig('plots/outcome_sharpe_drawdown.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved -> plots/outcome_sharpe_drawdown.png')

fig, axes = plt.subplots(2, n_strats, figsize=(8 * n_strats, 8))
axes = axes.reshape(2, n_strats) if n_strats > 1 else axes.reshape(2, 1)

for col, (strat_name, results) in enumerate(all_results.items()):
    if not results:
        continue
    syms      = list(results.keys())
    win_rates = [results[s]['Win Rate [%]'] for s in syms]
    n_trades  = [results[s]['# Trades']     for s in syms]

    # Win Rate
    ax_w = axes[0, col]
    wc   = ['seagreen' if w >= 50 else 'tomato' for w in win_rates]
    ax_w.bar(syms, win_rates, color=wc, alpha=0.85, edgecolor='white')
    ax_w.axhline(50, color='gray', lw=1, linestyle='--', label='50% breakeven')
    ax_w.set_ylim(0, 100)
    ax_w.set_title(f'{strat_name}\nWin Rate', fontsize=9, fontweight='bold')
    ax_w.set_ylabel('Win Rate (%)'); ax_w.legend(fontsize=7); ax_w.grid(axis='y', alpha=0.3)
    for i, v in enumerate(win_rates):
        ax_w.text(i, v + 0.5, f'{v:.1f}%', ha='center', va='bottom', fontsize=9)

    # Trade Count
    ax_n = axes[1, col]
    ax_n.bar(syms, n_trades, color='slateblue', alpha=0.8, edgecolor='white')
    ax_n.set_title('Number of Trades', fontsize=9, fontweight='bold')
    ax_n.set_ylabel('# Trades'); ax_n.grid(axis='y', alpha=0.3)
    for i, v in enumerate(n_trades):
        ax_n.text(i, v + 0.3, str(v), ha='center', va='bottom', fontsize=9)

fig.suptitle('Win Rate & Trade Count per Strategy', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig('plots/outcome_winrate_trades.png', dpi=150, bbox_inches='tight')
plt.show()
print('Saved -> plots/outcome_winrate_trades.png')

for strat_name in STRATEGIES:
    fig, axes = plt.subplots(1, len(symbols), figsize=(18, 4))
    fig.suptitle(f'{strat_name} — Per-Trade P&L Distribution', fontsize=12, fontweight='bold')

    for ax, symbol in zip(axes, symbols):
        csv_path = f'trades/{strat_name}_{symbol}_trade_history.csv'
        if not os.path.exists(csv_path):
            ax.set_title(f'{symbol}\n(no file)'); ax.axis('off'); continue

        tdf = pd.read_csv(csv_path)
        if 'PnL' not in tdf.columns or tdf.empty:
            ax.set_title(f'{symbol}\n(no PnL)'); ax.axis('off'); continue

        pnl    = tdf['PnL']
        wins   = pnl[pnl >= 0]
        losses = pnl[pnl <  0]

        ax.hist(losses, bins=20, color='crimson',  alpha=0.7, label=f'Losses ({len(losses)})')
        ax.hist(wins,   bins=20, color='seagreen', alpha=0.7, label=f'Wins ({len(wins)})')
        ax.axvline(0,           color='black', lw=1)
        ax.axvline(pnl.mean(),  color='gold',  lw=1.5, linestyle='--',
                   label=f'Mean ${pnl.mean():.0f}')
        ax.set_title(f'{symbol} — {len(pnl)} trades', fontsize=9)
        ax.set_xlabel('P&L ($)'); ax.legend(fontsize=7); ax.grid(alpha=0.3)

    plt.tight_layout()
    out = f'plots/{strat_name}_trade_pnl_distribution.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.show()
    print(f'Saved -> {out}')

for strat_name, strat_class in STRATEGIES.items():
    fig, ax = plt.subplots(figsize=(14, 6))

    for symbol in symbols:
        if symbol not in data:
            continue
        bt    = Backtest(data[symbol], strat_class,
                         cash=100_000, commission=0.0005, trade_on_close=False)
        stats = bt.run()
        eq    = stats._equity_curve['Equity']
        ax.plot(eq.index, eq, label=symbol, lw=1.8)

    ax.axhline(100_000, color='gray', lw=0.9, linestyle='--', label='Starting Capital $100k')
    ax.set_title(f'{strat_name} — Equity Curves (All Symbols)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Portfolio Value ($)')
    ax.set_xlabel('Date')
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f'${x:,.0f}'))
    ax.legend(fontsize=9); ax.grid(alpha=0.3)

    out = f'plots/{strat_name}_equity_curves.png'
    plt.tight_layout()
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.show()
    print(f'Saved -> {out}')

for strat_name in STRATEGIES:
    fig, axes = plt.subplots(2, 2, figsize=(16, 9))
    fig.suptitle(f'{strat_name} — Cumulative Trade P&L', fontsize=12, fontweight='bold')
    axes = axes.flatten()

    for ax, symbol in zip(axes, symbols):
        csv_path = f'trades/{strat_name}_{symbol}_trade_history.csv'
        if not os.path.exists(csv_path):
            ax.set_title(f'{symbol} — no file'); ax.axis('off'); continue

        tdf = pd.read_csv(csv_path)
        if 'PnL' not in tdf.columns or tdf.empty:
            ax.set_title(f'{symbol} — no PnL'); ax.axis('off'); continue

        cum_pnl = tdf['PnL'].cumsum()
        idx     = range(len(cum_pnl))

        ax.plot(idx, cum_pnl, color='steelblue', lw=1.8)
        ax.fill_between(idx, cum_pnl, 0, where=cum_pnl >= 0, alpha=0.2, color='seagreen')
        ax.fill_between(idx, cum_pnl, 0, where=cum_pnl <  0, alpha=0.2, color='crimson')
        ax.axhline(0, color='black', lw=0.8)
        total = cum_pnl.iloc[-1] if len(cum_pnl) else 0
        ax.set_title(f'{symbol}   (net: ${total:,.0f})', fontsize=9)
        ax.set_xlabel('Trade #'); ax.set_ylabel('Cumulative P&L ($)')
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f'${x:,.0f}'))
        ax.grid(alpha=0.3)

    plt.tight_layout()
    out = f'plots/{strat_name}_cumulative_pnl.png'
    plt.savefig(out, dpi=150, bbox_inches='tight')
    plt.show()
    print(f'Saved -> {out}')

print('\n📁 data/        OHLCV CSVs')
for f in sorted(os.listdir('data')):
    size = os.path.getsize(f'data/{f}') // 1024
    print(f'   {f:<40}  {size} KB')

print('\n📁 trades/      Trade history CSVs')
for f in sorted(os.listdir('trades')):
    tdf  = pd.read_csv(f'trades/{f}')
    print(f'   {f:<55}  {len(tdf)} rows')

print('\n📁 plots/       Charts')
for f in sorted(os.listdir('plots')):
    print(f'   {f}')




```

## Promotion requirements

Extract a pure signal implementation, supply validated trading parameters, and test
its outputs against the notebook before registering it with the worker. Research
results alone do not establish broker compatibility or future profitability.
