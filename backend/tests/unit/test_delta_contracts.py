import pytest

from backtester.delta_contracts import delta_contract_for, delta_spec_from_product


def test_delta_btc_contract_uses_exchange_lot_and_tick_metadata():
    spec = delta_contract_for("BTCUSD")

    assert spec.contract_size == pytest.approx(0.001)
    assert spec.tick_size == pytest.approx(0.5)
    assert spec.leverage == pytest.approx(200.0)
    assert spec.maintenance_margin_rate == pytest.approx(0.0025)
    assert spec.maker_fee_rate == pytest.approx(0.0002)
    assert spec.taker_fee_rate == pytest.approx(0.0005)


def test_delta_paxg_contract_keeps_product_specific_fee_and_tick():
    spec = delta_contract_for("PAXGUSD")

    assert spec.contract_size == pytest.approx(0.001)
    assert spec.tick_size == pytest.approx(0.01)
    assert spec.leverage == pytest.approx(100.0)
    assert spec.maintenance_margin_rate == pytest.approx(0.005)
    assert spec.maker_fee_rate == pytest.approx(0.0001)
    assert spec.taker_fee_rate == pytest.approx(0.0001)


def test_delta_xaut_contract_is_distinct_from_mt5_xauusd():
    spec = delta_contract_for("XAUTUSD")

    assert spec.contract_size == pytest.approx(0.001)
    assert spec.tick_size == pytest.approx(0.01)
    assert spec.leverage == pytest.approx(100.0)
    assert spec.max_size == 52_000
    assert spec.maintenance_margin_rate == pytest.approx(0.005)


def test_delta_product_parser_converts_exchange_percentages_to_rates():
    spec = delta_spec_from_product(
        {
            "symbol": "ETHUSD",
            "contract_value": "0.01",
            "tick_size": "0.05",
            "position_size_limit": 500,
            "initial_margin": "0.5",
            "maintenance_margin": "0.25",
            "maker_commission_rate": "0.0002",
            "taker_commission_rate": "0.0005",
        }
    )

    assert spec.max_size == 500
    assert spec.leverage == pytest.approx(200.0)
    assert spec.maintenance_margin_rate == pytest.approx(0.0025)
    assert spec.as_contract().size == pytest.approx(0.01)
    assert spec.as_contract().point == pytest.approx(0.05)


def test_xauusd_is_not_guessed_as_a_delta_product():
    with pytest.raises(ValueError, match="no verified Delta product spec"):
        delta_contract_for("XAUUSD")


def test_delta_product_parser_rejects_incomplete_metadata():
    with pytest.raises(ValueError, match="contract_value"):
        delta_spec_from_product({"symbol": "BTCUSD", "tick_size": "0.5"})
