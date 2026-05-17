"""Stream raw lines from a log file."""

from collections.abc import Iterator


def read_lines(path: str) -> Iterator[str]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        yield from handle
