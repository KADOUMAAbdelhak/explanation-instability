#!/bin/zsh
# Phase 0 tuning (design v4.1 §5.3, IMP-19): one model per process, resumable. Run under caffeinate.
# Usage: run_tuning.sh [model ...]   (default: all, cheapest first)
set -e
source /Volumes/SAMSUNG/explanation-instability/env.sh
cd /Volumes/SAMSUNG/explanation-instability
git diff --quiet HEAD -- configs/phase0_search_spaces.json || { echo "search spaces not committed"; exit 1; }
models=(${@:-ewma lasso lightgbm l1q ebm dlinear patchtst nbeats tft itransformer})
for m in $models; do uv run python scripts/phase0/tune.py $m 2>&1 | grep --line-buffered -vE "Warning|warn\(|cd_fast"; done
echo "TUNING DONE: $models"
