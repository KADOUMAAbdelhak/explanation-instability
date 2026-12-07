# Same model, new explanation?

Retraining-induced explanation instability in cloud resource forecasters: a measurement study (University of Vaasa, thesis RQ1 × RQ2).

## Status: closed after the pilot-2 KILL (2026-12-07)

The study asked whether scheduled weekly retraining changes a forecaster's feature attributions more than refits that should not matter. Those are refits with a new seed, or on an equal-size perturbation of the same data. Both pre-registered pilots met their kill rule, so study (a) was closed without confirmatory runs.

- **Final report:** [docs/final_report.md](docs/final_report.md)
- **Disclosure of both pilots and the post-pilot amendment:** [docs/pilot_history.md](docs/pilot_history.md)
- **Decisions and amendments:** [DECISIONS.md](DECISIONS.md)
- **Status:** [STATUS.md](STATUS.md)
- **AI-use log:** [AI_USE_LOG.md](AI_USE_LOG.md)

No confirmatory-cohort data were modelled, attributed or inspected.

## Repository layout

| Path | Contents |
|---|---|
| `design/DESIGN.md` | Design v3.1, the pilot-1 design; kept byte-identical |
| `design/DESIGN_v3.2.md` | Design v3.2 (v3.1 + AMD-18), the pilot-2 design |
| `cohorts/` | Development and confirmatory VM assignments (Bitbrains, Azure) |
| `src/ei/` | Library: data preparation, models, exact grouped Shapley, stability metrics (TV, τ, Jaccard), cluster bootstrap |
| `scripts/stage1/` | Download, profiling, eligibility, cohort assignment and memorisation-probe scripts |
| `scripts/stage2/` | Pilot 1 (`run_pilot.*`, `analyse_pilot.py`) and pilot 2 (`tune_pilot2.py`, `run_pilot2.*`, `analyse_pilot2.py`) |
| `tests/` | pytest suite |
| `results/summary/stage1/` | Stage 1 summary outputs |
| `results/summary/stage2/` | Pilot-1 summary outputs |
| `results/summary/stage2_pilot2/` | Pilot-2 tuning and summary outputs |
| `docs/` | Stage 1 report, data sources and manifest, pilot history, final report |
| `env.sh` | Environment setup: points every cache, the venv and the data directories to the project volume |
| `pyproject.toml`, `uv.lock`, `requirements.lock.txt` | Pinned environment (Python 3.12) |

## Data (not included)

The datasets are not redistributed. The download URLs, dates and SHA-256 checksums are in [docs/data_sources.md](docs/data_sources.md) and [docs/data_manifest.md](docs/data_manifest.md).

- **Bitbrains GWA-T-12, Rnd subset:** https://atlarge-research.com/gwa-traces/gwa_t_12_rnd.zip (the original host, gwa.ewi.tudelft.nl, no longer resolves). Extract to `data/raw/bitbrains/extracted/` (`rnd/2013-{7,8,9}/<vm>.csv`). This is the only dataset the pilots use.
- **Azure Public Dataset V2 (VM traces, 2019):** link list at https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetLinksV2.txt (CC BY 4.0, 167 GB). It was used only for Stage 1 profiling and the memorisation probe, and is not needed to reproduce the pilots.

## Reproducing both pilots

The pilots were run on macOS with Apple silicon (MPS for the deep models). `env.sh` expects the project at `/Volumes/SAMSUNG/explanation-instability`; edit `EI_VOLUME` and `EI_ROOT` there for another location. LightGBM and torch run in separate processes, which the scripts already do.

1. Set up the environment:

   ```bash
   source env.sh
   ```

   ```bash
   uv sync --frozen
   ```

   ```bash
   uv run pytest -rA
   ```

2. Download the Bitbrains archive, check its SHA-256 against `docs/data_sources.md`, and extract it to `data/raw/bitbrains/extracted/`. The development cohort comes from the committed `cohorts/bitbrains_cohorts.json`. The pilot dataset (`artifacts/pilot/pilot_data.npz` and the parquet files) is built on first use.

3. Run pilot 1 (design v3.1). The run takes a few hours and is resumable:

   ```bash
   caffeinate -dimsu zsh scripts/stage2/run_pilot.sh > data/logs/pilot_runs.log 2>&1
   ```

   ```bash
   uv run python scripts/stage2/analyse_pilot.py
   ```

   The outputs go to `results/summary/stage2/`.

4. Run pilot 2 (design v3.2). Tuning comes first. The committed `tuning_selected.json` holds the frozen selection, and `run_pilot2.sh runs` refuses to start unless that file matches the commit. The runs take about 4.5 hours.

   ```bash
   caffeinate -dimsu zsh scripts/stage2/run_pilot2.sh tune > data/logs/pilot2_tune.log 2>&1
   ```

   ```bash
   caffeinate -dimsu zsh scripts/stage2/run_pilot2.sh runs > data/logs/pilot2_runs.log 2>&1
   ```

   ```bash
   uv run python scripts/stage2/analyse_pilot2.py
   ```

   The outputs go to `results/summary/stage2_pilot2/`.

Given the same raw run outputs, the analysis scripts are deterministic. The closing check reproduced `pilot2_summary.json` byte for byte (see `STATUS.md`). Refitting the deep models on other hardware or library versions may give slightly different numbers.

## Licence

- Code (everything under `src/`, `scripts/` and `tests/`, and other source files): MIT; see [LICENSE](LICENSE).
- Documentation, design and pre-registration files, figures and tables: CC BY 4.0; see [LICENSE-CC-BY-4.0.txt](LICENSE-CC-BY-4.0.txt).
- The datasets are not distributed here and remain under their own licences.
