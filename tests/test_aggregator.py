"""Unit tests for the aggregation / most-active-cookie selection logic."""

from datetime import UTC, date, datetime

from most_active_cookie.aggregator import (
    EarlyExitScan,
    FullScan,
    MostActiveCookieFinder,
)
from most_active_cookie.models import CookieRecord


def _utc(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=UTC)


def _record(cookie: str, ts: datetime) -> CookieRecord:
    return CookieRecord(cookie=cookie, timestamp=ts)


# Newest-first, as the spec guarantees the log is ordered.
SORTED_LOG = [
    _record("AtY0laUfhglK3lC7", _utc(2018, 12, 9, 14)),
    _record("SAZuXPGUrfbcn5UA", _utc(2018, 12, 9, 10)),
    _record("5UAVanZf6UtGyKVS", _utc(2018, 12, 9, 7)),
    _record("AtY0laUfhglK3lC7", _utc(2018, 12, 9, 6)),
    _record("SAZuXPGUrfbcn5UA", _utc(2018, 12, 8, 22)),
    _record("4sMM2LxV07bPJzwf", _utc(2018, 12, 8, 21)),
    _record("fbcn5UAVanZf6UtG", _utc(2018, 12, 8, 9)),
    _record("4sMM2LxV07bPJzwf", _utc(2018, 12, 7, 23)),
]


class TestMostActiveCookieFinder:
    def test_single_most_active_cookie(self) -> None:
        finder = MostActiveCookieFinder()
        assert finder.find(SORTED_LOG, date(2018, 12, 9)) == ["AtY0laUfhglK3lC7"]

    def test_tie_returns_all_in_first_seen_order(self) -> None:
        finder = MostActiveCookieFinder()
        # On Dec 8: SAZu (seen first), 4sMM, fbcn -- each once.
        assert finder.find(SORTED_LOG, date(2018, 12, 8)) == [
            "SAZuXPGUrfbcn5UA",
            "4sMM2LxV07bPJzwf",
            "fbcn5UAVanZf6UtG",
        ]

    def test_no_activity_returns_empty(self) -> None:
        finder = MostActiveCookieFinder()
        assert finder.find(SORTED_LOG, date(2018, 12, 1)) == []

    def test_offset_shifted_record_counts_on_its_utc_day(self) -> None:
        # Local 2018-12-08T20:00-05:00 == 2018-12-09T01:00Z.
        log = [_record("nightowl", datetime(2018, 12, 9, 1, tzinfo=UTC))]
        finder = MostActiveCookieFinder()
        assert finder.find(log, date(2018, 12, 9)) == ["nightowl"]
        assert finder.find(log, date(2018, 12, 8)) == []


class TestEarlyExitScan:
    def test_stops_at_first_older_day(self) -> None:
        consumed = []

        def tracking_records():
            for record in SORTED_LOG:
                consumed.append(record)
                yield record

        EarlyExitScan().tally(tracking_records(), date(2018, 12, 9))

        # It must not have read the whole log: the first Dec-8 row ends it.
        assert len(consumed) < len(SORTED_LOG)
        assert all(r.timestamp.date() >= date(2018, 12, 8) for r in consumed)


# Deliberately NOT newest-first: an older row sits between target-day rows,
# so EarlyExitScan stops early and undercounts where FullScan does not.
UNSORTED_LOG = [
    _record("AtY0laUfhglK3lC7", _utc(2018, 12, 9, 10)),
    _record("SAZuXPGUrfbcn5UA", _utc(2018, 12, 8, 9)),
    _record("SAZuXPGUrfbcn5UA", _utc(2018, 12, 9, 8)),
    _record("SAZuXPGUrfbcn5UA", _utc(2018, 12, 9, 7)),
]


class TestFullScan:
    def test_counts_every_matching_row_regardless_of_order(self) -> None:
        finder = MostActiveCookieFinder(FullScan())
        assert finder.find(UNSORTED_LOG, date(2018, 12, 9)) == ["SAZuXPGUrfbcn5UA"]

    def test_ignores_other_days(self) -> None:
        assert FullScan().tally(UNSORTED_LOG, date(2018, 12, 8)) == {
            "SAZuXPGUrfbcn5UA": 1
        }

    def test_early_exit_undercounts_same_input(self) -> None:
        # Documents *why* FullScan exists: the default strategy gets this
        # unsorted input wrong, FullScan gets it right.
        assert MostActiveCookieFinder().find(UNSORTED_LOG, date(2018, 12, 9)) == [
            "AtY0laUfhglK3lC7"
        ]
        assert MostActiveCookieFinder(FullScan()).find(
            UNSORTED_LOG, date(2018, 12, 9)
        ) == ["SAZuXPGUrfbcn5UA"]
