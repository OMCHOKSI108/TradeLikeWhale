"""Canonical ownership checks for research position sizing."""

from pathlib import Path


def test_position_sizing_is_owned_by_backend_core():
    from backend.core.risk.position_sizing import RiskManager

    assert RiskManager.__module__ == "backend.core.risk.position_sizing"
    assert not Path("core/risk/position_sizing.py").exists()
