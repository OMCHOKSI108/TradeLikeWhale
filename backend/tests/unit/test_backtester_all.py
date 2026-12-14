from backtester.cli import all_config_errors, all_configs, parser


def test_all_mode_expands_yaml_strategy_symbols_and_timeframes():
    args = parser().parse_args(["--all"])
    configs = all_configs(args)

    assert len(configs) == 20
    assert {config.strategy for config in configs} == {
        "EnsembleBestStrategy",
        "Luxalgo",
        "MomentumBreakoutV1",
        "OptimizedUSDBest",
        "ScalpingProV2",
        "TrendFollowerDCA",
        "TrendlineBreakTrendVol",
    }
    assert all(config.symbol and config.timeframe for config in configs)
    assert {config.symbol for config in configs} >= {"EURUSD", "GBPUSD", "USDJPY"}
    assert not any("Unsupported backtest symbol" in error for error in all_config_errors(args))


def test_single_run_parser_remains_the_default():
    args = parser().parse_args(["--symbol", "EURUSD", "--timeframe", "15min"])

    assert not args.all
