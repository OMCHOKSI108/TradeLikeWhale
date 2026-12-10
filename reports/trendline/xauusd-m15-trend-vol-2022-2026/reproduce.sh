#!/usr/bin/env bash
set -euo pipefail
# Exact reproduction of a stored run (simulation only).
python -m research.backtesting.trendline.cli \
  --preset trend_vol \
  --symbol 'XAUUSD' \
  --timeframe 15min \
  --start 2022-05-01 --end 2026-12-08 \
  --initial-balance 10000.0 \
  --out reports/trendline/xauusd-m15-trend-vol-2022-2026
