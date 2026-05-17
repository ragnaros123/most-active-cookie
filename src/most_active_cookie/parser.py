"""Parse raw log lines into CookieRecord objects; bad rows are skipped."""

import logging
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime

from .models import CookieRecord

logger = logging.getLogger(__name__)

# Cap per-line malformed warnings; beyond this, log a running summary every
# this many. Keeps a corrupt file from flooding stderr without going silent.
_MALFORMED_WARN_CAP = 10


def parse_timestamp(raw: str) -> datetime:
    # Offsets normalized to the UTC instant so the calendar day is correct.
    parsed = datetime.fromisoformat(raw.strip())
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    try:
        return parsed.astimezone(UTC)
    except OverflowError as exc:
        # An offset that shifts past datetime.min/max is not a usable time;
        # treat it like any other invalid timestamp.
        raise ValueError(f"timestamp out of range: {raw!r}") from exc


def parse_line(line: str) -> CookieRecord:
    fields = line.split(",")
    if len(fields) != 2:
        raise ValueError(f"expected 2 fields: {line!r}")

    cookie, raw_timestamp = (field.strip() for field in fields)
    if not cookie:
        raise ValueError(f"empty cookie: {line!r}")

    return CookieRecord(cookie=cookie, timestamp=parse_timestamp(raw_timestamp))


def parse_lines(lines: Iterable[str]) -> Iterator[CookieRecord]:
    seen_first = False
    malformed = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            record = parse_line(stripped)
        except ValueError as exc:
            if not seen_first:
                # A header is expected per the spec, so this is normal, not a
                # problem: log at INFO (silent unless -v).
                logger.info("Assuming first line is a header, skipping: %r", stripped)
            else:
                malformed += 1
                if malformed <= _MALFORMED_WARN_CAP:
                    logger.warning("Skipping malformed line: %s", exc)
                elif malformed % _MALFORMED_WARN_CAP == 0:
                    logger.warning("Skipped %d malformed lines so far", malformed)
            seen_first = True
            continue
        seen_first = True
        yield record
