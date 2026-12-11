# Multi-timeframe candlestick and session-breakout strategy

Status: **research-only**. This bundle preserves the exact original research source.
It is not advertised as a worker-executable or broker-validated strategy.

## Architecture and logic

The notebook is the authoritative specification for its data transformations, entry
conditions, exits, sizing assumptions, and simulation. `default.json` records its
source path, definitions, architecture, and source digest. `implementation.py` is a
read-only reference adapter; it does not execute cells or load serialized models.

Definitions: read_csv_to_dataframe, read_data_folder, daily_signal, add_daily_signal, add_pointpos_column, plot_candlestick_with_signals, apply_transformation, apply_strategy_df, apply_strategy_dataframes, SIGNAL, Strat_01.

Canonical notebook: `research/notebooks/experiments/MutliTimeframe_NY_Session_Break_Out/01_CandlePattern_JPY_SessionStrategy.ipynb`.

## Preserved implementation

```python
import pandas as pd
import pandas_ta as ta
from tqdm import tqdm
import os
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

tqdm.pandas()

def read_csv_to_dataframe(file_path):
    df = pd.read_csv(file_path)
    df["Gmt time"] = df["Gmt time"].str.replace(".000", "")
    df['Gmt time'] = pd.to_datetime(df['Gmt time'], format='%d.%m.%Y %H:%M:%S')
    df = df[df.High != df.Low]
    df.set_index("Gmt time", inplace=True)
    return df

def read_data_folder(folder_path="./data"):
    dataframes = []
    file_names = []
    for file_name in tqdm(os.listdir(folder_path)):
        if file_name.endswith('.csv'):
            file_path = os.path.join(folder_path, file_name)
            df = read_csv_to_dataframe(file_path)
            dataframes.append(df)
            file_names.append(file_name)
    return dataframes, file_names

def daily_signal(df, current_candle):
    current_pos = df.index.get_loc(current_candle)
    c1 = df['Close'].iloc[current_pos] > df['Open'].iloc[current_pos]
    if c1:
        return 2

    c1 = df['Close'].iloc[current_pos] < df['Open'].iloc[current_pos]
    if c1:
        return 1

    return 0

def add_daily_signal(df):
    df['DailySignal'] = df.progress_apply(lambda row: daily_signal(df, row.name), axis=1).shift(1)
    return df

def add_pointpos_column(df, signal_column):
    """
    Adds a 'pointpos' column to the DataFrame to indicate the position of support and resistance points.

    Parameters:
    df (DataFrame): DataFrame containing the stock data with the specified SR column, 'Low', and 'High' columns.
    sr_column (str): The name of the column to consider for the SR (support/resistance) points.

    Returns:
    DataFrame: The original DataFrame with an additional 'pointpos' column.
    """
    def pointpos(row):
        if row[signal_column] == 2:
            return row['Low'] - 1e-4
        elif row[signal_column] == 1:
            return row['High'] + 1e-4
        else:
            return np.nan

    df['pointpos'] = df.apply(lambda row: pointpos(row), axis=1)
    return df

def plot_candlestick_with_signals(df, start_index, num_rows):
    """
    Plots a candlestick chart with signal points.

    Parameters:
    df (DataFrame): DataFrame containing the stock data with 'Open', 'High', 'Low', 'Close', and 'pointpos' columns.
    start_index (int): The starting index for the subset of data to plot.
    num_rows (int): The number of rows of data to plot.

    Returns:
    None
    """
    df_subset = df[start_index:start_index + num_rows]

    fig = make_subplots(rows=1, cols=1)

    fig.add_trace(go.Candlestick(x=df_subset.index,
                                 open=df_subset['Open'],
                                 high=df_subset['High'],
                                 low=df_subset['Low'],
                                 close=df_subset['Close'],
                                 name='Candlesticks'),
                  row=1, col=1)

    fig.add_trace(go.Scatter(x=df_subset.index, y=df_subset['pointpos'], mode="markers",
                             marker=dict(size=10, color="MediumPurple", symbol='circle'),
                             name="Entry Points"),
                  row=1, col=1)

    fig.update_layout(
        width=1200,
        height=800,
        plot_bgcolor='black',
        paper_bgcolor='black',
        font=dict(color='white'),
        xaxis=dict(showgrid=False, zeroline=False),
        yaxis=dict(showgrid=False, zeroline=False),
        showlegend=True,
        legend=dict(
            x=0.01,
            y=0.99,
            traceorder="normal",
            font=dict(
                family="sans-serif",
                size=12,
                color="white"
            ),
            bgcolor="black",
            bordercolor="gray",
            borderwidth=2
        )
    )

    fig.show()

daily_df, daily_names = read_data_folder(folder_path="./data_daily")
hourly_df, hourly_names = read_data_folder(folder_path="./data_hourly")

hourly_names

for i, df in enumerate(daily_df):
    print("working on dataframe ", i, "...")
    df = add_daily_signal(df)
    df = add_pointpos_column(df, "DailySignal")
    daily_df[i] = df  # Update the dataframe in the list

sum([frame["DailySignal"].value_counts() for frame in daily_df], start=0)

# import pytz
# est = pytz.timezone('America/New_York')
# for dfH in hourly_df:
#     # Ensure the index is localized to GMT
#     if dfH.index.tz is None:
#         dfH.index = dfH.index.tz_localize('GMT')
#         # Convert GMT to EST
#         dfH.index = dfH.index.tz_convert(est)

def apply_transformation(daily_dfs, hourly_dfs):
    transformed_hourly_dfs = []
    # Ensure that the indices of the hourly dataframe are sorted

    for dfD, dfH in zip(daily_dfs, hourly_dfs):
        dfH = dfH.sort_index()
        # Reindex the daily dataframe to match the hourly dataframe indices with forward fill method
        dfH['DailySignal'] = dfD['DailySignal'].reindex(dfH.index, method='ffill')
        # Append the transformed dataframe to the list
        transformed_hourly_dfs.append(dfH)

    return transformed_hourly_dfs

hourly_df = apply_transformation(daily_df, hourly_df)

plot_candlestick_with_signals(daily_df[0], start_index=0, num_rows=355)

import numpy as np

# def apply_strategy_df(df, test_candles = 2):
#     df['Exit'] = np.nan
#     df['StopPrice'] = np.nan

#     # Group the dataframe by date (day)
#     grouped = df.groupby(df.index.date)

#     for date, group in grouped:

#         # Set Exit to 1 in the last row of each day
#         df.loc[group.index[-1], 'Exit'] = 1

#         if (group['DailySignal'] == 2).any():
#             highest_in_test_hours = group.iloc[:test_candles]['High'].max()
#             if len(group) > test_candles:  # Check if there are more rows beyond the first
#                 df.loc[group.iloc[test_candles:].index, 'StopPrice'] = highest_in_test_hours

#         if (group['DailySignal'] == 1).any():
#             lowest_in_test_hours = group.iloc[:test_candles]['Low'].min()
#             if len(group) > test_candles:  # Check if there are more rows beyond the first
#                 df.loc[group.iloc[test_candles:].index, 'StopPrice'] = lowest_in_test_hours

#     return df


def apply_strategy_df(df, test_candles=2, exit_delay=1):
    df['Exit'] = np.nan  # Initialize with NaN
    df['StopPrice'] = np.nan  # Initialize with NaN

    # Convert index to datetime if not already
    df.index = pd.to_datetime(df.index)

    # Group the dataframe by date (day)
    grouped = df.groupby(df.index.date)

    # List of all dates in the index to access future dates safely
    all_dates = list(grouped.groups.keys())

    for i, date in enumerate(all_dates):
        group = grouped.get_group(date)

        # Determine the date to set the exit signal
        exit_date_index = i + exit_delay
        if exit_date_index < len(all_dates):
            exit_date = all_dates[exit_date_index]
            exit_group = grouped.get_group(exit_date)
            df.loc[exit_group.index[-1], 'Exit'] = 1

        # Handle the High and Low prices for DailySignal of 2 and 1 respectively
        if (group['DailySignal'] == 2).any():
            highest_in_test_hours = group.iloc[:test_candles]['High'].max()
            if len(group) > test_candles:
                df.loc[group.iloc[test_candles:].index, 'StopPrice'] = highest_in_test_hours

        if (group['DailySignal'] == 1).any():
            lowest_in_test_hours = group.iloc[:test_candles]['Low'].min()
            if len(group) > test_candles:
                df.loc[group.iloc[test_candles:].index, 'StopPrice'] = lowest_in_test_hours

    return df


def apply_strategy_dataframes(hourly_df, test_candles=2, exit_delay=1):
    transformed_hourly_dfs = []

    for df in hourly_df:
        df = apply_strategy_df(df, test_candles, exit_delay)
        transformed_hourly_dfs.append(df)

    return transformed_hourly_dfs

hourly_df = apply_strategy_dataframes(hourly_df, 8, 4)



hourly_df[0]

import pandas as pd
from backtesting import Strategy, Backtest

def SIGNAL():
    return df.DailySignal

class Strat_01(Strategy):
    mysize = 0.1  # Trade size

    def init(self):
        super().init()
        self.signal1 = self.I(SIGNAL)

    def next(self):
        super().next()

        #end of each session/day close all orders and trades
        if self.data.Exit[-1] == 1:
            self.cancel_orders()
            self.close_trades()

        self.handle_signals()

    def close_trades(self):
        if self.data.Exit[-1] == 1:
            for trade in self.trades:
                trade.close()

    def cancel_orders(self):
        while self.orders:
            self.orders[0].cancel()

    def handle_signals(self):
        if self.signal1[-1] == 2 and self.data.StopPrice[-1] > 0 and not self.position and len(self.orders) == 0:
            self.buy(size=self.mysize, stop=self.data.StopPrice[-1])

        elif self.signal1[-1] == 1 and self.data.StopPrice[-1] > 0 and not self.position and len(self.orders) == 0:
            self.sell(size=self.mysize, stop=self.data.StopPrice[-1])

results = []

for df in hourly_df:
    bt = Backtest(df, Strat_01, cash=5000, margin=1/5, commission=0.000)
    stats =  bt.run()
    results.append(stats)

agg_returns = sum([r["Return [%]"] for r in results])
num_trades = sum([r["# Trades"] for r in results])
max_drawdown = min([r["Max. Drawdown [%]"] for r in results])
avg_drawdown = sum([r["Avg. Drawdown [%]"] for r in results]) / len(results)

win_rate = sum([r["Win Rate [%]"] for r in results]) / len(results)
best_trade = max([r["Best Trade [%]"] for r in results])
worst_trade = min([r["Worst Trade [%]"] for r in results])
avg_trade = sum([r["Avg. Trade [%]"] for r in results]) / len(results)
#max_trade_duration = max([r["Max. Trade Duration"] for r in results])
#avg_trade_duration = sum([r["Avg. Trade Duration"] for r in results]) / len(results)

print(f"Aggregated Returns: {agg_returns:.2f}%")
print(f"Number of Trades: {num_trades}")
print(f"Maximum Drawdown: {max_drawdown:.2f}%")
print(f"Average Drawdown: {avg_drawdown:.2f}%")
print(f"Win Rate: {win_rate:.2f}%")
print(f"Best Trade: {best_trade:.2f}%")
print(f"Worst Trade: {worst_trade:.2f}%")
print(f"Average Trade: {avg_trade:.2f}%")
#print(f"Maximum Trade Duration: {max_trade_duration} days")
#print(f"Average Trade Duration: {avg_trade_duration:.2f} days")


equity_curves = [stats['_equity_curve']['Equity'] for stats in results]
max_length = max(len(equity) for equity in equity_curves)

# Pad each equity curve with the last value to match the maximum length
padded_equity_curves = []
for equity in equity_curves:
    last_value = equity.iloc[-1]
    padding = [last_value] * (max_length - len(equity))
    padded_equity = equity.tolist() + padding
    padded_equity_curves.append(padded_equity)

equity_df = pd.DataFrame(padded_equity_curves).T

import matplotlib.pyplot as plt

equity_df.plot(kind='line', figsize=(10, 6), legend=True).set_facecolor('black')
plt.gca().spines['bottom'].set_color('black')
plt.gca().spines['left'].set_color('black')
plt.gca().tick_params(axis='x', colors='black')
plt.gca().tick_params(axis='y', colors='black')
plt.gca().set_facecolor('black')
plt.legend(labels=hourly_names)

[r["Return [%]"] for r in results]

hourly_names

results[0]["_trades"]

bt = Backtest(hourly_df[0], Strat_01, cash=5000, margin=1/5, commission=0.000)
stats =  bt.run()
#bt.plot()

hourly_df[0]


```

## Promotion requirements

Extract a pure signal implementation, supply validated trading parameters, and test
its outputs against the notebook before registering it with the worker. Research
results alone do not establish broker compatibility or future profitability.
