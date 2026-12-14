import logging
import time
from dataclasses import replace
from uuid import uuid4

from backend.brokers.delta.broker import DeltaBroker
from backend.brokers.mt5.client.broker import GatewayBroker
from backend.brokers.paper.broker import PaperBroker
from backend.core.execution.activation import ActivationGate
from backend.data_feeds.replay import ReplayFeed
from backend.services.strategy_activation_service import StrategyActivationService
from backend.shared.persistence.commands import claim
from backend.shared.persistence.lease import renew_lease
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.save_config import save_config
from backend.shared.persistence.state import read_state, write_state
from backend.worker.monitoring.delta_stream import DeltaStreamPublisher, sync_delta_stream
from backend.worker.monitoring.snapshot import publish, synchronize
from backend.worker.monitoring.watchlist import publish_watchlist
from backend.worker.trading.commands import KINDS, dispatch
from backend.worker.trading.evaluate import evaluate
from strategies.registry import names as strategy_names

logger = logging.getLogger(__name__)


class TradingRuntime:
    def _broker(self):
        if self.settings.trading_mode == "paper":
            return PaperBroker(state=read_state("paper"))
        if self.settings.trading_provider == "delta":
            return DeltaBroker(
                self.settings.delta_api_url,
                self.settings.delta_api_key,
                self.settings.delta_api_secret,
                self.settings.delta_account_id,
            )
        return GatewayBroker(self.settings.mt5_gateway_url, self.settings.mt5_gateway_token)

    def _account_id(self):
        if self.settings.trading_mode == "paper":
            return "paper"
        return (
            self.settings.delta_account_id
            if self.settings.trading_provider == "delta"
            else self.settings.mt5_account_id
        )

    def __init__(self, settings):
        config = load_config()
        self.settings = replace(settings, **self._config_values(config))
        self.gate = ActivationGate(self.settings)
        self.strategy_activation = StrategyActivationService(
            read_state=read_state,
            write_state=write_state,
        )
        self.strategy_gates = {name: ActivationGate(self.settings) for name in strategy_names()}
        self.strategy_activation.reset_for_worker(strategy_names())
        self.broker = self._broker()
        self.feed = ReplayFeed()
        self.owner = str(uuid4())
        self.last_bars, self.metadata = {}, {}
        self.daily_pnl, self.last_error = 0.0, None
        self.max_positions = self.settings.max_positions
        self.max_drawdown = self.settings.max_drawdown
        self.account = self._account_id()
        if not self.account or not renew_lease(self.account, self.owner):
            raise RuntimeError("Account execution lease is already owned or unconfigured")
        write_state("symbols", self.broker.symbols())
        config.is_running = False
        save_config(config)
        self.last_sync = 0.0
        self.last_watchlist_sync = 0.0
        self.delta_stream: DeltaStreamPublisher | None = None
        self.delta_stream = sync_delta_stream(self.delta_stream, self.settings, read_state)

    def running_strategy_count(self) -> int:
        return sum(gate.active for gate in self.strategy_gates.values())

    def reconcile_strategy_activation(self) -> None:
        strategy_settings = replace(self.settings, trading_enabled=True)
        for name, gate in self.strategy_gates.items():
            state = self.strategy_activation.get(name)
            gate.update_settings(strategy_settings)
            if not state["desired_enabled"]:
                if gate.active:
                    gate.stop()
                if state["status"] != "stopped":
                    self.strategy_activation.mark_stopped(name)
                continue
            if gate.active:
                if state["status"] != "running":
                    self.strategy_activation.mark_running(name)
                continue
            try:
                gate.activate(
                    account_id=self.account, broker_name=getattr(self.broker, "name", None)
                )
            except (PermissionError, RuntimeError) as error:
                self.strategy_activation.mark_error(name, str(error))
                continue
            self.strategy_activation.mark_running(name)

    @staticmethod
    def _config_values(config):
        return {
            "trading_mode": config.trading_mode,
            "trading_provider": config.trading_provider,
            "trading_enabled": config.trading_enabled,
            "mt5_trading_enabled": config.mt5_trading_enabled,
            "delta_trading_enabled": config.delta_trading_enabled,
            "allow_live_trading": config.allow_live_trading,
            "risk_per_trade": config.risk_per_trade,
            "max_positions": config.max_positions,
            "max_drawdown": config.max_drawdown_percent / 100,
        }

    def tick(self):
        if not renew_lease(self.account, self.owner):
            self.gate.stop()
            raise RuntimeError("Account execution lease lost")
        config = load_config()
        self.gate.update_settings(replace(self.settings, **self._config_values(config)))
        command = claim(KINDS)
        if command:
            dispatch(command, self.broker, self.gate)
        config = load_config()
        requested_settings = replace(self.settings, **self._config_values(config))
        provider_changed = requested_settings.trading_provider != self.settings.trading_provider
        mode_changed = requested_settings.trading_mode != self.settings.trading_mode
        if mode_changed or provider_changed:
            if self.gate.active or self.broker.positions():
                self.gate.stop()
                config.is_running = False
                save_config(config)
                self.last_error = (
                    "Stop trading and close positions before changing broker provider"
                    if provider_changed
                    else "Stop trading and close positions before changing execution mode"
                )
                publish(self)
                return
            if self.delta_stream is not None:
                self.delta_stream.stop()
                self.delta_stream = None
            if hasattr(self.broker, "close_connection"):
                self.broker.close_connection()
            self.settings = requested_settings
            self.broker = self._broker()
            self.account = self._account_id()
            if not self.account or not renew_lease(self.account, self.owner):
                raise RuntimeError("Account execution lease is already owned or unconfigured")
            write_state("symbols", self.broker.symbols())
        else:
            self.settings = requested_settings
        self.delta_stream = sync_delta_stream(self.delta_stream, self.settings, read_state)
        self.gate.update_settings(self.settings)
        broker_name = getattr(self.broker, "name", None)
        provider = (
            broker_name if broker_name in {"mt5", "delta"} else self.settings.trading_provider
        )
        if self.gate.active and not getattr(self.settings, f"{provider}_trading_enabled", False):
            self.gate.stop()
            config.is_running = False
            self.last_error = f"{provider.upper()} broker disabled"
            save_config(config)
        self.max_positions = config.max_positions
        self.max_drawdown = config.max_drawdown_percent / 100
        drawdown = publish(self)
        if (
            config.daily_sl_enabled and self.daily_pnl < -config.daily_loss_limit
        ) or drawdown >= self.max_drawdown:
            self.gate.stop()
            self.last_error = "Risk limit reached"
            config.is_running = False
            save_config(config)
        self.reconcile_strategy_activation()
        for name, gate in self.strategy_gates.items():
            state = self.strategy_activation.get(name)
            if not gate.active and not state["symbols"]:
                continue
            strategy_config = replace(
                config, active_strategy_name=name, symbols_enabled=state["symbols"]
            )
            for symbol in state["symbols"]:
                try:
                    evaluate(self, strategy_config, symbol, gate=gate)
                except Exception as error:
                    self.last_error = str(error)
                    self.strategy_activation.mark_error(name, str(error))
                    logger.exception("Symbol evaluation failed: %s", symbol)
                    if self.settings.trading_mode == "live":
                        gate.stop()
                        break
        if time.monotonic() - self.last_sync >= 30:
            synchronize(self)
            self.last_sync = time.monotonic()
        publish_watchlist(self)
        publish(self)
