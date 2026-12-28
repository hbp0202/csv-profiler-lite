# csv-profiler-lite — profile a messy CSV in Python (no pandas)

A tiny, free **CSV profiler** for people who need to clean a messy CSV file
and want to see the damage first. One Python script, standard library only:
no pandas, no installs, and your data never leaves your machine.

Use it to answer the questions that come before any data cleaning:

- How many rows and columns are really in this export?
- Are there duplicate rows — including duplicates hidden by extra spaces or
  different capitalisation?
- Which columns have blanks, `N/A`-style nulls, or ragged rows?
- Does each column look like integers, numbers, dates, emails, booleans, or
  plain text?
- What are the most common values in each column?

## Quick start

Requires Python 3.8 or newer. Download `profile_csv.py` (or clone this repo),
then:

```bash
python3 profile_csv.py your-file.csv
```

Try it on the included sample data first:

```bash
python3 profile_csv.py examples/sample_messy.csv
```

Output:

```text
examples/sample_messy.csv: 5 data rows, 4 columns, 1 empty row, 0 ragged rows
Duplicates: 0 exact, 1 after trimming/case-folding
  Full Name: text, 0 blanks (0.0%), 0 null-like, 4 unique, top: 'Alice Smith' x2, 'Bob Jones' x1, 'Carol White' x1
  Email: mostly email-like, 0 blanks (0.0%), 0 null-like, 4 unique, top: 'Alice@Example.COM' x2, 'bob@example.org' x1, 'not-an-email' x1
  Signup Date: date-like, 0 blanks (0.0%), 0 null-like, 4 unique, top: '03/01/2026' x2, '2026-01-04' x1, '32/13/2026' x1
  Amount (£): text, 0 blanks (0.0%), 0 null-like, 4 unique, top: '£1,250.00' x2, '£99.5' x1, '£abc' x1
```

That sample (sample data, not real customers) already tells a story: one
customer appears twice once whitespace is ignored, one email is not an email,
the dates use three different formats, and the amounts are text — currency
symbols and all — so a spreadsheet `SUM()` would quietly ignore them.

For machine-readable output:

```bash
python3 profile_csv.py your-file.csv --json
python3 profile_csv.py your-file.csv --top 10   # more top values per column
```

The profiler only reads your file. It never modifies, cleans, or deletes
anything.

## What it checks

| Check | What it tells you |
| --- | --- |
| Row / column counts | The real size of the export, excluding empty rows |
| Empty rows | Blank lines hiding in the middle of the file |
| Ragged rows | Rows with too few or too many cells |
| Exact duplicate rows | Byte-for-byte repeated records |
| Normalised duplicates | Repeats hidden by spaces and capitalisation |
| Blanks + missing % | How incomplete each column is |
| Null-like values | `N/A`, `null`, `none`, `nan`, `-` and friends |
| Unique values | Cardinality per column — spot IDs vs categories |
| Type guess | Integer, number, date-like, email-like, boolean-like, or text |
| Top values | The most common entries, to spot typos and category drift |

## Honest limits

- **Profile only.** This lite tool diagnoses; it does not clean, dedupe,
  reformat dates, parse currency, or merge files.
- **Type guesses are shape checks.** `32/13/2026` is "date-like" in shape but
  not a real date, and an "email-like" value is not a verified mailbox.
- **CSV in, report out.** Export from Excel/Google Sheets to CSV first.
- Very large files are loaded into memory; it is built for everyday exports,
  not multi-gigabyte pipelines.

## Want the cleaning done too?

I sell the extended version: the
[**Python CSV Cleanup Toolkit (£19, one-time)**](https://payhip.com/b/nB2aU).
It adds the parts this free profiler deliberately leaves out:

- `clean_csv.py` — remove duplicate rows, drop empty rows, standardise dates
  to ISO format, parse currency text like `"£1,250.00"` into numbers,
  normalise emails and UK phone numbers, and flag invalid values instead of
  silently deleting them
- `merge_csvs.py` — merge multiple monthly CSV exports, even when the
  headers do not quite match
- A JSON + Markdown **data quality report** counting every change, so you can
  prove exactly what was altered
- Worked examples (messy input → cleaned output → report) and a smoke test

Same rules as the lite version: Python standard library only, nothing to
install, runs locally, your data stays on your machine.

Not ready to buy? I write short, practical CSV/data-cleaning notes at
[**Clean Data, Fast**](https://emiliothompson.substack.com) — start with
["Your spreadsheet export is lying to you"](https://emiliothompson.substack.com/p/your-spreadsheet-export-is-lying).

## Run the tests

```bash
python3 -m unittest discover -s tests -v
```

## Licence

MIT — use it, modify it, ship it in commercial work. See [LICENSE](LICENSE).
The paid toolkit above is a separate product and is not included in this repo.
