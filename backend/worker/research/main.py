import logging
import signal
from datetime import UTC, datetime
from threading import Event

from backend.shared.config.settings import Settings
from backend.shared.messaging import wait
from backend.shared.persistence.commands import claim, finish
from backend.shared.persistence.database import configure
from backend.shared.persistence.state import write_state
from backend.worker.research.jobs import execute

KINDS = [
    f"research:{kind}"
    for kind in [
        "backtest",
        "optimize",
        "master",
        "portfolio",
        "ma_atr",
        "strategy_backtest",
        "trendline",
        "pdhl",
        "train_lstm",
        "train_rl",
    ]
]


def main():
    configure(Settings.from_env().database_url)
    stopped = Event()
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    signal.signal(signal.SIGINT, lambda *_: stopped.set())
    while not stopped.is_set():
        job = claim(KINDS)
        write_state(
            "research",
            {
                "status": "running" if job else "waiting",
                "updated_at": datetime.now(UTC).isoformat(),
            },
        )
        if job:
            try:
                finish(job["id"], execute(job))
            except Exception as error:
                logging.exception("Research job failed")
                finish(job["id"], {"error": str(error)}, "failed")
        else:
            wait("research")


if __name__ == "__main__":
    main()
