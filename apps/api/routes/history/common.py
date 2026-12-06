import logging
from datetime import datetime

from fastapi import APIRouter

router = APIRouter()


def _parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


logger = logging.getLogger(__name__)
