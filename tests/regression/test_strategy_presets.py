import json
from pathlib import Path


def test_all_existing_strategy_presets_are_accounted_for():
    expected = {
        "EnsembleBestStrategy",
        "MomentumBreakoutV1",
        "OptimizedUSDBest",
        "ScalpingProV2",
        "TrendFollowerDCA",
    }
    primary = Path("trading_backend/strategy")
    assert {path.stem for path in primary.glob("*.json")} == expected
    for name in expected:
        document = json.loads((primary / f"{name}.json").read_text())
        assert document["strategy_name"] == name
        assert document["symbols"]
        assert document == json.loads((Path("server/strategy") / f"{name}.json").read_text())
