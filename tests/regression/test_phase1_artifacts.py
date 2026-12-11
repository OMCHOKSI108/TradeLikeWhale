from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_retired_trade_launcher_is_not_part_of_the_runtime():
    assert not (ROOT / "trade.py").exists()


def test_duplicate_mql5_v2_copy_is_not_kept_at_the_legacy_root():
    assert not (ROOT / "mql5_scripts/LuxAlgo_TrendlineBreakout_EA_V2.mq5").exists()
