import pytest

from backend.live_smoke import authorize_live_smoke


def test_live_smoke_requires_explicit_flags_and_balance_ceiling():
    with pytest.raises(RuntimeError, match="--live"):
        authorize_live_smoke({"LIVE_TRADING_ALLOWED": "true"}, 10.0)
    with pytest.raises(RuntimeError, match="LIVE_TRADING_ALLOWED"):
        authorize_live_smoke({"LIVE_SMOKE": "true"}, 10.0)
    with pytest.raises(RuntimeError, match="ceiling"):
        authorize_live_smoke(
            {"LIVE_SMOKE": "true", "LIVE_TRADING_ALLOWED": "true", "LIVE_SMOKE_MAX_BALANCE": "10"},
            10.01,
        )


def test_live_smoke_accepts_only_explicitly_authorized_small_account():
    authorize_live_smoke(
        {"LIVE_SMOKE": "true", "LIVE_TRADING_ALLOWED": "true", "LIVE_SMOKE_MAX_BALANCE": "10"}, 10.0
    )
