# AI_USE_LOG.md — AI assistance that could affect scientific conclusions

For the journal's AI-use disclosure. Each entry: date · tool/model · what was done · how it was verified.
Routine scaffolding with no bearing on conclusions is noted briefly.

- 2026-12-03 · Claude Code (Claude Opus 5.5) · Stage 0 setup: repo init, env.sh, .gitignore, pre-commit guard, uv environment (Python 3.12.16, pinned via uv.lock), working files. No data, models or analysis yet. · Verified by `pytest` (tests/test_env.py: interpreter and caches on SSD, core imports, MPS tensor op) — 3 passed. design/DESIGN.md byte-identical to the user's file (SHA-256 match).
- 2026-12-03 · Claude Code (Claude Opus 5.5) · Stage 1 checks: Bitbrains download and profiling scripts, cohort hashing and 5-min grid code, Chronos-2 Table 6 check (verified against paper PDF text, not summaries), LLM licence check (HF API metadata), MPS smoke tests, citations verified via Crossref, 11 proposed amendments (DECISIONS.md AMD-P1…P11). · Verified by unit tests (10 passed) and by printing raw script outputs; numbers in docs/stage1_report.md come from scripts in scripts/stage1/.
