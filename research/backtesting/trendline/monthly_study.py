"""Walk-forward study for the $200 / 50x monthly-consistency preset.

Runs the shared-account portfolio (XAUUSD + BTCUSD) over a grid of RR,
management, HTF and breakout-confirmation variants, ranks them on the training
window, then validates the survivors out of sample.

Usage::

    python -m research.backtesting.trendline.monthly_study \
        --train 2022-05-01:2024-12-31 --oos 2025-01-01:2026-12-10 \
        --out /tmp/opencode/monthly_study.json

Nothing here touches a broker; it reads the local bid/ask CSVs only.
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import pandas as pd

from research.backtesting.feed import load_bid_ask, resample_bid_ask
from research.backtesting.trendline.portfolio import run_portfolio
from research.backtesting.trendline.presets import build_monthly
from research.backtesting.trendline.signals import prepare
from research.backtesting.trendline.stats import summarize_portfolio

SYMBOLS = ("XAUUSD", "BTCUSD")
TIMEFRAMES = ("15min", "30min")
RRS = (1.2, 1.5, 1.8, 2.0, 2.5)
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
TARGETS = {
    "positive_months_pct": 75.0,
    "worst_month_pct": -8.0,
    "profit_factor": 1.35,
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


def _gates(metrics: dict) -> dict:
    return {
        "positive_months": metrics["positive_months_pct"] >= TARGETS["positive_months_pct"],
        "worst_month": metrics["worst_month_pct"] >= TARGETS["worst_month_pct"],
        "profit_factor": metrics["profit_factor"] >= TARGETS["profit_factor"],
    }


def _score(metrics: dict) -> tuple:
    """Rank green months first, then worst month, PF, and a shallow drawdown.

    Gate count alone is misleading: a config that scrapes one gate while losing
    in two thirds of its months would outrank a coherent 60%-green config. The
    stated objective is monthly consistency, so positive-month share leads.
    """
    g = _gates(metrics)
    return (
        round(metrics["positive_months_pct"], 2),
        sum(g.values()),
        round(metrics["worst_month_pct"], 2),
        round(metrics["profit_factor"], 3),
        round(metrics["max_drawdown_pct"], 2),
        round(metrics["calmar_monthly"], 3),
    )


def _row(tf, rr, mgmt, htf, confirm, metrics) -> dict:
    return {
        "timeframe": tf,
        "rr": rr,
        "management": mgmt,
        "htf_minutes": htf,
        "confirm": confirm,
        "positive_months_pct": metrics["positive_months_pct"],
        "worst_month_pct": metrics["worst_month_pct"],
        "profit_factor": metrics["profit_factor"],
        "max_drawdown_pct": metrics["max_drawdown_pct"],
        "total_return_pct": metrics["total_return_pct"],
        "win_rate": metrics["win_rate"],
        "total_trades": metrics["total_trades"],
        "skipped": metrics["skipped"],
        "calmar_monthly": metrics["calmar_monthly"],
        "sortino": metrics["sortino"],
        "gates": _gates(metrics),
        "score": _score(metrics),
        "monthly": metrics["monthly"],
    }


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


def _default_ranges(args) -> tuple[tuple[str, str], tuple[str, str]]:
    train = tuple(args.train.split(":")) if args.train else ("2022-05-01", "2024-12-31")
    oos = tuple(args.oos.split(":")) if args.oos else ("2025-01-01", "2026-12-10")
    return train, oos  # type: ignore[return-value]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", default="2022-05-01:2024-12-31")
    parser.add_argument("--oos", default="2025-01-01:2026-12-10")
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument("--out", default="/tmp/opencode/monthly_study.json")
    parser.add_argument("--quick", action="store_true", help="one RR/management only")
    args = parser.parse_args()
    train, oos = _default_ranges(args)
    if args.quick:
        global RRS, MANAGEMENTS
        RRS = (1.5,)
        MANAGEMENTS = {"be": MANAGEMENTS["be"]}
    study = run_study(train, oos, top=args.top)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(study, indent=2, default=str))
    print(f"wrote {out}")
    print("best train rows:")
    for row in study["train"][:5]:
        print(
            f"  {row['timeframe']:>5} rr={row['rr']} {row['management']:>7} "
            f"htf={row['htf_minutes']} {row['confirm']:>16} "
            f"pos={row['positive_months_pct']:>5}% worst={row['worst_month_pct']:>7}% "
            f"pf={row['profit_factor']:.2f} dd={row['max_drawdown_pct']:>6}% "
            f"trades={row['total_trades']}"
        )
    print("validated:")
    for row in study["validated"][:5]:
        o = row["oos"]
        print(
            f"  {row['timeframe']:>5} rr={row['rr']} {row['management']:>7} "
            f"htf={row['htf_minutes']} {row['confirm']:>16} "
            f"pos={o['positive_months_pct']:>5}% worst={o['worst_month_pct']:>7}% "
            f"pf={o['profit_factor']:.2f} ret={o['total_return_pct']:>7}% "
            f"gates={row['oos_gates']}"
        )


if __name__ == "__main__":
    main()
