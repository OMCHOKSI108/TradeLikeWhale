#!/usr/bin/env bash
set -euo pipefail
# Exact reproduction of a stored BoomingBulls PDHL run (simulation only).
python -m research.backtesting.pdhl.cli \
  --symbol 'XAUUSD' \
  --timeframe 15min \
  --start 2023-01-01 \
  --end 2026-12-08 \
  --initial-balance 10000.0 \
  --out reports/pdhl/boomingbulls-pdhl-xauusd-m15-2023-2026
