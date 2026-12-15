#!/bin/zsh
# launch.sh JOBFILE — from the Mac: pull the pushed commit on the VM and start run_jobs.sh in a detached tmux
# session named after the job file (survives SSH disconnects). Reattach: scripts/cpouta/vm.sh -t tmux attach -t NAME
set -euo pipefail
R=/Volumes/SAMSUNG/explanation-instability; J=$1; N=$(basename $J .jobs); C=$(git -C $R rev-parse HEAD)
$R/scripts/cpouta/vm.sh "cd ~/explanation-instability && git fetch -q && git checkout -q $C && \
  tmux new-session -d -s $N 'bash scripts/cpouta/run_jobs.sh $J' && echo started $N at $C"
