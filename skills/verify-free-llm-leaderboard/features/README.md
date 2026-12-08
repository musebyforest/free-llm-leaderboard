# Feature map — free-llm-leaderboard

One file per user-facing feature. Each file: what it is, how a visitor reaches
it, how the verification driver exercises it, and what observable end state
proves it works. This map is the maintained verification source: a proof that
drives one convenient entry point is incomplete when the map lists others.

- [leaderboard-table.md](leaderboard-table.md) — the ranked 16-row board
- [data-downloads.md](data-downloads.md) — JSON/CSV downloads
- [data-pack-and-payment.md](data-pack-and-payment.md) — $5 data pack + Base payment address
- [freshness-and-ranking.md](freshness-and-ranking.md) — verified badges, date gates, re-rank tripwires

Driver: `../scripts/verify.py` (`--doctor` / `--local` / `--live`).
