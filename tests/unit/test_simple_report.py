"""End-to-end run: output tree, dual regimes, determinism."""

import json

import pytest

from backtester.simple.runner import RunRequest, run_simple
from tests.unit.backtest_support import make_frame

PARAMS = {
    "length": 3,
    "sl_atr_period": 3,
    "trail_atr_period": 3,
    "ema_period": 5,
    "trend_filter": "off",
    "rr": 1.0,
    "sl_atr_mult": 0.5,
    "use_breakeven": False,
    "use_trailing": False,
    "no_trade_weekdays": [],
}


@pytest.fixture()
def data_root(tmp_path):
    folder = tmp_path / "mt5" / "history_2016_2026" / "XAUUSD"
    folder.mkdir(parents=True)
    make_frame(n=260, seed=3).to_csv(folder / "15min.csv", index=False)
    return tmp_path


def request(data_root, output, **overrides):
    values = {
        "symbol": "XAUUSD",
        "timeframe": "15min",
        "initial_balance": 10_000.0,
        "sizing": "fixed",
        "lot": 0.01,
        "data_dir": str(data_root),
        "output": str(output),
        "parameters": PARAMS,
    }
    values.update(overrides)
    return RunRequest(**values)


def test_run_writes_the_full_output_tree(data_root, tmp_path):
    outcome = run_simple(request(data_root, tmp_path / "out"))
    folder = outcome.directory
    for name in (
        "report.md",
        "metrics.json",
        "run_manifest.json",
        "trades_XAUUSD_15min_mt5.csv",
        "trades_XAUUSD_15min_delta.csv",
        "equity_curve_mt5.csv",
        "equity_curve_delta.csv",
    ):
        assert (folder / name).is_file(), name
    assert folder.name == f"XAUUSD_15min_{outcome.run_id}"


def test_report_has_one_section_per_fee_regime(data_root, tmp_path):
    outcome = run_simple(request(data_root, tmp_path / "out"))
    text = (outcome.directory / "report.md").read_text()
    assert "## Results — Trading fees (MT5/ECN profile)" in text
    assert "## Results — Delta Exchange fees & taxes (Delta profile)" in text
    assert "## Method" in text
    assert "next bar's open" in text
    assert outcome.run_id in text


def test_manifest_records_data_and_code_provenance(data_root, tmp_path):
    outcome = run_simple(request(data_root, tmp_path / "out"))
    record = json.loads((outcome.directory / "run_manifest.json").read_text())
    assert record["data"]["source"] == "mt5_history_2016_2026"
    assert record["data"]["sha256"].startswith("sha256:")
    assert record["code_hash"].startswith("sha256:")
    assert record["rows_used"] == 260
    assert record["parameters"]["rr"] == 1.0
    assert [entry["profile"] for entry in record["fee_regimes"]] == ["mt5", "delta"]


def test_metrics_json_has_both_regimes(data_root, tmp_path):
    outcome = run_simple(request(data_root, tmp_path / "out"))
    payload = json.loads((outcome.directory / "metrics.json").read_text())
    assert set(payload["regimes"]) == {"mt5", "delta"}
    for block in payload["regimes"].values():
        assert block["metrics"]["initial_balance"] == 10_000.0
        assert block["costs"]["spread_bps"] >= 0


def test_same_inputs_produce_identical_bytes(data_root, tmp_path):
    first = run_simple(request(data_root, tmp_path / "a"))
    second = run_simple(request(data_root, tmp_path / "b"))
    assert first.run_id == second.run_id
    for name in ("report.md", "metrics.json", "trades_XAUUSD_15min_mt5.csv"):
        assert (first.directory / name).read_bytes() == (second.directory / name).read_bytes()


def test_split_adds_train_and_test_blocks(data_root, tmp_path):
    outcome = run_simple(request(data_root, tmp_path / "out", split="2025-01-08"))
    text = (outcome.directory / "report.md").read_text()
    assert "### Train (before split)" in text
    assert "### Test (split onwards)" in text
    payload = json.loads((outcome.directory / "metrics.json").read_text())
    assert payload["regimes"]["mt5"]["split"]["split"].startswith("2025-01-08")


def test_missing_symbol_data_is_reported_not_fabricated(data_root, tmp_path):
    with pytest.raises(ValueError, match="No historical data"):
        run_simple(request(data_root, tmp_path / "out", symbol="BTCUSD"))
