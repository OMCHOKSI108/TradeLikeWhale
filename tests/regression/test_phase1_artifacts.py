from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_retired_trade_launcher_is_not_part_of_the_runtime():
    assert not (ROOT / "trade.py").exists()
