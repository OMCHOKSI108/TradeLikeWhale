"""Reproducibility metadata emitted for each canonical backtest run."""

import json
from hashlib import sha256

from backtester.report import build_report, write_reports
from research.backtesting.workflow.engine import run
from tests.unit.backtest_support import config, make_frame


def test_report_writer_emits_markdown_and_reproduction_manifest(tmp_path):
    result = run(config(), frame=make_frame(420))
    paths = write_reports(result, "crypto", name="manifest", output_dir=tmp_path)

    assert paths["markdown"].endswith("manifest.md")
    assert paths["manifest"].endswith("manifest.run.json")
    assert "# Backtest:" in open(paths["markdown"]).read()
    manifest = json.loads(open(paths["manifest"]).read())
    assert manifest["schema_version"] == 1
    assert manifest["engine"] == "backtester"
    assert manifest["config_hash"].startswith("sha256:")
    assert manifest["dataset"]["path"] == "<in-memory>"


def test_canonical_report_identifies_the_backtester_engine():
    report = build_report(run(config(), frame=make_frame(420)), "crypto")

    assert report["engine"] == "backtester"


def test_run_manifest_hashes_yaml_declared_strategy_source(tmp_path):
    result = run(config(strategy="EnsembleBestStrategy"), frame=make_frame(420))
    paths = write_reports(result, "crypto", name="canonical", output_dir=tmp_path)

    manifest = json.loads(open(paths["manifest"]).read())
    source = "strategies/EnsembleBestStrategy/python/strategy_v1.py"
    expected = sha256(open(source, "rb").read()).hexdigest()
    assert manifest["strategy_source"] == source
    assert manifest["strategy_source_hash"] == f"sha256:{expected}"
