"""Walk-forward study for the $200 / 50x monthly-consistency preset.

Runs the shared-account portfolio (XAUUSD + BTCUSD) over a grid of RR,
management, HTF and breakout-confirmation variants, ranks them on the training
window, then validates the survivors out of sample.

Usage::

    python -m strategies.TrendlineBreakTrendVol.python.monthly_study \
        --train 2022-05-01:2024-12-31 --oos 2025-01-01:2026-12-10 \
        --out /tmp/opencode/monthly_study.json

Nothing here touches a broker; it reads the local bid/ask CSVs only.
"""

from __future__ import annotations

import itertools

import pandas as pd

from research.backtesting.feed import load_bid_ask, resample_bid_ask
from strategies.TrendlineBreakTrendVol.python.monthly_scoring import (
    TARGETS,
)
from strategies.TrendlineBreakTrendVol.python.monthly_scoring import (
    gates as _gates,
)
from strategies.TrendlineBreakTrendVol.python.monthly_scoring import (
    row as _row,
)
from strategies.TrendlineBreakTrendVol.python.monthly_scoring import (
    score as _score,
)
from strategies.TrendlineBreakTrendVol.python.portfolio import run_portfolio
from strategies.TrendlineBreakTrendVol.python.presets import build_monthly
from strategies.TrendlineBreakTrendVol.python.signals import prepare
from strategies.TrendlineBreakTrendVol.python.stats import summarize_portfolio

SYMBOLS = ("XAUUSD", "BTCUSD")
TIMEFRAMES = ("15min", "30min")
RRS: tuple[float, ...] = (1.2, 1.5, 1.8, 2.0, 2.5)
MANAGEMENTS = {
    # breakeven at +1R, no trail
    "be": {"use_trailing": False, "partial_close_r": 0.0},
    # breakeven at +1R, ATR trail from +1R
    "trail": {"use_trailing": True, "trail_start_r": 1.0, "trail_atr_mult": 1.5},
    # half off at +1R, rest trails
    "partial": {
        "use_trailing": True,
        "trail_start_r": 1.0,
        "trail_atr_mult": 1.5,
        "partial_close_r": 1.0,
        "partial_close_fraction": 0.5,
    },
}
HTFS = (60, 240)
CONFIRMS = {
    "range": {"min_range_atr": 1.0, "volume_mult": 0.0},
    "range_or_volume": {"min_range_atr": 1.0, "volume_mult": 1.1},
}


def _window(start: str, end: str) -> tuple[str, str]:
    return start, end


def _load(tf: str, start: str, end: str) -> dict[str, pd.DataFrame]:
    """Always derive higher timeframes from the fresh M15 bid/ask feed.

    The checked-in ``*_30min`` files are older, bid-only snapshots; resampling
    the M15 export keeps the ask side and the date range consistent.
    """
    frames = {}
    for symbol in SYMBOLS:
        frame, _ = load_bid_ask(symbol, "15min", start=start, end=end)
        if tf != "15min":
            frame = resample_bid_ask(frame, "30min")
        frames[symbol] = frame
    return frames


def _params(symbol: str, rr: float, management: dict, htf: int, confirm: dict):
    return build_monthly(
        symbol,
        rr=rr,
        htf_minutes=htf,
        **management,
        **confirm,
    )


def _slice(prepared: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    mask = (prepared["ts"] >= pd.Timestamp(start, tz="UTC")) & (
        prepared["ts"] < pd.Timestamp(end, tz="UTC")
    )
    return prepared.loc[mask].reset_index(drop=True)


def run_study(train: tuple[str, str], oos: tuple[str, str], top: int = 12) -> dict:
    rows = []
    cache: dict[tuple[str, int, str], dict[str, pd.DataFrame]] = {}
    for tf in TIMEFRAMES:
        frames = _load(tf, train[0], oos[1])
        for htf, confirm_name in itertools.product(HTFS, CONFIRMS):
            confirm = CONFIRMS[confirm_name]
            prepared_full = {
                symbol: prepare(
                    frames[symbol],
                    build_monthly(symbol, htf_minutes=htf, **confirm),
                )
                for symbol in SYMBOLS
            }
            prepared_train = {s: _slice(prepared_full[s], *train) for s in SYMBOLS}
            key = (tf, htf, confirm_name)
            cache[key] = {"full": prepared_full, "train": prepared_train}
            for rr, mgmt_name in itertools.product(RRS, MANAGEMENTS):
                management = MANAGEMENTS[mgmt_name]
                params = {s: _params(s, rr, management, htf, confirm) for s in SYMBOLS}
                result = run_portfolio(
                    {s: prepared_train[s] for s in SYMBOLS},
                    params,
                    mode="compound",
                    prepared=prepared_train,
                )
                metrics = summarize_portfolio(result)
                rows.append(_row(tf, rr, mgmt_name, htf, confirm_name, metrics))
    rows.sort(key=lambda r: r["score"], reverse=True)

    validated = []
    for row in rows[:top]:
        key = (row["timeframe"], row["htf_minutes"], row["confirm"])
        if key not in cache:
            continue
        prepared = cache[key]["full"]
        oos_prepared = {s: _slice(prepared[s], *oos) for s in SYMBOLS}
        management = MANAGEMENTS[row["management"]]
        confirm = CONFIRMS[row["confirm"]]
        params = {
            s: _params(s, row["rr"], management, row["htf_minutes"], confirm) for s in SYMBOLS
        }
        result = run_portfolio(
            {s: oos_prepared[s] for s in SYMBOLS},
            params,
            mode="compound",
            prepared=oos_prepared,
        )
        metrics = summarize_portfolio(result)
        validated.append(
            {
                **row,
                "oos": metrics,
                "oos_gates": _gates(metrics),
                "oos_score": _score(metrics),
            }
        )
    validated.sort(key=lambda r: r["oos_score"], reverse=True)
    return {"train": rows, "validated": validated, "targets": TARGETS}


def main() -> None:
    from strategies.TrendlineBreakTrendVol.python.monthly_study_cli import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
