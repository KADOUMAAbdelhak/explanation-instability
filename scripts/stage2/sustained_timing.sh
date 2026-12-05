#!/bin/zsh
# >= 60 min of continuous Shapley computation (DESIGN §11.3), models back to back. Run under caffeinate.
setopt pipefail
cd /Volumes/SAMSUNG/explanation-instability && source env.sh || exit 1
for spec in "lightgbm 20" "dlinear 20" "patchtst 25"; do
  python scripts/stage2/sustained_timing.py ${=spec} 2>&1 | grep --line-buffered -v Warning || { echo "FAILED $spec"; exit 1; }
done
echo "SUSTAINED DONE"
