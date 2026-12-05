#!/bin/zsh
# After run_pilot.sh: analysis, then >= 60 min sustained Shapley timing, then Chronos-2 timing. Sequential.
setopt pipefail
cd /Volumes/SAMSUNG/explanation-instability && source env.sh || exit 1
until grep -q "PILOT RUNS DONE" data/logs/pilot_runs.log; do
  grep -q "FAILED" data/logs/pilot_runs.log && { echo "PILOT FAILED"; exit 1; }
  sleep 60
done
python scripts/stage2/analyse_pilot.py 2>&1 | grep --line-buffered -v Warning || { echo "FAILED analyse"; exit 1; }
./scripts/stage2/sustained_timing.sh || { echo "FAILED sustained"; exit 1; }
python scripts/stage2/chronos_timing.py 2>&1 | grep --line-buffered -vE "Warning|it/s\]|s/it\]" || { echo "FAILED chronos"; exit 1; }
echo "POST PILOT DONE"
