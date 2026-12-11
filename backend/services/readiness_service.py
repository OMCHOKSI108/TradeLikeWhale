from collections.abc import Callable


class ReadinessService:
    def __init__(self, *, check_database: Callable[[], None]) -> None:
        self._check_database = check_database

    def check(self) -> dict[str, str]:
        self._check_database()
        return {"status": "ready"}
