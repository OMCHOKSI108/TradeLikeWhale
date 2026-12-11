import pytest

from backend.services.readiness_service import ReadinessService


def test_readiness_service_returns_ready_after_successful_database_check():
    calls = []
    service = ReadinessService(check_database=lambda: calls.append("checked"))

    assert service.check() == {"status": "ready"}
    assert calls == ["checked"]


def test_readiness_service_preserves_database_failures_for_http_layer():
    service = ReadinessService(
        check_database=lambda: (_ for _ in ()).throw(ConnectionError("database offline"))
    )

    with pytest.raises(ConnectionError, match="database offline"):
        service.check()
