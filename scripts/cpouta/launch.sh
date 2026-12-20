#!/bin/zsh
# launch.sh JOBFILE HARD_LIMIT_HOURS [GRACE_MIN] — from the Mac: check out the pushed commit on the VM, start
# run_jobs.sh in a detached tmux session named after the job file (survives SSH disconnects) and the mandatory
# auto-shutdown watchdog (watchdog.sh, root systemd unit): the VM shuts itself down GRACE_MIN (default 10) minutes
# after the session ends or the first job fails, and in any case after HARD_LIMIT_HOURS. Refuses to start without
# a limit. Reattach: scripts/cpouta/vm.sh -t tmux attach -t NAME
set -euo pipefail
R=/Volumes/SAMSUNG/explanation-instability
J=${1:?jobfile}; H=${2:?"hard time limit in hours is mandatory (CLAUDE.md)"}; G=${3:-10}
N=$(basename $J .jobs); C=$(git -C $R rev-parse HEAD); M=$(python3 -c "print(max(1, round($H * 60)))")
$R/scripts/cpouta/vm.sh "cd ~/explanation-instability && git fetch -q && git checkout -q $C && \
  tmux new-session -d -s $N 'bash scripts/cpouta/run_jobs.sh $J' && \
  sudo systemd-run --quiet --collect --unit=ei-watchdog-$N bash \$HOME/explanation-instability/scripts/cpouta/watchdog.sh $N $M $G && \
  sleep 3 && systemctl is-active ei-watchdog-$N && echo started $N at $C, hard limit $M min, grace $G min"
