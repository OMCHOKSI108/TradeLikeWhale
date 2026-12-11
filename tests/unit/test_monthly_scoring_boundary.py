from strategies.TrendlineBreakTrendVol.python import monthly_scoring, monthly_study


def test_monthly_study_uses_focused_scoring_helpers() -> None:
    assert monthly_study._gates is monthly_scoring.gates
    assert monthly_study._score is monthly_scoring.score
    assert monthly_study._row is monthly_scoring.row
