"""PDHL remains available as an archived research-only engine."""


def test_pdhl_engine_is_owned_by_research_archive() -> None:
    from research.archive.pdhl.job import run_job

    assert run_job.__module__ == "research.archive.pdhl.job"
