# DECISIONS.md — dated decisions and amendments

Format: date · ID · decision · reason · approved by.
Design amendments (changes to design/DESIGN.md content) are labelled AMD-n and require the user's explicit approval. Implementation decisions that do not change the design are labelled IMP-n.

## Design baseline
- 2026-12-03 · BASE · design/DESIGN.md = v3.1 freeze candidate, committed unchanged. SHA-256 `df01e8d83232bdf66d15079fce1cf770c89e561f5ad6e2e62720cf47f0f24aae` (identical to the user-supplied ~/Downloads/DESIGN.md). Not yet frozen; the freeze hash is recorded in Stage 3.

## Implementation decisions
- 2026-12-03 · IMP-1 · Repository root = project folder (/Volumes/SAMSUNG/explanation-instability). Large dirs (data/, artifacts/, .venv/, .python/, .cache/) live inside it but are gitignored and blocked by a pre-commit hook. Reason: one root for Claude Code sessions and CLAUDE.md; relative paths stay simple; the hook guards against accidental data commits. · approved by user 2026-12-03 (Stage 0 gate)
- 2026-12-03 · IMP-2 · Python 3.12.16, uv-managed, installed on the SSD (.python/); venv .venv/; dependencies locked in uv.lock and exported to requirements.lock.txt. Reason: reproducible exact pins; 3.12 is supported by every library in the stack. · approved by user 2026-12-03 (Stage 0 gate)
- 2026-12-03 · IMP-3 · Forecasting framework, Chronos-2 package and local LLM runtime are not installed yet; they are chosen in Stage 1 under DESIGN.md §14 item 8 (pinned versions and MPS support). · pending
- 2026-12-03 · IMP-4 · Licences: MIT for code (LICENSE); CC BY 4.0 for documentation, design/pre-registration files, figures and tables (LICENSE-CC-BY-4.0.txt, official legal code text fetched from creativecommons.org/licenses/by/4.0/legalcode.txt on 2026-12-03). Datasets excluded. · approved by user 2026-12-03
- 2026-12-03 · GATE-0 · Stage 0 approved by user.

## Amendments
(none)
