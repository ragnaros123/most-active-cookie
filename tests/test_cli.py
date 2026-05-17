"""Tests for argument handling and exit codes."""

from pathlib import Path

import pytest

from most_active_cookie.cli import EXIT_ERROR, EXIT_OK, EXIT_USAGE, main


def test_missing_required_args_is_usage_error() -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == EXIT_USAGE


def test_invalid_date_format_is_usage_error(sample_log: str) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["-f", sample_log, "-d", "09-12-2018"])
    assert exc.value.code == EXIT_USAGE


def test_missing_file_is_runtime_error(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["-f", "does_not_exist.csv", "-d", "2018-12-09"])
    assert code == EXIT_ERROR
    assert "file not found" in capsys.readouterr().err.lower()


def test_unreadable_file_is_runtime_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A directory path exists but cannot be opened as a file -> OSError
    # (not FileNotFoundError), exercising the second except branch.
    code = main(["-f", str(tmp_path), "-d", "2018-12-09"])
    assert code == EXIT_ERROR
    assert "could not read" in capsys.readouterr().err.lower()


def test_non_utf8_file_is_runtime_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # A binary / non-UTF-8 file must fail cleanly, not with a traceback.
    bad = tmp_path / "binary.dat"
    bad.write_bytes(b"\xff\xfe\x00\x01not text\xff")
    code = main(["-f", str(bad), "-d", "2018-12-09"])
    assert code == EXIT_ERROR
    assert "utf-8" in capsys.readouterr().err.lower()


def test_success_prints_most_active_cookie_to_stdout(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["-f", sample_log, "-d", "2018-12-09"])
    captured = capsys.readouterr()
    assert code == EXIT_OK
    assert captured.out == "AtY0laUfhglK3lC7\n"


def test_no_activity_prints_nothing_and_succeeds(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["-f", sample_log, "-d", "2000-01-01"])
    captured = capsys.readouterr()
    assert code == EXIT_OK
    assert captured.out == ""


def test_default_run_is_quiet_on_stderr(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # The spec's header line must not produce stderr noise on a normal run.
    code = main(["-f", sample_log, "-d", "2018-12-09"])
    captured = capsys.readouterr()
    assert code == EXIT_OK
    assert captured.out == "AtY0laUfhglK3lC7\n"
    assert captured.err == ""


def test_verbose_surfaces_header_info(
    sample_log: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(["-f", sample_log, "-d", "2018-12-09", "-v"])
    captured = capsys.readouterr()
    assert code == EXIT_OK
    assert captured.out == "AtY0laUfhglK3lC7\n"
    assert "header" in captured.err.lower()
