import json
from pathlib import Path

import pytest

from strategies.EnsembleBestStrategy.python.strategy_v1 import EnsembleStrategy

CASES = json.loads(Path("backend/tests/fixtures/ensemble_signals.json").read_text())


@pytest.mark.parametrize("case", CASES)
def test_preserved_signal_decisions_and_scores(case):
    decision, score = EnsembleStrategy(config=case["config"]).generate_signal(case["row"])
    assert decision == case["expected"][0]
    assert score == pytest.approx(case["expected"][1])
