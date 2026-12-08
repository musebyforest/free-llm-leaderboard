---
name: verify-free-llm-leaderboard
description: "Verify the free-llm-leaderboard site the way a visitor uses it: launch it locally, drive the JS-rendered leaderboard in headless Chromium, check rendered rows/badges/downloads against data/free-llm-apis.json, enforce date freshness gates (SubQ 2026-12-13, MiniMax 2026-12-09, Inception 2026-12-28), and capture screenshot + evidence JSON. Use before publishing leaderboard changes, after data refreshes, and for live-site checks."
---

# Verify free-llm-leaderboard

The site is a static GitHub Pages page (`index.html`, self-contained) whose
leaderboard table is rendered by inline JS from an embedded copy of
`data/free-llm-apis.json`. A static fetch proves almost nothing (the raw HTML
contains 2 `<tr>` tags), so verification drives a real browser and compares
the rendered DOM against the data file. Feature map: `features/`.

Runtime: Playwright + Chromium from the Scrapling venv
(`~/workspace/scrapling/.venv/bin/python`). Fallback driver if that venv is
gone: Hermes + Playwright MCP against the same selectors below.

## Launch

```bash
cd ~/workspace/goals/x/hidden_files/zx2023225-8repos/free-llm-leaderboard
~/workspace/scrapling/.venv/bin/python skills/verify-free-llm-leaderboard/scripts/verify.py --local
```

The script starts its own `http.server` on a free localhost port, waits for
HTTP 200, drives the page, then stops the server it started. Ready means the
`local server ready` PASS line printed and the drive checks ran — a listening
port alone is not proof.

Live-site mode (deployed Pages, no local server):

```bash
~/workspace/scrapling/.venv/bin/python skills/verify-free-llm-leaderboard/scripts/verify.py --live
```

## Doctor

```bash
~/workspace/scrapling/.venv/bin/python skills/verify-free-llm-leaderboard/scripts/verify.py --doctor
```

Read-only, no browser. Answers "is this checkout worth driving?": title exact,
favicon link present, Base address present, JSON parses with contiguous ranks,
rank 1 = subq-savant-1.4, rank 2 = glm-4.5-flash, every data model present in
the inline page copy, CSV ranks match JSON, data-pack zip valid, freshness
gates (below). Run this first whenever anything looks off.

## Drive

Playwright (headless Chromium, 1280×900), real visitor path:

- `goto` base URL, `wait_until=networkidle`; assert HTTP ok and exact `<title>`.
- Wait for `#board table tbody tr`; assert rendered row count == data rows.
- Assert rendered rank 1 contains SubQ + `subq-savant-1.4`, rank 2 contains
  Z.AI + `glm-4.5-flash`.
- Count verified vs unverified rows from rendered text (`unverified` contains
  `verified` as a substring — count unverified first) and match against
  `status.startswith("verified")` in the data.
- Assert visitor-visible text: `2026-12-13` (SubQ window), `$5` data-pack
  offer, Base receiving address.
- Assert download links `data/free-llm-apis.json` / `.csv` exist and return
  HTTP 200 through the browser request context.
- Fail on any console error or page error (favicon 404 regressed once,
  2026-12-08; the data-URI icon link is the guard).
- Freshness gates (Asia/Shanghai date): SubQ rank-1 claim FAILs after
  2026-12-13; MiniMax row WARNs on 2026-12-09, FAILs after (archive per
  `update-checklist.md`); Inception FAILs after 2026-12-28;
  `last_verified_date` older than 14 days WARNs.

## Evidence

Each run writes `skills/verify-free-llm-leaderboard/evidence/<YYYYMMDD-HHMMSS>/`:

- `evidence.json` — every check with level/name/detail, mode, data version
- `leaderboard.png` — full-page screenshot of the rendered board
- `page.html` — rendered DOM snapshot

Proof standards: rendered DOM over raw HTML; side effects checked (downloads
return 200, zip validates); local and live runs are separate evidence dirs —
a local PASS never proves the deployed site, use `--live` for that.

## Cleanup

The script terminates only the `http.server` process it started, then asserts
the evidence files still exist. Evidence is never deleted by cleanup. Exit
code 0 = no FAIL (WARN allowed), 1 = at least one FAIL.

## Helpers

- `scripts/verify.py` — the driver above (`--doctor` / `--local` / `--live`).
  Executable; invocation shown in Launch. No other helper needs reverse
  engineering: assertions read `data/free-llm-apis.json` directly, so data
  refreshes change expectations automatically except rank 1/2 identity and
  the three date gates, which are deliberate tripwires.

## Gotchas

- The page renders from an **inline** JS copy of the data; editing
  `data/free-llm-apis.json` alone does not change the site. Doctor checks
  every model appears inline; keep both copies in sync on refresh.
- Rank 1/2 assertions are intentional tripwires: a legitimate re-rank must
  update `verify.py` expectations in the same change, with the bench evidence
  cited — never weaken an assertion to make a run pass.
- Live Pages lags local edits until commit + deploy; a `--live` mismatch
  against local data usually means "not published yet", not "site broken".
  Check the deploy run before debugging the page.
- Two instances can run side by side (free-port local server, isolated
  browser profile per run).
