"""End-to-end tests over real fixture files."""

import pytest

from most_active_cookie.cli import EXIT_OK, main


def test_spec_example(sample_log: str, capsys: pytest.CaptureFixture[str]) -> None:
    """The exact scenario from the specification."""
    assert main(["-f", sample_log, "-d", "2018-12-09"]) == EXIT_OK
    assert capsys.readouterr().out == "AtY0laUfhglK3lC7\n"


def test_spec_example_tie_on_dec_8(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["-f", sample_log, "-d", "2018-12-08"]) == EXIT_OK
    assert capsys.readouterr().out == (
        "SAZuXPGUrfbcn5UA\n4sMM2LxV07bPJzwf\nfbcn5UAVanZf6UtG\n"
    )


def test_mixed_offsets_resolve_by_utc_day(
    data_dir, capsys: pytest.CaptureFixture[str]
) -> None:
    """Non-UTC offsets and the Z suffix must be bucketed by UTC day."""
    path = str(data_dir / "mixed_offsets.csv")
    assert main(["-f", path, "-d", "2018-12-09"]) == EXIT_OK
    assert capsys.readouterr().out == "AtY0laUfhglK3lC7\n"


def test_malformed_rows_are_skipped(
    data_dir, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(data_dir / "malformed.csv")
    assert main(["-f", path, "-d", "2018-12-10"]) == EXIT_OK
    out = capsys.readouterr().out
    assert out == "AtY0laUfhglK3lC7\n"


def test_oldest_day_scans_to_end_of_file(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Dec 7 is the oldest day: the scan skips all newer rows and terminates
    # by reaching EOF, never hitting the early `break`.
    assert main(["-f", sample_log, "-d", "2018-12-07"]) == EXIT_OK
    assert capsys.readouterr().out == "4sMM2LxV07bPJzwf\n"


def test_target_newer_than_all_rows_is_empty(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # First row is older than the target -> immediate break, empty result.
    assert main(["-f", sample_log, "-d", "2019-01-01"]) == EXIT_OK
    assert capsys.readouterr().out == ""


def test_populated_file_no_match_is_empty(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # File has data, but no row falls on the target day (older than all
    # rows): every row is skipped and the scan exhausts -> empty result.
    assert main(["-f", sample_log, "-d", "2018-12-01"]) == EXIT_OK
    assert capsys.readouterr().out == ""


def test_header_only_file_is_empty(
    data_dir, capsys: pytest.CaptureFixture[str]
) -> None:
    path = str(data_dir / "header_only.csv")
    assert main(["-f", path, "-d", "2018-12-09"]) == EXIT_OK
    assert capsys.readouterr().out == ""


def test_unsorted_flag_scans_whole_file(
    data_dir, capsys: pytest.CaptureFixture[str]
) -> None:
    # unsorted.csv has an older row between Dec-9 rows: default early-exit
    # would undercount; --unsorted scans everything and is correct.
    path = str(data_dir / "unsorted.csv")
    assert main(["-f", path, "-d", "2018-12-09", "--unsorted"]) == EXIT_OK
    assert capsys.readouterr().out == "SAZuXPGUrfbcn5UA\n"
