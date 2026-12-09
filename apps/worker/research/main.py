import logging
import signal
from datetime import UTC, datetime
from threading import Event

from apps.worker.research.jobs import execute
from shared.config.settings import Settings
from shared.messaging import wait
from shared.persistence.commands import claim, finish
from shared.persistence.database import configure
from shared.persistence.state import write_state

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
