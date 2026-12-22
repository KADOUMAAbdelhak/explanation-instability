#!/bin/zsh
# launch.sh JOBFILE HARD_LIMIT_HOURS [GRACE_MIN] — from the Mac: check out the pushed commit on the VM and start
# supervise.sh (runner + auto-shutdown watchdog) in a detached tmux session named after the job file. The VM powers
# off GRACE_MIN (default 10) minutes after the runner ends or stops at a failed job, and in any case at
# HARD_LIMIT_HOURS. Every job line also carries its own limit (run_jobs.sh). Refuses to start without a limit.
# Reattach: scripts/cpouta/vm.sh -t tmux attach -t NAME
set -euo pipefail
R=/Volumes/SAMSUNG/explanation-instability
J=${1:?jobfile}; H=${2:?"hard time limit in hours is mandatory (CLAUDE.md)"}; G=${3:-10}
N=$(basename $J .jobs); C=$(git -C $R rev-parse HEAD); M=$(python3 -c "print(max(1, round($H * 60)))")
$R/scripts/cpouta/vm.sh "cd ~/explanation-instability && git fetch -q && git checkout -q $C && \
  tmux new-session -d -s $N 'bash scripts/cpouta/supervise.sh $J $M $G' && sleep 6 && \
  systemctl is-active ei-watchdog-$N && echo started $N at $C, hard limit $M min, grace $G min"
