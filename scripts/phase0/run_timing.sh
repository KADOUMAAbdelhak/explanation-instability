#!/bin/zsh
# Phase 0 timing (design v4.1 §10): >= 60 min sustained grouped Shapley per deep model; short passes for the others.
# One model per process. Run under caffeinate after tuning.
set -e
source /Volumes/SAMSUNG/explanation-instability/env.sh
cd /Volumes/SAMSUNG/explanation-instability
for spec in "dlinear 60" "patchtst 60" "nbeats 60" "tft 60" "itransformer 60" "lasso 5" "l1q 5" "lightgbm 5" $EXTRA; do
  [ -f results/summary/phase0/sustained_${spec%% *}.csv ] && { echo "skip ${spec%% *} (done)"; continue; }
  uv run python scripts/phase0/sustained_timing.py ${=spec} 2>&1 | grep --line-buffered -vE "Warning|warn\("
done
echo "TIMING DONE"
