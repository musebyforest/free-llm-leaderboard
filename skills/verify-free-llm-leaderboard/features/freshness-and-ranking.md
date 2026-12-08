# Freshness and ranking integrity

## Sub-features
- Verified/unverified status per row (9 verified / 7 unverified at
  2026-12-08 data version), rendered as badges/text in the board.
- Date gates: SubQ free window ends 2026-12-13; MiniMax trial expired
  2026-12-09; Inception API ends 2026-12-28.
- `last_verified_date` staleness warning at 14 days.

## How to get to it (user POV)
Read the board: status column per row, SubQ row carries the 2026-12-13
free-until warning. The page's honesty notes state measured vs unverified.

## Driving it with Playwright
Count rendered verified vs unverified rows (count `unverified` first — it
contains `verified` as a substring) and match `status.startswith("verified")`
counts from the data. Assert `2026-12-13` is visitor-visible. Doctor applies
the date gates against the Asia/Shanghai date.

## Gotchas
- A gate FAIL after its date is the system working: re-rank/archive per
  `update-checklist.md`, then update the tripwire expectations in
  `verify.py` with the new bench evidence cited. Never edit the gate to
  silence it.
- Row 9 (Inception) status is `verified (wind-down banner ...)` — prefix
  matching, not equality, is the correct verified test.
- If a journey's precondition is missing (e.g. bench data for a re-rank),
  the run reports FAIL with the reason here; do not weaken the journey.
