import pytest

from backend.services.backtest_service import (
    ReportNotFound,
    RunNotFound,
    list_reports,
    report_file,
    run_directory,
)


def test_backtest_service_rejects_path_traversal(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))

    with pytest.raises(RunNotFound):
        run_directory("../outside")


def test_backtest_service_rejects_unknown_run(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))

    with pytest.raises(RunNotFound):
        run_directory("missing-run")


def test_backtest_service_lists_canonical_markdown_and_manifest_files(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    (tmp_path / "run.md").write_text("# report")
    (tmp_path / "run.run.json").write_text("{}")
    (tmp_path / "run.tmp").write_text("temporary")

    names = {item["name"] for item in list_reports()}
    assert names == {"run.md", "run.run.json"}


def test_backtest_service_resolves_only_existing_report_files(tmp_path, monkeypatch):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))
    report = tmp_path / "run.md"
    report.write_text("# report")

    assert report_file("run.md") == report.resolve()


@pytest.mark.parametrize("name", ["../run.md", "run.txt", "missing.md"])
def test_backtest_service_rejects_unsafe_or_missing_report_files(tmp_path, monkeypatch, name):
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path))

    with pytest.raises(ReportNotFound, match="Report not found"):
        report_file(name)
