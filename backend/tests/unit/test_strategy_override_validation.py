import pytest

import strategies.registry as registry


def test_registry_rejects_missing_declared_compatibility_artifact(tmp_path, monkeypatch):
    bundle = tmp_path / "Demo"
    (bundle / "python").mkdir(parents=True)
    (bundle / "python/strategy_v1.py").write_text("def decide(): pass\n")
    (bundle / "strategy.yaml").write_text(
        "id: Demo\n"
        "version: '1.0'\n"
        "status: draft\n"
        "implementation: python/strategy_v1.py\n"
        "runtime: strategies.runtime:EnsembleLiveStrategy\n"
        "artifacts:\n"
        "  pinescript: pinescript/strategy_v1.pine\n"
        "  mql5: null\n"
    )
    (bundle / "CHANGELOG.md").write_text("")
    (bundle / "backtests").mkdir()
    (bundle / "backtests/README.md").write_text("")
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    monkeypatch.setattr(registry, "names", lambda: ["Demo"])

    with pytest.raises(ValueError, match="invalid pinescript"):
        registry.spec("Demo")


def test_runtime_rejects_factory_without_decide_protocol(tmp_path, monkeypatch):
    bundle = tmp_path / "Broken"
    (bundle / "python").mkdir(parents=True)
    (bundle / "python/strategy_v1.py").write_text("class Strategy:\n    pass\n")
    (bundle / "strategy.yaml").write_text(
        "id: Broken\n"
        "version: '1.0'\n"
        "status: draft\n"
        "implementation: python/strategy_v1.py\n"
        "runtime: strategies.runtime:EnsembleLiveStrategy\n"
        "artifacts:\n"
        "  pinescript: null\n"
        "  mql5: null\n"
    )
    (bundle / "CHANGELOG.md").write_text("")
    (bundle / "backtests").mkdir()
    (bundle / "backtests/README.md").write_text("")
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    monkeypatch.setattr(registry, "names", lambda: ["Broken"])
    monkeypatch.setattr(
        registry.importlib,
        "import_module",
        lambda _name: type("Module", (), {"Strategy": staticmethod(lambda _params: object())})(),
    )

    with pytest.raises(ValueError, match="decide"):
        registry.build_runtime("Broken", {})


def test_registry_rejects_non_string_yaml_override_timeframe(tmp_path, monkeypatch):
    bundle = tmp_path / "InvalidTimeframe"
    (bundle / "python").mkdir(parents=True)
    (bundle / "python/strategy_v1.py").write_text("")
    (bundle / "strategy.yaml").write_text(
        "id: InvalidTimeframe\n"
        "version: '1.0'\n"
        "status: draft\n"
        "implementation: python/strategy_v1.py\n"
        "runtime: strategies.runtime:EnsembleLiveStrategy\n"
        "artifacts:\n"
        "  pinescript: null\n"
        "  mql5: null\n"
        "overrides:\n"
        "  USDJPY:\n"
        "    timeframe: [15min]\n"
    )
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    monkeypatch.setattr(registry, "names", lambda: ["InvalidTimeframe"])

    with pytest.raises(ValueError, match="invalid override for USDJPY"):
        registry.spec("InvalidTimeframe")


def test_registry_rejects_bundle_without_changelog_or_backtest_home(tmp_path, monkeypatch):
    bundle = tmp_path / "IncompleteBundle"
    (bundle / "python").mkdir(parents=True)
    (bundle / "python/strategy_v1.py").write_text("")
    (bundle / "strategy.yaml").write_text(
        "id: IncompleteBundle\n"
        "version: '1.0'\n"
        "status: draft\n"
        "implementation: python/strategy_v1.py\n"
        "runtime: strategies.runtime:EnsembleLiveStrategy\n"
        "artifacts:\n"
        "  pinescript: null\n"
        "  mql5: null\n"
    )
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    monkeypatch.setattr(registry, "names", lambda: ["IncompleteBundle"])

    with pytest.raises(ValueError, match="missing CHANGELOG.md"):
        registry.spec("IncompleteBundle")
