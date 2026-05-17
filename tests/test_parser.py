"""Unit tests for line and timestamp parsing."""

import logging
from datetime import UTC, datetime

import pytest

from most_active_cookie.parser import parse_line, parse_lines, parse_timestamp


class TestParseTimestamp:
    def test_explicit_utc_offset(self) -> None:
        assert parse_timestamp("2018-12-09T14:19:00+00:00") == datetime(
            2018, 12, 9, 14, 19, tzinfo=UTC
        )

    def test_z_suffix_is_treated_as_utc(self) -> None:
        assert parse_timestamp("2018-12-09T14:19:00Z") == datetime(
            2018, 12, 9, 14, 19, tzinfo=UTC
        )

    def test_positive_offset_is_normalized_to_utc(self) -> None:
        # 01:30 at +02:00 is 23:30 UTC the previous day.
        result = parse_timestamp("2018-12-09T01:30:00+02:00")
        assert result == datetime(2018, 12, 8, 23, 30, tzinfo=UTC)
        assert result.date().isoformat() == "2018-12-08"

    def test_negative_offset_shifts_to_next_utc_day(self) -> None:
        # 20:00 at -05:00 is 01:00 UTC the next day.
        result = parse_timestamp("2018-12-08T20:00:00-05:00")
        assert result.date().isoformat() == "2018-12-09"

    def test_naive_timestamp_is_assumed_utc(self) -> None:
        assert parse_timestamp("2018-12-09T14:19:00") == datetime(
            2018, 12, 9, 14, 19, tzinfo=UTC
        )

    def test_invalid_timestamp_raises(self) -> None:
        with pytest.raises(ValueError):
            parse_timestamp("not-a-timestamp")

    def test_out_of_range_timestamp_raises_value_error(self) -> None:
        # Offset shifts below datetime.min -> OverflowError, surfaced as
        # ValueError so it is skipped like any other bad row.
        with pytest.raises(ValueError):
            parse_timestamp("0001-01-01T00:00:00+05:00")


class TestParseLine:
    def test_valid_row(self) -> None:
        record = parse_line("AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00")
        assert record.cookie == "AtY0laUfhglK3lC7"

    def test_wrong_field_count_raises(self) -> None:
        with pytest.raises(ValueError):
            parse_line("extra,field,2018-12-10T09:30:00+00:00")

    def test_empty_cookie_raises(self) -> None:
        with pytest.raises(ValueError):
            parse_line(",2018-12-10T08:00:00+00:00")

    def test_invalid_timestamp_raises(self) -> None:
        with pytest.raises(ValueError):
            parse_line("SAZuXPGUrfbcn5UA,not-a-timestamp")


def _warnings(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.levelno >= logging.WARNING]


class TestParseLines:
    def test_header_first_line_skipped_at_info_not_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.INFO, logger="most_active_cookie.parser"):
            records = list(
                parse_lines(
                    [
                        "cookie,timestamp",
                        "AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00",
                    ]
                )
            )
        assert [r.cookie for r in records] == ["AtY0laUfhglK3lC7"]
        # A header is expected: no WARNING on a normal file...
        assert _warnings(caplog) == []
        # ...but it is recorded at INFO (visible with -v).
        info = [r for r in caplog.records if r.levelno == logging.INFO]
        assert len(info) == 1
        assert "header" in info[0].getMessage().lower()

    def test_nonstandard_header_also_treated_as_header(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.INFO, logger="most_active_cookie.parser"):
            records = list(
                parse_lines(
                    [
                        "cookies,timestamps",
                        "AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00",
                    ]
                )
            )
        assert [r.cookie for r in records] == ["AtY0laUfhglK3lC7"]
        assert _warnings(caplog) == []
        assert "header" in caplog.text.lower()

    def test_valid_first_line_is_kept_without_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        records = list(
            parse_lines(["AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00"])
        )
        assert [r.cookie for r in records] == ["AtY0laUfhglK3lC7"]
        assert _warnings(caplog) == []

    def test_blank_lines_dropped(self) -> None:
        records = list(
            parse_lines(
                [
                    "cookie,timestamp",
                    "",
                    "AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00",
                    "   ",
                ]
            )
        )
        assert [r.cookie for r in records] == ["AtY0laUfhglK3lC7"]

    def test_later_malformed_line_warns_without_header_hint(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        # No header here: first line is valid data, so the line-4 failure
        # must warn as a normal malformed line (not silently dropped).
        records = list(
            parse_lines(
                [
                    "AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00",
                    "SAZuXPGUrfbcn5UA,2018-12-09T10:13:00+00:00",
                    "5UAVanZf6UtGyKVS,2018-12-09T07:25:00+00:00",
                    "bad,row,here",
                ]
            )
        )
        assert [r.cookie for r in records] == [
            "AtY0laUfhglK3lC7",
            "SAZuXPGUrfbcn5UA",
            "5UAVanZf6UtGyKVS",
        ]
        warnings = _warnings(caplog)
        assert len(warnings) == 1
        message = warnings[0].getMessage().lower()
        assert "malformed line" in message
        assert "header" not in message

    def test_many_malformed_lines_are_capped_with_summary(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        # One valid first line (so the header-hint path is not involved),
        # then far more bad lines than the per-line warning cap.
        lines = ["AtY0laUfhglK3lC7,2018-12-09T14:19:00+00:00"]
        lines += ["bad,row,here"] * 50
        list(parse_lines(lines))
        warnings = _warnings(caplog)
        # Not one warning per bad line...
        assert len(warnings) < 50
        # ...and the running summary kicked in.
        assert any("malformed lines so far" in w.getMessage() for w in warnings)
