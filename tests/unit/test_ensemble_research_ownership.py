"""The Ensemble research engine is owned by its strategy bundle."""


def test_ensemble_research_engine_is_owned_by_strategy_bundle() -> None:
    from strategies.EnsembleBestStrategy.python.optimization import (
        prepare_backtest_df,
    )

    assert prepare_backtest_df.__module__ == (
        "strategies.EnsembleBestStrategy.python.optimization.preparation"
    )
