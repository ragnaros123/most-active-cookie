"""Domain model for a single cookie log entry."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class CookieRecord:
    cookie: str
    timestamp: datetime  # always tz-aware, normalized to UTC
