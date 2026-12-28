#!/usr/bin/env python3
"""Profile a messy CSV before you clean it.

A small, dependency-free CSV profiler using only Python's standard library.
It reports row/column counts, blank and ragged rows, exact and normalised
duplicate rows, missing values, unique values, likely column types, and the
most common values in each column. It never modifies the input file.

Usage:
    python3 profile_csv.py data.csv
    python3 profile_csv.py data.csv --json
    python3 profile_csv.py data.csv --top 5

Requires Python 3.8+.
"""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

NULL_LIKE = {"na", "n/a", "null", "none", "nan", "-"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
INTEGER_RE = re.compile(r"^[+-]?\d+$")
NUMBER_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")
DATE_LIKE_RE = re.compile(
    r"^(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
    r"\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})$"
)
BOOLEAN_VALUES = {"true", "false", "yes", "no", "y", "n"}


def guess_type(values):
    """Return a conservative type guess for a column's non-blank values."""
    present = [v for v in values if v and v.casefold() not in NULL_LIKE]
    if not present:
        return "empty"
    checks = [
        ("integer", lambda v: bool(INTEGER_RE.match(v))),
        ("number", lambda v: bool(NUMBER_RE.match(v))),
        ("email-like", lambda v: bool(EMAIL_RE.match(v))),
        ("date-like", lambda v: bool(DATE_LIKE_RE.match(v))),
        ("boolean-like", lambda v: v.casefold() in BOOLEAN_VALUES),
    ]
    for name, check in checks:
        if all(check(v) for v in present):
            return name
    # A mostly-numeric/date column is useful to flag, but do not overclaim.
    for name, check in checks:
        if sum(check(v) for v in present) / len(present) >= 0.8:
            return f"mostly {name}"
    return "text"


def unique_headers(headers):
    """Make duplicate/blank header names addressable without renaming data."""
    seen = Counter()
    result = []
    for index, header in enumerate(headers, start=1):
        name = header.strip() or f"column_{index}"
        seen[name] += 1
        result.append(name if seen[name] == 1 else f"{name} ({seen[name]})")
    return result


def profile_csv(path, top=3):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.reader(handle))

    if not rows:
        raise ValueError("empty input: no header row found")

    raw_headers = rows[0]
    headers = unique_headers(raw_headers)
    width = len(raw_headers)
    all_data_rows = rows[1:]
    empty_rows = sum(1 for row in all_data_rows if not any(cell.strip() for cell in row))
    data_rows = [row for row in all_data_rows if any(cell.strip() for cell in row)]
    ragged_rows = sum(1 for row in data_rows if len(row) != width)

    # Pad short rows for column profiling; extra cells are counted as ragged
    # above and ignored here so one bad row cannot crash the whole profile.
    padded = [(row + [""] * width)[:width] for row in data_rows]
    exact_duplicates = len(padded) - len({tuple(row) for row in padded})
    normalised = [
        tuple(cell.strip().casefold() for cell in row) for row in padded
    ]
    normalised_duplicates = len(normalised) - len(set(normalised))

    per_column = {}
    for index, header in enumerate(headers):
        raw_values = [row[index] for row in padded]
        values = [value.strip() for value in raw_values]
        blanks = values.count("")
        null_like = sum(1 for value in values if value.casefold() in NULL_LIKE)
        present = [value for value in values if value]
        per_column[header] = {
            "blanks": blanks,
            "missing_percent": round(100 * blanks / len(values), 1) if values else 0.0,
            "null_like": null_like,
            "unique": len(set(values)),
            "type_guess": guess_type(values),
            "top": Counter(present).most_common(top),
        }

    return {
        "file": str(path),
        "rows": len(data_rows),
        "empty_rows": empty_rows,
        "columns": width,
        "ragged_rows": ragged_rows,
        "duplicate_rows": exact_duplicates,
        "normalised_duplicate_rows": normalised_duplicates,
        "per_column": per_column,
    }


def print_text(profile):
    def plural(count, singular):
        return f"{count} {singular}" + ("" if count == 1 else "s")

    print(
        f"{profile['file']}: {plural(profile['rows'], 'data row')}, "
        f"{plural(profile['columns'], 'column')}, "
        f"{plural(profile['empty_rows'], 'empty row')}, "
        f"{plural(profile['ragged_rows'], 'ragged row')}"
    )
    print(
        f"Duplicates: {profile['duplicate_rows']} exact, "
        f"{profile['normalised_duplicate_rows']} after trimming/case-folding"
    )
    for header, stats in profile["per_column"].items():
        top = ", ".join(f"{value!r} x{count}" for value, count in stats["top"])
        print(
            f"  {header}: {stats['type_guess']}, "
            f"{stats['blanks']} blanks ({stats['missing_percent']}%), "
            f"{stats['null_like']} null-like, {stats['unique']} unique"
            + (f", top: {top}" if top else "")
        )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Profile a CSV file: counts, blanks, duplicates, types and top values."
    )
    parser.add_argument("input", help="CSV file to profile (it is not modified)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument(
        "--top", type=int, default=3, help="most-common values per column (default: 3)"
    )
    args = parser.parse_args(argv)

    if args.top < 0:
        parser.error("--top must be 0 or greater")

    try:
        profile = profile_csv(args.input, top=args.top)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(profile, indent=2))
    else:
        print_text(profile)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
