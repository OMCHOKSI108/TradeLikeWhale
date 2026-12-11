from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_performance_history_route_has_no_direct_database_dependency():
    source = (ROOT / "apps/api/routes/history/get_performance_metrics.py").read_text()

    assert "get_db" not in source
    assert "Depends(get_db)" not in source
