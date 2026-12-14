"""Offline MT5 trade-export loading contracts."""

import json

from backtester.parity import load_trade_export


def test_json_trade_export_accepts_a_trade_list(tmp_path):
    path = tmp_path / "mt5.json"
    path.write_text(
        json.dumps({"trades": [{"side": "BUY", "entry_time": "2026-01-01T00:00:00+00:00"}]})
    )
    assert load_trade_export(path)[0]["side"] == "BUY"


def test_csv_trade_export_is_loaded_without_network_access(tmp_path):
    path = tmp_path / "mt5.csv"
    path.write_text("side,entry_time,entry_price,net_pnl\nSELL,2026-01-01T00:00:00+00:00,10,2\n")
    assert load_trade_export(path)[0]["entry_price"] == 10.0


def test_mt5_html_trade_export_is_normalized(tmp_path):
    path = tmp_path / "tester.html"
    path.write_text("""
    <table>
      <tr><th>Side</th><th>Entry Time</th><th>Entry Price</th><th>Exit Time</th><th>Exit Price</th><th>Net P&amp;L</th></tr>
      <tr><td>BUY</td><td>2026-01-01T00:00:00+00:00</td><td>100.0</td><td>2026-01-01T01:00:00+00:00</td><td>101.0</td><td>10.0</td></tr>
    </table>
    """)

    trades = load_trade_export(path)

    assert trades == [
        {
            "side": "BUY",
            "entry_time": "2026-01-01T00:00:00+00:00",
            "entry_price": 100.0,
            "exit_time": "2026-01-01T01:00:00+00:00",
            "exit_price": 101.0,
            "net_pnl": 10.0,
        }
    ]
