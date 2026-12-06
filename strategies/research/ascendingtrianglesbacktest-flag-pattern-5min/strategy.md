# Pivot, flag and triangle pattern research

Status: **research-only**. This bundle preserves the exact original research source.
It is not advertised as a worker-executable or broker-validated strategy.

## Architecture and logic

The notebook is the authoritative specification for its data transformations, entry
conditions, exits, sizing assumptions, and simulation. `default.json` records its
source path, definitions, architecture, and source digest. `implementation.py` is a
read-only reference adapter; it does not execute cells or load serialized models.

Definitions: ShortSignalStrategy.

Canonical notebook: `research/notebooks/experiments/AscendingTrianglesBacktest/Flag_Pattern_5min.ipynb`.

## Preserved implementation

```python
from utilities import *

df = load_data_yf(symbol="GC=F", start="2025-06-20", end="2025-08-17")

df = add_pivots(df, window=3)

df

plot_candles_with_pivots(df, 0, 200)

LOOKBACK = 40 # 40
PIVOT_WINDOW = 3 # 3
MAX_HIGH_SLOPE = 0.0002 # 0.0001
MIN_LOW_SLOPE = 0.0005 # 0.0005
MIN_R2 = 0.7 # 0.7

signal_len = 4        # breakout bar + 2 more

df["triangle_flag"] = False #np.nan

for i in range(30, len(df)):
    flag = detect_flag(df, i,
                       lookback= LOOKBACK,
                       pivot_window= PIVOT_WINDOW,
                       max_high_slope= MAX_HIGH_SLOPE,
                       min_low_slope = MIN_LOW_SLOPE,
                       min_r2= MIN_R2)
    if flag:
        dt = df.index[i]
        print(f"Flag confirmed with breakout bar {i}, {dt}")
        print(flag)
        end_pos = min(i + signal_len, len(df))
        df.iloc[i:end_pos, df.columns.get_loc("triangle_flag")] = True

df

mask = df["triangle_flag"]
label_index = df.index[mask]
int_index   = np.flatnonzero(mask.values)

int_index

from backtesting import Backtest, Strategy

df['my_signal'] = df['triangle_flag']

class ShortSignalStrategy(Strategy):
    """
    Short when df['my_signal'] is True.
    Stop-loss  = High + sl_buffer * High
    Take-profit = entry – rr * (stop−entry)
    """
    sl_buffer = 0.01     # 1 % above high
    rr        = 3      # risk-reward multiple

    def init(self):
        # cache series for speed
        self.signal = self.data.my_signal
        self.high   = self.data.High
        self.close  = self.data.Close

    def next(self):
        i = len(self.data) - 1

        # open short
        if self.signal[i] and not self.position:
            entry   = self.close[i]
            stop    = self.high[i] * (1 + self.sl_buffer)
            tp      = entry - self.rr * (stop - entry)
            self.sell(size=0.99, sl=stop, tp=tp)

bt = Backtest(
    df,
    ShortSignalStrategy,
    cash=10000,
    commission=0.0005,
    trade_on_close=True, # enter at close of signal bar
    exclusive_orders=True,
    margin=1/10
)

stats = bt.run()
stats

# optimise the RR multiple if you wish
stats_opt = bt.optimize(rr=list(np.arange(1.5, 3.1, 0.5)))
stats_opt['_strategy']

# Precompute the flags (stores lists of (index, price) in the breakout bar row)
df = precompute_triangle_flags(
    df,
    lookback=LOOKBACK, pivot_window=PIVOT_WINDOW,
    max_high_slope=MAX_HIGH_SLOPE, min_low_slope=MIN_LOW_SLOPE, min_r2=MIN_R2,
    signal_len=3,
)

# Plot a region
plot_candles_with_pivots_and_flags(df, start_idx=3800, end_idx=4200)


```

## Promotion requirements

Extract a pure signal implementation, supply validated trading parameters, and test
its outputs against the notebook before registering it with the worker. Research
results alone do not establish broker compatibility or future profitability.
