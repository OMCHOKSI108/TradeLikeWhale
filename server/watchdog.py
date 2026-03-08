"""
Production watchdog: monitors and restarts the bot thread if it crashes.
Logs structured events and handles graceful shutdown.
"""
import logging
import threading
import time
import signal
import sys
import os
from datetime import datetime
from typing import Optional

from server.bot_engine import MT5Trader

logger = logging.getLogger("watchdog")

class BotWatchdog:
    def __init__(self, trader: MT5Trader):
        self.trader = trader
        self._stop_event = threading.Event()
        self._watch_thread: Optional[threading.Thread] = None
        self._last_seen = time.time()
        self._graceful_shutdown = False

    def _bot_thread_alive(self) -> bool:
        t = getattr(self.trader, "_thread", None)
        return bool(t and t.is_alive())

    def _monitor(self):
        logger.info("Watchdog: started monitoring bot thread")
        while not self._stop_event.is_set():
            if not self._bot_thread_alive():
                if not self._graceful_shutdown:
                    logger.error("Watchdog: bot thread died. Restarting in 10 seconds...")
                    time.sleep(10)
                    try:
                        self.trader.start()
                        logger.info("Watchdog: bot thread restarted")
                    except Exception as e:
                        logger.error(f"Watchdog: failed to restart bot: {e}")
                else:
                    logger.info("Watchdog: graceful shutdown in progress; not restarting")
                    break
            time.sleep(5)

    def start(self):
        if self._watch_thread and self._watch_thread.is_alive():
            logger.warning("Watchdog already running")
            return
        self._stop_event.clear()
        self._graceful_shutdown = False
        self._watch_thread = threading.Thread(target=self._monitor, daemon=True)
        self._watch_thread.start()
        logger.info("Watchdog started")

    def stop(self):
        logger.info("Watchdog: stopping...")
        self._graceful_shutdown = True
        self._stop_event.set()
        if self._watch_thread and self._watch_thread.is_alive():
            self._watch_thread.join(timeout=10)
        logger.info("Watchdog stopped")

# Global reference for signal handling
_watchdog: Optional[BotWatchdog] = None

def signal_handler(signum, frame):
    logger.info(f"Watchdog: caught signal {signum}, initiating graceful shutdown")
    if _watchdog:
        _watchdog.stop()
    sys.exit(0)

def install_signal_handlers():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

def configure_logging():
    import json
    from pathlib import Path

    log_path = Path("logs")
    log_path.mkdir(exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)

    # Optional: file rotation
    from logging.handlers import RotatingFileHandler
    file_handler = RotatingFileHandler(log_path / "bot.log", maxBytes=5_000_000, backupCount=3)
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

def start_watchdog(trader: MT5Trader) -> BotWatchdog:
    global _watchdog
    configure_logging()
    install_signal_handlers()
    _watchdog = BotWatchdog(trader)
    _watchdog.start()
    return _watchdog
