"""Offline tests never discover or import the broker diagnostic scripts."""

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    for name in list(os.environ):
        if name.startswith(("MT5_", "TRADING_", "JWT_", "RISK_", "DATABASE_", "REDIS_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("AUTO_START_BOT", "false")
    monkeypatch.setenv("ALLOW_LIVE_TRADING", "false")
