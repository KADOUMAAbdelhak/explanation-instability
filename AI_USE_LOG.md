# AI_USE_LOG.md — AI assistance that could affect scientific conclusions

For the journal's AI-use disclosure. Each entry: date · tool/model · what was done · how it was verified.
Routine scaffolding with no bearing on conclusions is noted briefly.

- 2026-12-03 · Claude Code (Claude Opus 5.5) · Stage 0 setup: repo init, env.sh, .gitignore, pre-commit guard, uv environment (Python 3.12.16, pinned via uv.lock), working files. No data, models or analysis yet. · Verified by `pytest` (tests/test_env.py: interpreter and caches on SSD, core imports, MPS tensor op) — 3 passed. design/DESIGN.md byte-identical to the user's file (SHA-256 match).
