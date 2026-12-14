from strategies.TrendlineBreakTrendVol.python import partial, portfolio, simulate


def test_partial_close_helper_has_one_owner() -> None:
    assert simulate._maybe_partial is partial.maybe_partial
    assert portfolio._maybe_partial is partial.maybe_partial
