from datetime import UTC, datetime, timedelta

import pytest

from backend.services.status_service import StatusService


class Config:
    daily_loss_limit = 50.0
    daily_sl_enabled = True
    trading_provider = "mt5"


def service(snapshot, history=None):
    return StatusService(
        read_state=lambda _name, _default: snapshot,
        recent_trades=lambda _limit: history or [],
        load_config=lambda: Config(),
        now=lambda: datetime(2026, 12, 11, 12, 0, tzinfo=UTC),
    )


def test_stats_marks_recent_worker_snapshot_running_and_preserves_history():
    snapshot = {
        "updated_at": "2026-12-11T11:59:55+00:00",
        "running": True,
        "balance": 1000,
        "equity": 990,
        "daily_pnl": -12,
    }

    result = service(snapshot, [{"id": 1}]).stats()

    assert result["running"] is True
    assert result["stale"] is False
    assert result["daily_pnl"] == -12
    assert result["history"] == [{"id": 1}]


def test_stats_marks_old_snapshot_stale_and_stops_running():
    snapshot = {
        "updated_at": (
            datetime(2026, 12, 11, 11, 59, tzinfo=UTC) - timedelta(seconds=16)
        ).isoformat(),
        "running": True,
    }

    result = service(snapshot).stats()

    assert result["stale"] is True
    assert result["running"] is False


def test_connection_requires_fresh_snapshot_for_selected_provider():
    snapshot = {
        "updated_at": "2026-12-11T11:59:55+00:00",
        "provider": "delta",
        "broker_connected": True,
    }

    result = service(snapshot).connection("delta")

    assert result == {
        "source": "delta",
        "status": "connected",
        "error": None,
        "updated_at": snapshot["updated_at"],
    }


def test_connection_rejects_stale_or_different_provider_snapshot():
    snapshot = {
        "updated_at": "2026-12-11T11:59:00+00:00",
        "provider": "mt5",
        "broker_connected": True,
    }

    result = service(snapshot).connection("delta")

    assert result["source"] == "delta"
    assert result["status"] == "disconnected"
    assert result["error"] == "Worker snapshot is stale or belongs to another broker"


def test_risk_calculation_preserves_dashboard_contract():
    snapshot = {
        "updated_at": "2026-12-11T11:59:55+00:00",
        "daily_pnl": -75,
        "balance": 1000,
        "equity": 925,
        "active_trades": 2,
        "margin": 120,
        "margin_level": 770,
        "drawdown": 0.075,
    }

    result = service(snapshot).risk()

    assert result["daily_loss"] == 75
    assert result["risk_status"] == "limit_exceeded"
    assert result["max_drawdown"] == pytest.approx(7.5)
    assert result["dashboard"] == {
        "daily_loss": 75,
        "daily_loss_limit": 50.0,
        "total_open_positions": 2,
        "total_margin_used": 120,
        "account_balance": 1000,
        "account_equity": 925,
        "risk_level": "critical",
    }


def test_position_size_floors_to_volume_step():
    snapshot = {
        "updated_at": "2026-12-11T11:59:55+00:00",
        "equity": 1000,
        "symbol_metadata": {
            "EURUSD": {
                "tick_size": 0.0001,
                "tick_value": 10,
                "volume_step": 0.01,
                "volume_min": 0.01,
                "volume_max": 2.0,
            }
        },
    }

    result = service(snapshot).position_size("EURUSD", 1, 0.01)

    assert result == {"lot_size": 0.01, "risk_amount": 10.0, "risk_percent": 1}


def test_position_size_requires_fresh_metadata():
    snapshot = {"updated_at": "2026-12-11T11:59:55+00:00", "equity": 1000}

    with pytest.raises(ValueError, match="Fresh broker symbol metadata"):
        service(snapshot).position_size("EURUSD", 1, 0.01)
