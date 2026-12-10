#!/usr/bin/env bash
set -euo pipefail
# Exact reproduction of a stored run (simulation only).
python -m research.backtesting.trendline.cli \
  --preset trend_vol_balanced \
  --symbol 'XAUUSD' \
  --timeframe 30min \
  --start 2023-01-01 --end 2026-12-08 \
  --initial-balance 10000.0 \
  --out reports/trendline/xauusd-m30-trend-vol-balanced-2023-2026
