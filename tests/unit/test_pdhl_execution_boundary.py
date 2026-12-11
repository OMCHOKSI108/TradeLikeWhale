from research.backtesting.pdhl import execution, simulate


def test_pdhl_simulator_uses_focused_execution_helpers() -> None:
    assert simulate._open is execution.open_position
    assert simulate._trail is execution.update_trailing
