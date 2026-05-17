# Most Active Cookie

A small command-line tool that reads a cookie log and prints the most active
cookie (or cookies, on a tie) for a given UTC day.

## Requirements & install

Requires **Python 3.11+** (the code relies on `datetime.fromisoformat`'s full
ISO-8601 parsing and `datetime.UTC`, both introduced in 3.11). No runtime
dependencies — parsing and counting are hand-written. The `dev` extra is
testing/linting tooling only.

```bash
pip install -e ".[dev]"
```

## Running the program

```bash
most-active-cookie -f cookie_log.csv -d 2018-12-09
```

```
AtY0laUfhglK3lC7
```

Equivalent ways to invoke it:

```bash
most-active-cookie -f <file> -d <YYYY-MM-DD>
mfc                -f <file> -d <YYYY-MM-DD>
python -m most_active_cookie -f <file> -d <YYYY-MM-DD>
```

If the input may not be sorted newest-first, add `--unsorted`:

```bash
mfc -f cookie_log.csv -d 2018-12-09 --unsorted
```

### Arguments

- `-f, --file` — path to the cookie log CSV.
- `-d, --date` — target day as `YYYY-MM-DD`, interpreted in **UTC**.
- `--unsorted` — input is not sorted newest-first; scan the whole file
  (slower, but correct regardless of row order). See *Assumptions*.
- `-v, --verbose` — show informational logs on stderr (e.g. header
  detection). A normal run is silent on stderr; genuine malformed rows are
  always warned regardless of this flag.

If several cookies tie for the most occurrences, all are printed, one per
line, in the order they first appear in the log. If no cookie was active on
the given day, nothing is printed and the exit code is still `0`.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Success (including "no activity for that day") |
| 1 | Runtime error (file missing or unreadable) |
| 2 | Usage error (missing/invalid arguments) |

Only cookie IDs go to **stdout**; warnings and errors go to **stderr**, so the
output is safe to pipe.

> Note: the spec's header row is not a valid record, so a normal run emits one
> `WARNING` on stderr for it. stdout stays clean.

## Design

Single-responsibility modules, composed as a lazy pipeline:

```
reader  ->  parser  ->  aggregator  ->  formatter
 (lines)   (records)   (most active)     (stdout)
```

- **reader** — streams raw lines from the file. Isolated so an alternative
  source (stdin, gzip, …) could be added without touching the rest.
- **parser** — turns a line into a `CookieRecord`. Timestamps are parsed with
  their offset and **normalized to UTC**, so a row near midnight lands in the
  correct calendar day. Every line is parsed the same way and nothing is
  dropped silently.
- **aggregator** — counts occurrences for the target UTC day and selects the
  most active cookie(s). The scan sits behind a `ScanStrategy` interface: the
  default `EarlyExitScan` exploits the "sorted newest-first" guarantee, while
  `FullScan` (via `--unsorted`) counts every row regardless of order.
- **formatter** — renders the cookie IDs, one per line.

The pipeline is built from generators (`yield`), so lines flow through one at
a time and the aggregator's early `break` propagates back: reading stops the
moment we pass the target day. Memory is O(distinct cookies on that day) —
independent of file size — so the "whole file fits in memory" assumption is
not actually relied upon.

### Assumptions

- The log is sorted by **instant**, newest first (per the spec). Converting to
  UTC is order-preserving, so all rows for a UTC day stay contiguous and the
  default early-exit scan is correct. If the input may not be sorted, pass
  `--unsorted` to use `FullScan`, which reads every row (O(n)) and is correct
  for any order — at the cost of the early-exit speedup. Verifying sortedness
  cheaply is impossible (it needs a full pass), so this is an explicit choice
  rather than auto-detected.
- A timestamp with no offset is treated as UTC.
- Fields contain no embedded commas (cookie IDs are alphanumeric, ISO
  timestamps have none), so a hand-written `split(",")` is sufficient and the
  `csv` module / quoted-field handling is intentionally not used.

### Performance

The scan runs in linear time over the lines it reads and uses memory
proportional to the number of distinct cookies on the target day —
independent of file size, thanks to the streaming pipeline and early exit.

Because the log is sorted, the scan could in principle be made sub-linear
with a binary search by byte offset. It was deliberately left out: it adds
significant complexity for a win the spec's assumptions don't require, and the
`ScanStrategy` interface is the intended seam if a future requirement ever
justifies it.

## Testing & quality gates

```bash
pytest                 # unit + integration suite + coverage gate
ruff check .           # lint
mypy                   # strict static type-check
```

`pytest` also measures **branch coverage** and fails if it drops below 95%
(`fail_under` in `pyproject.toml`); the suite currently sits at 100%. The
`python -m` dispatch shim is excluded as trivial.

Tests cover timestamp/line parsing (offsets, `Z`, naive, malformed), header
handling (header skipped with hint, header-less file kept, later malformed
lines warned), aggregation (single most active cookie, ties in first-seen
order, no-match, early-exit, UTC day shifts), CLI argument handling and exit
codes (incl. missing vs. unreadable file), and end-to-end runs over fixture
files including the exact specification example.
