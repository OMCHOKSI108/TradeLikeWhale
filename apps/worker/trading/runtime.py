import logging
import time
from uuid import uuid4

from apps.worker.monitoring.snapshot import publish, synchronize
from apps.worker.trading.commands import KINDS, dispatch
from apps.worker.trading.evaluate import evaluate
from core.execution.activation import ActivationGate
from core.market_data.replay import ReplayFeed
from integrations.mt5.client.broker import GatewayBroker
from integrations.paper.broker import PaperBroker
from shared.persistence.commands import claim
from shared.persistence.lease import renew_lease
from shared.persistence.repositories.config import load_config
from shared.persistence.repositories.save_config import save_config
from shared.persistence.state import read_state, write_state

logger = logging.getLogger(__name__)


class TradingRuntime:
    def __init__(self, settings):
        self.settings = settings
        self.gate = ActivationGate(settings)
        self.broker = (
            PaperBroker(state=read_state("paper"))
            if settings.trading_mode == "paper"
            else GatewayBroker(settings.mt5_gateway_url, settings.mt5_gateway_token)
        )
        self.feed = ReplayFeed()
        self.owner = str(uuid4())
        self.last_bars, self.metadata = {}, {}
        self.daily_pnl, self.last_error = 0.0, None
        self.max_positions = settings.max_positions
        self.max_drawdown = settings.max_drawdown
        self.account = "paper" if settings.trading_mode == "paper" else settings.mt5_account_id
        if not self.account or not renew_lease(self.account, self.owner):
            raise RuntimeError("Account execution lease is already owned or unconfigured")
        write_state("symbols", self.broker.symbols())
        config = load_config()
        config.is_running = False
        save_config(config)
        self.last_sync = 0.0

    def tick(self):
        if not renew_lease(self.account, self.owner):
            self.gate.stop()
            raise RuntimeError("Account execution lease lost")
        command = claim(KINDS)
        if command:
            dispatch(command, self.broker, self.gate)
        config = load_config()
        drawdown = publish(self)
        if (
            config.daily_sl_enabled and self.daily_pnl < -config.daily_loss_limit
        ) or drawdown >= self.max_drawdown:
            self.gate.stop()
            self.last_error = "Risk limit reached"
            config.is_running = False
            save_config(config)
        if self.gate.active or self.broker.positions():
            for symbol in config.symbols_enabled:
                try:
                    evaluate(self, config, symbol)
                except Exception as error:
                    self.last_error = str(error)
                    logger.exception("Symbol evaluation failed: %s", symbol)
                    if self.settings.trading_mode == "live":
                        self.gate.stop()
                        break
        if time.monotonic() - self.last_sync >= 30:
            synchronize(self)
            self.last_sync = time.monotonic()
        publish(self)
