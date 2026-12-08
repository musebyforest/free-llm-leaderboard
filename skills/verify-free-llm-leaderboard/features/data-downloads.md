# Data downloads

## Sub-features
- `data/free-llm-apis.json` — full dataset with metadata (version,
  last_verified_date, bench_source, field_notes, rows).
- `data/free-llm-apis.csv` — same rows, flat.

## How to get to it (user POV)
Download links on the page (`a[href="data/free-llm-apis.json"]`,
`a[href="data/free-llm-apis.csv"]`).

## Driving it with Playwright
Assert both links exist in the DOM, then GET each through the browser
request context and assert HTTP 200. Doctor additionally parses both files
locally: JSON ranks contiguous, CSV rank list identical to JSON.

## Gotchas
- CSV has 17 lines (header + 16 rows); quoted fields contain commas and
  newlines are not expected — parse with a CSV reader, never line-split.
- A 200 on the JSON link does not prove freshness; the freshness feature
  owns date checks.
