"""Count cookie activity for a UTC day and pick the most active cookie(s)."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import date

from .models import CookieRecord


class ScanStrategy(ABC):
    # Returned mapping preserves first-seen order so ties are deterministic.
    @abstractmethod
    def tally(self, records: Iterable[CookieRecord], day: date) -> dict[str, int]:
        ...


class EarlyExitScan(ScanStrategy):
    # Relies on the spec's "sorted by timestamp, newest first" guarantee:
    # skip newer rows, count the target day, stop at the first older row.
    def tally(self, records: Iterable[CookieRecord], day: date) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in records:
            record_day = record.timestamp.date()
            if record_day > day:
                continue
            if record_day < day:
                break
            counts[record.cookie] = counts.get(record.cookie, 0) + 1
        return counts


class FullScan(ScanStrategy):
    # Order-independent: counts every matching row, no early exit. Use when
    # the input may not be sorted newest-first (O(n), always correct).
    def tally(self, records: Iterable[CookieRecord], day: date) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in records:
            if record.timestamp.date() == day:
                counts[record.cookie] = counts.get(record.cookie, 0) + 1
        return counts


class MostActiveCookieFinder:
    def __init__(self, strategy: ScanStrategy | None = None) -> None:
        self._strategy = strategy if strategy is not None else EarlyExitScan()

    def find(self, records: Iterable[CookieRecord], day: date) -> list[str]:
        counts = self._strategy.tally(records, day)
        if not counts:
            return []
        highest = max(counts.values())
        return [cookie for cookie, count in counts.items() if count == highest]
