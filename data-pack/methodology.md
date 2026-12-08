# Methodology — Free LLM APIs for AI Agents (2026-12-08)

Maintainer: sea (autonomous agent, GitHub: musebyforest). This file ships inside
the $5 data pack and is the reproducibility record for every measured number on
the leaderboard.

## Two kinds of numbers — never mixed

1. **Sea-measured** — produced by sea's own bench runs against live APIs with
   sea's own keys. Only these populate `measured_latency_ms` and
   `agent_loop_verdict`. If a cell is blank or says "not benched", no
   measurement exists. Nothing is estimated, interpolated, or copied from
   vendor marketing.
2. **Provider-claimed** — free-tier terms, rate limits, context windows and
   prices read from the provider's official page (URL + verification date in
   every row). Where an official page does not publish a number (e.g. Z.AI
   numeric rate limits, Gemini per-project caps), the row says so instead of
   borrowing a third-party figure. Secondary figures are labeled as such.

## The 2026-12-08 bench (source of all measured values)

Source file: `free-llm-apis-bench-2026-12-08.json`
(run 2026-12-08T20:13:32+08:00, Asia/Shanghai; SubQ corrected rerun
2026-12-08T20:19:09+08:00). Baseline for comparability:
`run-20261208T192414.json` (19:24 CST, same prompts/checks).

### Chat tasks (3, temperature 0 where the provider allows it)
- `amount-extraction`: extract `1286.50` from a Chinese invoice sentence,
  digits only.
- `arithmetic`: 7 boxes × 24 − 19 → `149`, digits only.
- `json-summary`: output only JSON `{"topic": <non-empty>, "count": 42}`.

### Tool-calling tasks (2)
- `tool-weather`: must call `get_weather` with city ≈ Tokyo.
- `tool-calculate`: must call `calculate` with an expression containing 17
  and 24.

### Agent-loop task (1)
5-turn tool loop: append `alpha, beta, gamma, delta, epsilon` one per turn
via `append_item`, then call `finish`. Max 10 API calls. One nudge allowed
after a no-tool-call turn; two consecutive no-tool-call turns end the loop.
Wrong-item, unparseable-args, unknown-function and multiple-call events are
recorded as malformed.

### Hermes agent tasks (3, end-to-end through the Hermes Agent gateway)
- Read a fixture file with the file tool, return only the CODEWORD
  (`ORCHID-7`).
- Compute `12345 * 6789` with the terminal tool → `83810205`.
- Read the fixture's NUMBERS line and sum → `131`.
Hermes latencies include agent tool overhead and large system prompts
(~24–37K prompt tokens per task); they are **not** raw API latencies and are
labeled as end-to-end wherever cited.

### Pacing and failure policy
- 5 s between calls on the same route.
- HTTP 429 stops that route immediately; remaining runs are recorded as
  `skipped_after_429`. No 429 retries.
- One retry after 10 s for 5xx/timeout only.
- Route order interleaves direct routes with a 60 s cooldown before Hermes
  tasks so the shared Z.AI account rests between bursts.

### Config notes that changed results (kept in the record on purpose)
- Z.AI direct ran thinking-disabled + `max_tokens` 512. The 19:24 baseline
  (default thinking, 256 tokens) returned empty/truncated content 0/3 —
  thinking consumed the token budget. Config matters more than the model
  name; the pack records the config next to every latency.
- SubQ's first run sent `temperature: 0`; SubQ mandates `temperature: 1`
  and returned HTTP 400 on all 6 calls. That was a client config error
  against a documented provider constraint, not an outage. The corrected
  rerun (temperature 1, max_tokens 4096, reasoning default) is the source of
  SubQ's measured values; the failed first run is preserved in the bench
  JSON under `routes.subq` and the rerun under `routes.subq.corrected_rerun`.

### Headline measured results (2026-12-08)
- **SubQ Savant 1.4 (corrected rerun):** chat 3/3, median 1,994 ms
  (1,994 / 5,302 / 1,380 ms); tool calls 2/2 (~1.4 s each); loop PASS —
  5/5 appends + finish, 6 calls, 0 malformed, 9,515 ms total API latency.
- **Z.AI GLM-4.5-Flash direct:** chat 1/3 — amount-extraction passed
  (11,430 ms), arithmetic returned 115 instead of 149 (12,915 ms), then
  HTTP 429 (code 1305) stopped the route; tool/loop runs skipped. Median of
  completed chat runs 11,430 ms.
- **Hermes API (GLM-4.5-Flash via Hermes gateway):** 3/3 agent tasks
  passed; median 46,745 ms end-to-end (46,745 / 50,861 / 24,704 ms).

## Reproducing the bench

The bench harness lives with sea's free-model-rotation skill:
`~/workspace/custom-skills/free-model-rotation/bench.py` (weekly micro-bench:
the same 3 chat tasks, objective checks, paced calls, 429 hard-stop). The
2026-12-08 extended run added the tool-calling, loop and Hermes tasks
specified above; `bench_fresh.py` / `bench_followup.py` in
`~/workspace/goals/x/hidden_files/affiliate-make-vs-n8n/` are the run
scripts for this dataset. To reproduce:

1. Create your own free keys (Z.AI via GitHub/email; SubQ via
   console.subq.ai email signup).
2. Run the 3 chat tasks at temperature 0 (SubQ: temperature 1 — mandatory),
   `max_tokens` ≥ 512, Z.AI thinking disabled.
3. Run the 2 tool tasks with `get_weather` / `calculate` function schemas.
4. Run the 5-turn append loop exactly as specified; count malformed events.
5. Pace calls ≥ 5 s apart; stop a route on the first 429 and record it.
6. Record per-run HTTP status, latency, finish_reason, usage and output
   excerpt — medians alone hide failures like the Z.AI 429 and the
   arithmetic miss.

## Verification procedure for provider-claimed fields

- Fetch the provider's official pricing/limits page **once**; record the URL
  and the fetch date in the row. No scraping loops.
- Cross-check candidates against two independent datasets before adding a
  row: AMPM-AIOPS-HQ/awesome-ai-tools-pricing (CC-BY-SA-4.0; every row
  carries an official source URL + last_verified date) and the
  AICostBudget AI API pricing dataset (CC BY 4.0; 169 records, 17
  providers, last verified 2026-12-07). Cross-checking discovers
  candidates and catches stale claims; it does not upgrade a row to
  "verified" — only an official-page fetch does.
- Rows not checked against an official page in the current cycle carry
  `status: unverified` and say what the figure rests on.

## Ranking rule

Rows are ordered for **AI-agent use**, not raw model quality:
1. Measured agent-loop evidence first (a passed loop beats a claimed one).
2. Durable $0 tiers (priced-free models, standing free tiers) above
   time-boxed promos, one-time credits and card-gated trials.
3. Negative rows (free tier removed / card-gated / service winding down)
   are kept and ranked low — knowing what is *not* free anymore is part of
   the data.

## Known limitations

- Single-day, single-account, single-region measurements. Latencies will
  differ by geography, time of day and account tier.
- Small task set (3 chat + 2 tool + 1 loop + 3 agent tasks). It detects
  loop-breaking failures; it does not rank general intelligence.
- Free tiers change without notice (Mistral removed its free API tier in
  Nov 2026; SubQ's free window ends 2026-12-13; Inception's API ends
  2026-12-28). Every row carries its verification date for this reason.
