#!/bin/zsh
# Pilot 2 (design v3.2). Phase "tune": IMP-17 tuning (EWMA, LightGBM, DLinear, PatchTST); the selected configurations
# are then committed (frozen) before phase "runs": 61 runs per model (IMP-18), each model in its own process.
# Resumable; run under caffeinate. Usage: run_pilot2.sh {tune|runs}
set -e
source /Volumes/SAMSUNG/explanation-instability/env.sh
cd /Volumes/SAMSUNG/explanation-instability
if [[ $1 == tune ]]; then
  for m in ewma lightgbm dlinear patchtst; do uv run python scripts/stage2/tune_pilot2.py $m; done
  echo "TUNING DONE"
elif [[ $1 == runs ]]; then
  git diff --quiet HEAD -- results/summary/stage2_pilot2/tuning_selected.json && git ls-files --error-unmatch results/summary/stage2_pilot2/tuning_selected.json >/dev/null || { echo "tuning_selected.json not committed (frozen) yet"; exit 1; }
  for m in lightgbm dlinear patchtst; do uv run python scripts/stage2/run_pilot2.py $m; done
  echo "PILOT2 RUNS DONE"
else
  echo "usage: run_pilot2.sh {tune|runs}"; exit 2
fi
