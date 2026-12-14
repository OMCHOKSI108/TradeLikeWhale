from pathlib import Path

from backend.services.strategy_mutation_service import StrategyMutationService


def test_strategy_router_delegates_document_mutation_to_service():
    source = Path("backend/api/routes/strategies.py").read_text()
    assert "StrategyMutationService" in source
    assert "from jsonschema import validate" not in source
    assert "from backend.shared.persistence.state import write_state" not in source
    assert "from strategies.registry import ROOT" not in source


def test_strategy_mutation_service_validates_and_persists_document(tmp_path, monkeypatch):
    from backend.services import strategy_mutation_service as module

    bundle = tmp_path / "Example"
    bundle.mkdir()
    (bundle / "schema.json").write_text('{"type":"object","required":["symbols"]}')
    monkeypatch.setattr(module, "ROOT", tmp_path)
    writes = []
    document = {"symbols": {"EURUSD": {"enabled": False}}}

    service = StrategyMutationService(
        load_strategy=lambda name: {"name": name},
        write_strategy_state=lambda key, value: writes.append((key, value)),
    )
    monkeypatch.setattr(module, "validate_parameters", lambda _params: None)

    assert service.update("Example", document) == {"status": "updated", "strategy": "Example"}
    assert writes == [("strategy:Example", document)]
