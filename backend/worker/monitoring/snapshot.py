from datetime import UTC, datetime

from backend.shared.persistence.repositories.trades import sync_trade_db
from backend.shared.persistence.state import read_state, write_state


def publish(runtime):
    account = runtime.broker.account()
    positions = runtime.broker.positions()
    day = datetime.now(UTC).date().isoformat()
    daily_key = f"daily:{runtime.settings.trading_mode}:{runtime.account}"
    baseline = read_state(daily_key, {})
    if baseline.get("day") != day:
        baseline = {"day": day, "balance": account["balance"], "peak": account["equity"]}
    baseline["peak"] = max(baseline["peak"], account["equity"])
    runtime.daily_pnl = account["equity"] - baseline["balance"]
    drawdown = (baseline["peak"] - account["equity"]) / baseline["peak"] if baseline["peak"] else 0
    write_state(daily_key, baseline)
    write_state(
        "worker",
        {
            **account,
            "running": bool(runtime.running_strategy_count()) or runtime.gate.active,
            "daily_pnl": runtime.daily_pnl,
            "active_trades": len(positions),
            "open_positions": positions,
            "last_error": runtime.last_error,
            "mode": runtime.settings.trading_mode,
            "provider": runtime.settings.trading_provider,
            "broker_connected": True,
            "drawdown": drawdown,
            "symbol_metadata": runtime.metadata,
            "updated_at": datetime.now(UTC).isoformat(),
        },
    )
    if hasattr(runtime.broker, "state"):
        write_state("paper", runtime.broker.state)
    return drawdown


def synchronize(runtime):
    try:
        symbols = runtime.broker.symbols()
        source = "delta" if getattr(runtime.broker, "name", "mt5") == "delta" else "mt5"
        write_state(f"symbols:{source}", symbols)
        if source == "mt5":
            write_state("symbols", symbols)
    except Exception:
        pass
    for deal in runtime.broker.history():
        when = datetime.fromisoformat(deal.get("close_time", deal.get("time")))
        sync_trade_db(
            ticket=deal["ticket"],
            symbol=deal["symbol"],
            type_t=deal["type"],
            price=deal.get("close_price", deal.get("price", 0)),
            profit=deal["profit"],
            time_t=when.replace(tzinfo=None),
            strategy=deal.get("strategy"),
            volume=deal["volume"],
            open_price=deal.get("open_price"),
            open_time=datetime.fromisoformat(deal.get("open_time", deal.get("time"))).replace(
                tzinfo=None
            ),
            commission=deal.get("commission", 0),
            swap=deal.get("swap", 0),
        )
