import logging
import signal
import threading

from backend.shared.config.settings import Settings
from backend.shared.persistence.database import configure
from backend.shared.persistence.repositories.config import load_config
from backend.shared.persistence.repositories.save_config import save_config
from backend.worker.trading.runtime import TradingRuntime


def main():
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_env()
    configure(settings.database_url)
    runtime = TradingRuntime(settings)
    stopped = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    signal.signal(signal.SIGINT, lambda *_: stopped.set())
    try:
        while not stopped.is_set():
            try:
                runtime.tick()
            except Exception:
                runtime.gate.stop()
                logging.exception("Worker cycle failed; execution stopped")
            stopped.wait(0.5)
    finally:
        if runtime.delta_stream is not None:
            runtime.delta_stream.stop()
        runtime.gate.stop()
        config = load_config()
        config.is_running = False
        save_config(config)


if __name__ == "__main__":
    main()
