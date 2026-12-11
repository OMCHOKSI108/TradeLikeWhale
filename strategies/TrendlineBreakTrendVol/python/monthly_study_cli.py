"""CLI for the monthly walk-forward study."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from strategies.TrendlineBreakTrendVol.python import monthly_study


def _default_ranges(args) -> tuple[tuple[str, str], tuple[str, str]]:
    train = tuple(args.train.split(":")) if args.train else ("2022-05-01", "2024-12-31")
    oos = tuple(args.oos.split(":")) if args.oos else ("2025-01-01", "2026-12-10")
    return train, oos  # type: ignore[return-value]


def main() -> None:
    parser = argparse.ArgumentParser(description="Monthly walk-forward study")
    parser.add_argument("--train", default="2022-05-01:2024-12-31")
    parser.add_argument("--oos", default="2025-01-01:2026-12-10")
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument("--out", default="/tmp/opencode/monthly_study.json")
    parser.add_argument("--quick", action="store_true", help="one RR/management only")
    args = parser.parse_args()
    train, oos = _default_ranges(args)
    if args.quick:
        monthly_study.RRS = (1.5,)
        monthly_study.MANAGEMENTS = {"be": monthly_study.MANAGEMENTS["be"]}
    study = monthly_study.run_study(train, oos, top=args.top)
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
        oos = row["oos"]
        print(
            f"  {row['timeframe']:>5} rr={row['rr']} {row['management']:>7} "
            f"htf={row['htf_minutes']} {row['confirm']:>16} "
            f"pos={oos['positive_months_pct']:>5}% worst={oos['worst_month_pct']:>7}% "
            f"pf={oos['profit_factor']:.2f} ret={oos['total_return_pct']:>7}% "
            f"gates={row['oos_gates']}"
        )


if __name__ == "__main__":
    main()
