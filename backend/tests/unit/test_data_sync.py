"""Tests for incremental Delta and MT5 CSV synchronization."""

import csv
import io
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from backend.data_feeds.base import Candle
from backend.data_feeds.export import write_candles
from backend.data_feeds.sync import (
    discover_csvs,
    first_candle_time,
    last_candle_time,
    sync_all,
    target_closed_candle,
)


def _candle(ts: str, price: float = 100.0) -> Candle:
    return Candle(
        time_utc=datetime.fromisoformat(ts),
        open=price,
        high=price + 1.0,
        low=price - 1.0,
        close=price + 0.5,
        volume=10.0,
        spread=0.0,
    )


def test_discover_csvs_finds_delta_and_mt5_layouts(tmp_path):
    delta_csv = tmp_path / "delta" / "XAUTUSD" / "15min.csv"
    mt5_csv = tmp_path / "mt5" / "EURUSD" / "15min.csv"
    mt5_hist = tmp_path / "mt5" / "history_2016_2026" / "XAUUSD" / "1hr.csv"
    for path in (delta_csv, mt5_csv, mt5_hist):
        write_candles(path, [_candle("2026-12-10T00:00:00+00:00")])

    assert discover_csvs("delta", tmp_path) == [("XAUTUSD", "15min", delta_csv)]
    assert discover_csvs("mt5", tmp_path) == [
        ("EURUSD", "15min", mt5_csv),
        ("XAUUSD", "1hr", mt5_hist),
    ]
    assert discover_csvs("mt5", tmp_path, symbol="xauusd") == [("XAUUSD", "1hr", mt5_hist)]


def test_sync_all_appends_new_closed_candles_and_renders_progress(tmp_path):
    csv_path = tmp_path / "delta" / "XAUTUSD" / "15min.csv"
    initial = [
        _candle("2026-12-14T07:00:00+00:00", 4000.0),
        _candle("2026-12-14T07:15:00+00:00", 4001.0),
    ]
    write_candles(csv_path, initial)

    # Runtime is 08:05 UTC -> last closed 15min candle is 07:45 UTC (08:00 is still forming).
    now = datetime(2026, 12, 14, 8, 5, tzinfo=UTC)
    assert target_closed_candle(now, "15min") == datetime(2026, 12, 14, 7, 45, tzinfo=UTC)

    fetched = [
        _candle("2026-12-14T07:15:00+00:00", 4001.0),  # overlap should be ignored
        _candle("2026-12-14T07:30:00+00:00", 4002.0),
        _candle("2026-12-14T07:45:00+00:00", 4003.0),
        _candle("2026-12-14T08:00:00+00:00", 4004.0),  # forming bar should not be appended
    ]

    class _FakeFetcher:
        def fetch(
            self, symbol: str, timeframe: str, start: datetime, end: datetime
        ) -> list[Candle]:
            return [c for c in fetched if start <= c.time_utc <= end]

    output = io.StringIO()
    results = sync_all(
        "delta",
        data_dir=tmp_path,
        fetcher=_FakeFetcher(),
        now=now,
        delay=0.0,
        stream=output,
    )

    assert len(results) == 1
    assert results[0].added == 2
    assert last_candle_time(csv_path) == datetime(2026, 12, 14, 7, 45, tzinfo=UTC)
    with csv_path.open() as handle:
        rows = list(csv.DictReader(handle))
    assert [row["time_utc"] for row in rows] == [
        "2026-12-14T07:00:00+00:00",
        "2026-12-14T07:15:00+00:00",
        "2026-12-14T07:30:00+00:00",
        "2026-12-14T07:45:00+00:00",
    ]
    progress_text = output.getvalue()
    assert "100.0%" in progress_text
    assert "XAUTUSD 15min" in progress_text


def test_sync_all_stops_immediately_when_already_at_runtime_closed_candle(tmp_path):
    csv_path = tmp_path / "mt5" / "history_2016_2026" / "XAUUSD" / "15min.csv"
    write_candles(csv_path, [_candle("2026-12-14T07:45:00+00:00", 4003.0)])
    calls = 0

    class _CountingFetcher:
        def fetch(
            self, symbol: str, timeframe: str, start: datetime, end: datetime
        ) -> list[Candle]:
            nonlocal calls
            calls += 1
            return []

    output = io.StringIO()
    results = sync_all(
        "mt5",
        data_dir=tmp_path,
        fetcher=_CountingFetcher(),
        now=datetime(2026, 12, 14, 8, 5, tzinfo=UTC),
        delay=0.0,
        backfill=False,
        stream=output,
    )
    assert calls == 0
    assert results[0].added == 0
    assert results[0].backfilled == 0
    assert "up-to-date" in output.getvalue()


