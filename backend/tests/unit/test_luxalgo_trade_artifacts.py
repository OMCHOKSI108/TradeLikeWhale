from pathlib import Path

from backtester.simple.manifest import pine_source
from backtester.simple.output import canonical_trades_path


def test_canonical_trade_path_uses_strategy_symbol_and_timeframe(tmp_path: Path):
    path = canonical_trades_path(
        tmp_path,
        strategy="Luxalgo",
        symbol="XAUTUSD",
        timeframe="15min",
        profile="delta",
        profile_count=1,
    )

    assert path == tmp_path / "Luxalgo" / "trades" / "luxalgo_xautusd_15min.csv"


def test_multiple_cost_profiles_are_not_overwritten(tmp_path: Path):
    path = canonical_trades_path(
        tmp_path,
        strategy="Luxalgo",
        symbol="PAXGUSD",
        timeframe="5min",
        profile="mt5",
        profile_count=2,
    )

    assert path == tmp_path / "Luxalgo" / "trades" / "luxalgo_paxgusd_5min_mt5.csv"


def test_luxalgo_manifest_provenance_points_to_the_bundle_pine_source():
    source = pine_source("Luxalgo")

    assert source["path"] == "strategies/Luxalgo/pinescript/luxalgo.pine"
    assert source["sha256"].startswith("sha256:")


def test_canonical_trade_path_distinguishes_simple_and_advanced_modes(tmp_path: Path):
    simple_path = canonical_trades_path(
        tmp_path,
        strategy="Luxalgo",
        symbol="XAUTUSD",
        timeframe="15min",
        profile="delta",
        profile_count=1,
        mode="simple",
    )
    advanced_path = canonical_trades_path(
        tmp_path,
        strategy="Luxalgo",
        symbol="XAUTUSD",
        timeframe="15min",
        profile="delta",
        profile_count=1,
        mode="advanced",
    )

    assert simple_path == tmp_path / "Luxalgo" / "trades" / "luxalgo_xautusd_15min_simple.csv"
    assert advanced_path == tmp_path / "Luxalgo" / "trades" / "luxalgo_xautusd_15min_advanced.csv"
