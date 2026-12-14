from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_performance_history_route_has_no_direct_database_dependency():
    source = (ROOT / "backend/api/routes/history/get_performance_metrics.py").read_text()

    assert "get_db" not in source
    assert "Depends(get_db)" not in source
