# Leaderboard table

## Sub-features
- Ranked rows (16) with provider, model, free-tier summary, rate limits,
  context window, tool calling, signup requirements, measured latency,
  agent-loop verdict, official source link, status, notes.
- Rank 1 SubQ Savant 1.4 (measured), rank 2 Z.AI GLM-4.5-Flash (durable $0).

## How to get to it (user POV)
Open the site root (`/` locally, https://musebyforest.github.io/free-llm-leaderboard/
live). The board is the main content, rendered by inline JS into `#board`.

## Driving it with Playwright
`goto` base, wait for `#board table tbody tr`, read row texts via
`eval_on_selector_all`. Assert row count == `data/free-llm-apis.json` rows,
rank 1/2 identity, zero console errors. Full-page screenshot as evidence.

## Gotchas
- Raw HTML has only 2 `<tr>` tags; anything short of a JS-capable browser
  "verifies" an empty board. Static fetchers are not a substitute.
- The page renders from an inline data copy. If JSON and inline copy drift,
  rendered rows still look plausible — doctor's inline-presence check is the
  guard, and rendered-vs-data badge counts catch partial drift.
