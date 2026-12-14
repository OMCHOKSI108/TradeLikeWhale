from pathlib import Path
from types import SimpleNamespace

from backend.core.strategies.resolution import resolve
from strategies.registry import spec


def test_strategy_resolution_has_a_backend_owner() -> None:
    assert resolve.__module__ == "backend.core.strategies.resolution"
    assert not Path("core/strategies/resolution.py").exists()


def test_technical_ensemble_resolution_uses_yaml_overrides_without_legacy_report(
    monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    config = SimpleNamespace(
        active_strategy_name="Technical_Ensemble",
        strategy_params={},
    )

    parameters, timeframe = resolve(config, "USDJPY")

    assert timeframe == "15min"
    assert parameters["ema_fast"] == 90
    assert parameters["ema_slow"] == 179
    assert parameters["tp_atr"] == 1.862618463453606


def test_explicit_strategy_document_still_has_highest_parameter_precedence(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    config = SimpleNamespace(
        active_strategy_name="Technical_Ensemble",
        strategy_params={"USDJPY": {"tp_atr": 3.25}},
    )
    document = {
        "symbols": {
            "USDJPY": {
                "timeframe": "1hr",
                "hyperparameters": {"ema_fast": 12},
            }
        }
    }

    parameters, timeframe = resolve(config, "USDJPY", document)

    assert timeframe == "1hr"
    assert parameters["ema_fast"] == 12
    assert parameters["tp_atr"] == 3.25


def test_ensemble_yaml_contains_all_migrated_symbol_overrides():
    root = Path(__file__).resolve().parents[3]
    overrides = spec("EnsembleBestStrategy")["overrides"]

    assert set(overrides) == {"EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"}
    assert not (root / "reports/startegy.json").exists()
