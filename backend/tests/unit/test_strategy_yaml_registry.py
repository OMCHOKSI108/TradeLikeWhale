"""Canonical YAML metadata contracts for retained strategy bundles."""

from pathlib import Path

import pytest

import strategies.registry as registry
from strategies.registry import names, spec


def test_each_retained_strategy_has_a_yaml_spec_and_existing_python_reference():
    for name in names():
        document = spec(name)
        assert document["id"] == name
        assert document["implementation"].startswith("python/")
        assert document["implementation"].endswith(".py")
        assert ":" in document["runtime"]
        assert (Path("strategies") / name / document["implementation"]).is_file()
        assert document["status"] in {"draft", "backtesting", "paper", "live", "retired"}


def test_each_retained_strategy_declares_compatibility_artifacts_and_backtest_home():
    for name in names():
        artifacts = spec(name)["artifacts"]
        assert set(artifacts) == {"pinescript", "mql5"}
        assert all(value is None or isinstance(value, str) for value in artifacts.values())
        for value in artifacts.values():
            if value is not None:
                assert (Path("strategies") / name / value).resolve().is_file()
                assert not value.startswith("../")
        assert (Path("strategies") / name / "backtests/README.md").is_file()
        assert (Path("strategies") / name / "CHANGELOG.md").is_file()


def test_yaml_spec_is_metadata_only_and_does_not_change_json_contract():
    from strategies.registry import load

    for name in names():
        document = load(name)
        assert document["strategy_name"] == name
        assert "symbols" in document


def test_runtime_is_loaded_from_each_bundle_implementation():
    runtime = registry.build_runtime("EnsembleBestStrategy", {})

    assert runtime.__class__.__module__ == "strategies.EnsembleBestStrategy.python.strategy_v1"
    assert callable(runtime.decide)


def test_target_registry_discovers_yaml_bundles_without_legacy_json(tmp_path, monkeypatch):
    bundle = tmp_path / "YamlOnly"
    bundle.mkdir()
    (bundle / "strategy.yaml").write_text("id: YamlOnly\n")
    monkeypatch.setattr(registry, "ROOT", tmp_path)

    assert registry.names() == ["YamlOnly"]


def test_registry_rejects_incomplete_yaml_runtime_contract(tmp_path, monkeypatch):
    bundle = tmp_path / "Incomplete"
    (bundle / "python").mkdir(parents=True)
    (bundle / "python/strategy_v1.py").write_text("")
    (bundle / "strategy.yaml").write_text(
        "id: Incomplete\n"
        "implementation: python/strategy_v1.py\n"
        "artifacts:\n"
        "  pinescript: null\n"
        "  mql5: null\n"
    )
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    monkeypatch.setattr(registry, "names", lambda: ["Incomplete"])

    with pytest.raises(ValueError, match="version"):
        registry.spec("Incomplete")


def test_registry_rejects_invalid_yaml_override_parameters(tmp_path, monkeypatch):
    bundle = tmp_path / "InvalidOverrides"
    (bundle / "python").mkdir(parents=True)
    (bundle / "python/strategy_v1.py").write_text(
        "class Strategy:\n    def decide(self, frame): pass\n"
    )
    (bundle / "strategy.yaml").write_text(
        "id: InvalidOverrides\n"
        "version: '1.0'\n"
        "status: draft\n"
        "implementation: python/strategy_v1.py\n"
        "runtime: strategies.runtime:EnsembleLiveStrategy\n"
        "artifacts:\n"
        "  pinescript: null\n"
        "  mql5: null\n"
        "overrides:\n"
        "  USDJPY:\n"
        "    timeframe: 2hr\n"
        "    params:\n"
        "      ema_fast: 20\n"
        "      ema_slow: 10\n"
    )
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    monkeypatch.setattr(registry, "names", lambda: ["InvalidOverrides"])

    with pytest.raises(ValueError, match="invalid override for USDJPY"):
        registry.spec("InvalidOverrides")
