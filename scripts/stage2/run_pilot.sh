#!/bin/zsh
# Runs the three pilot models one after another (separate processes). Resumable. Run under caffeinate.
setopt pipefail
cd /Volumes/SAMSUNG/explanation-instability && source env.sh || exit 1
for m in lightgbm dlinear patchtst; do
  python scripts/stage2/run_pilot.py $m 2>&1 | grep --line-buffered -v Warning || { echo "FAILED $m"; exit 1; }
done
echo "PILOT RUNS DONE"
