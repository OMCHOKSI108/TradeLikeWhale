from strategies.TrendlineBreakTrendVol.python import monthly_study, monthly_study_cli


def test_monthly_study_cli_is_separate_but_legacy_main_remains() -> None:
    assert monthly_study.main.__module__ == "strategies.TrendlineBreakTrendVol.python.monthly_study"
    assert (
        monthly_study_cli.main.__module__
        == "strategies.TrendlineBreakTrendVol.python.monthly_study_cli"
    )