def test_sync_all_backfills_earlier_candles_and_appends_newer_candles(tmp_path):
    csv_path = tmp_path / "delta" / "XAUTUSD" / "5min.csv"
    write_candles(
        csv_path,
        [
            _candle("2026-12-14T07:00:00+00:00", 4000.0),
            _candle("2026-12-14T07:05:00+00:00", 4001.0),
        ],
    )
    dataset = [
        _candle("2026-12-10T06:50:00+00:00", 3995.0),  # across >3-day gap to trigger weekend probe
        _candle("2026-12-14T06:50:00+00:00", 3998.0),
        _candle("2026-12-14T06:55:00+00:00", 3999.0),
        _candle("2026-12-14T07:00:00+00:00", 4000.0),  # overlap at start
        _candle("2026-12-14T07:05:00+00:00", 4001.0),  # overlap at end
        _candle("2026-12-14T07:10:00+00:00", 4002.0),
        _candle("2026-12-14T07:15:00+00:00", 4003.0),  # forming at 07:16 -> ignored
    ]

    class _FakeFetcher:
        def fetch(
            self, symbol: str, timeframe: str, start: datetime, end: datetime
        ) -> list[Candle]:
            return [c for c in dataset if start <= c.time_utc <= end]

    output = io.StringIO()
    results = sync_all(
        "delta",
        data_dir=tmp_path,
        fetcher=_FakeFetcher(),
        now=datetime(2026, 12, 14, 7, 16, tzinfo=UTC),
        delay=0.0,
        stream=output,
    )
    assert results[0].backfilled == 3
    assert results[0].added == 1
    assert first_candle_time(csv_path) == datetime(2026, 12, 10, 6, 50, tzinfo=UTC)
    assert last_candle_time(csv_path) == datetime(2026, 12, 14, 7, 10, tzinfo=UTC)
    with csv_path.open() as handle:
        rows = list(csv.DictReader(handle))
    assert [row["time_utc"] for row in rows] == [
        "2026-12-10T06:50:00+00:00",
        "2026-12-14T06:50:00+00:00",
        "2026-12-14T06:55:00+00:00",
        "2026-12-14T07:00:00+00:00",
        "2026-12-14T07:05:00+00:00",
        "2026-12-14T07:10:00+00:00",
    ]
    assert "backfill +3 older bars" in output.getvalue()


def test_data_sync_entrypoints_exist_and_expose_help():
    for script in ("data/sync_delta.py", "data/sync_mt5.py"):
        assert Path(script).is_file()
        proc = subprocess.run(
            [sys.executable, script, "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0
        assert "--symbol" in proc.stdout
        assert "--timeframe" in proc.stdout


def test_sync_mt5_delegates_to_docker_worker_when_gateway_dns_unreachable(
    monkeypatch, tmp_path
):
    import data.sync_mt5 as sync_mt5

    monkeypatch.delenv(sync_mt5.DOCKER_ENV_FLAG, raising=False)
    monkeypatch.setenv("MT5_GATEWAY_URL", "http://mt5-gateway:8010")
    monkeypatch.setattr(sync_mt5, "_host_resolves", lambda host: False)
    monkeypatch.setattr(sync_mt5, "_compose_running_services", lambda path: {"mt5-gateway"})
    monkeypatch.setattr(sync_mt5.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(sync_mt5, "load_dotenv", lambda: None)

    recorded: list[list[str]] = []

    def _fake_run(cmd, check=False):
        recorded.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(sync_mt5.subprocess, "run", _fake_run)
    code = sync_mt5.main(["--symbol", "EURUSD", "--data-dir", str(tmp_path)])
    assert code == 0
    assert len(recorded) == 1
    cmd = recorded[0]
    assert "trading-worker" in cmd
    assert f"{tmp_path}:/mnt/sync_data" in cmd
    assert "--data-dir" in cmd and "/mnt/sync_data" in cmd


def test_sync_mt5_errors_clearly_when_mt5_gateway_container_not_running(monkeypatch, capsys):
    import data.sync_mt5 as sync_mt5

    monkeypatch.delenv(sync_mt5.DOCKER_ENV_FLAG, raising=False)
    monkeypatch.setenv("MT5_GATEWAY_URL", "http://mt5-gateway:8010")
    monkeypatch.setattr(sync_mt5, "_host_resolves", lambda host: False)
    monkeypatch.setattr(sync_mt5, "_compose_running_services", lambda path: {"api"})
    monkeypatch.setattr(sync_mt5.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(sync_mt5, "load_dotenv", lambda: None)

    assert sync_mt5.main([]) == 1
    assert "container-mt5" in capsys.readouterr().err


def test_mt5_gateway_fetcher_adds_container_profile_hint_on_500(monkeypatch):
    import httpx
    import pytest

    from backend.data_feeds.sync_sources import Mt5GatewayFetcher

    fetcher = Mt5GatewayFetcher("http://mt5-gateway:8010", "tok")
    request = httpx.Request("GET", "http://mt5-gateway:8010/v1/candles")
    response = httpx.Response(500, request=request)
    err = httpx.HTTPStatusError("Server error '500 Internal Server Error'", request=request, response=response)

    def _fail(*args, **kwargs):
        raise err

    monkeypatch.setattr(fetcher.feed, "history", _fail)
    with pytest.raises(RuntimeError, match="container-mt5"):
        fetcher.fetch(
            "EURUSD",
            "1hr",
            datetime(2026, 12, 12, tzinfo=UTC),
            datetime(2026, 12, 14, tzinfo=UTC),
        )

