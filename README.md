# Same model, new explanation?

Retraining-induced explanation instability in cloud resource forecasters — a measurement study.

- Design (authoritative): [design/DESIGN.md](design/DESIGN.md)
- Status: [STATUS.md](STATUS.md) · Decisions and amendments: [DECISIONS.md](DECISIONS.md)

## Setup (macOS, Apple silicon)

```bash
source env.sh          # requires the external SSD; redirects all caches
uv sync                # installs the locked environment into .venv
pytest
```

Datasets (Bitbrains GWA-T-12, Azure Public Dataset V2) are not redistributed here; see docs/ once Stage 1 is complete.

## Licence

- Code (everything under `src/`, `scripts/`, `tests/`, and other source files): MIT — see [LICENSE](LICENSE).
- Documentation, design and pre-registration files, figures and tables: CC BY 4.0 — see [LICENSE-CC-BY-4.0.txt](LICENSE-CC-BY-4.0.txt).
- Datasets are not distributed here and remain under their own licences (Bitbrains GWA-T-12; Azure Public Dataset V2).
