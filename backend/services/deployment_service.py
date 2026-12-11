"""Safety policy and queue orchestration for starting and stopping trading."""

from collections.abc import Callable
from typing import Any


class DeploymentService:
    def __init__(
        self,
        *,
        load_config: Callable[[], Any],
        save_config: Callable[[Any], None],
        read_state: Callable[[str, dict[str, Any]], dict[str, Any]],
        strategy_document: Callable[[str], dict[str, Any]],
        enqueue_command: Callable[[str, dict[str, Any], str, str | None], Any],
    ) -> None:
        self._load_config = load_config
        self._save_config = save_config
        self._read_state = read_state
        self._strategy_document = strategy_document
        self._enqueue_command = enqueue_command

    def state(self) -> dict[str, Any]:
        config = self._load_config()
        worker = self._read_state("worker", {})
        return {
            "strategy": config.active_strategy_name,
            "symbols": config.symbols_enabled,
            "trading_enabled": config.trading_enabled,
            "is_running": bool(worker.get("running", config.is_running)),
            "trading_mode": config.trading_mode,
            "allow_live_trading": config.allow_live_trading,
            "last_error": worker.get("last_error"),
        }

    def start(
        self, strategy_name: str, symbols: list[str], email: str, key: str | None
    ) -> dict[str, Any]:
        document = self._strategy_document(strategy_name)
        declared = set(document["symbols"])
        selected = list(dict.fromkeys(symbols))
        unknown = [symbol for symbol in selected if symbol not in declared]
        if unknown:
            raise ValueError(f"{strategy_name} does not declare {', '.join(unknown)}")
        strategy_spec = document.get("strategy_spec")
        if isinstance(strategy_spec, dict):
            status = strategy_spec.get("status")
            if status and status != "live":
                raise ValueError(
                    f"Strategy {strategy_name} has status {status}; live deployment is disabled"
                )

        config = self._load_config()
        if config.trading_mode != "live":
            raise ValueError("Switch execution mode to live before deploying")
        if not config.allow_live_trading:
            raise ValueError(
                "Live trading is not authorized; enable live trading in settings first"
            )
        if config.is_running:
            same = config.active_strategy_name == strategy_name and set(
                config.symbols_enabled
            ) == set(selected)
            if not same:
                raise ValueError("Stop the running deployment before changing strategy or symbols")
            return {**self.state(), "status": "already-running"}

        config.active_strategy_name = strategy_name
        config.symbols_enabled = selected
        config.trading_enabled = True
        config.strategy_params = {}
        self._save_config(config)
        queued = self._enqueue_command("start", {}, email, key)
        return {"status": "queued", "command": queued, "deployment": self.state()}

    def stop(self, email: str, key: str | None) -> dict[str, Any]:
        config = self._load_config()
        config.trading_enabled = False
        self._save_config(config)
        queued = self._enqueue_command("stop", {}, email, key)
        state = self.state()
        state["trading_enabled"] = False
        return {"status": "queued", "command": queued, "deployment": state}

    def flatten(self, email: str, key: str | None) -> dict[str, Any]:
        config = self._load_config()
        config.trading_enabled = False
        self._save_config(config)
        queued = self._enqueue_command("emergency-stop", {}, email, key)
        return {"status": "queued", "command": queued}
