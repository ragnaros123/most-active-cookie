"""Command-line entry point: cookie IDs to stdout, diagnostics to stderr."""

import argparse
import logging
import sys
from datetime import date, datetime

from .aggregator import FullScan, MostActiveCookieFinder
from .formatter import format_cookies
from .parser import parse_lines
from .reader import read_lines

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"invalid date {value!r}: expected format YYYY-MM-DD"
        ) from None


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="most-active-cookie",
        description="Print the most active cookie(s) for a given UTC day.",
    )
    parser.add_argument(
        "-f",
        "--file",
        required=True,
        metavar="FILE",
        help="path to the cookie log CSV",
    )
    parser.add_argument(
        "-d",
        "--date",
        required=True,
        type=_parse_date,
        metavar="YYYY-MM-DD",
        help="target day, interpreted in UTC",
    )
    parser.add_argument(
        "--unsorted",
        action="store_true",
        help="input is not sorted newest-first; scan the whole file",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="show informational logs (e.g. header detection) on stderr",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        stream=sys.stderr,
        format="%(levelname)s: %(message)s",
        force=True,
    )

    try:
        records = parse_lines(read_lines(args.file))
        strategy = FullScan() if args.unsorted else None
        finder = MostActiveCookieFinder(strategy)
        most_active_cookies = finder.find(records, args.date)
    except FileNotFoundError:
        print(f"error: file not found: {args.file}", file=sys.stderr)
        return EXIT_ERROR
    except UnicodeDecodeError:
        print(f"error: {args.file} is not valid UTF-8 text", file=sys.stderr)
        return EXIT_ERROR
    except OSError as exc:
        print(f"error: could not read {args.file}: {exc}", file=sys.stderr)
        return EXIT_ERROR

    output = format_cookies(most_active_cookies)
    if output:
        print(output)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
