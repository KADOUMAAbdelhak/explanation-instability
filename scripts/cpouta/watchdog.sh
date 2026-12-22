#!/bin/bash
# watchdog.sh RUNNER_PID HARD_LIMIT_MIN GRACE_MIN LOG — auto-shutdown watchdog (started by supervise.sh).
# On a VM it runs as a root systemd unit, outside the user's slice, so an OOM kill of the job, the runner or tmux
# cannot take it down.
#  - Hard wall-clock limit: on a VM it schedules `shutdown -h +HARD_LIMIT_MIN` at once (held by systemd-logind,
#    fires even if this script dies), and it also powers off itself when the limit is reached.
#  - Job end or failure: polls every EI_WD_POLL seconds (default 30); when the runner process is gone (queue done,
#    stopped at the first failed job, crashed or killed) it powers off after GRACE_MIN minutes (time to sync).
# EI_DRYRUN=1 (Mac test): logs "DRYRUN POWEROFF ..." and kills the runner instead of shutting the machine down.
# A shut-off cPouta VM still bills: shelve or delete it from the Mac after the shutdown (docs/cpouta_workflow.md).
set -u
RP=$1; HARD=$2; GRACE=$3; LOG=$4; POLL=${EI_WD_POLL:-30}; DRY=${EI_DRYRUN:-0}
HARD_S=$(awk -v m="$HARD" 'BEGIN{printf "%d", m*60}'); HARD_CEIL=$(awk -v m="$HARD" 'BEGIN{printf "%d", (m==int(m))?m:int(m)+1}')
kill_tree() { local c; for c in $(pgrep -P "$1"); do kill_tree "$c"; done; kill "$1" 2>/dev/null; }
say() { echo "$(date -u +%FT%TZ) WATCHDOG $*" >> "$LOG"; }
poweroff() {  # $1 minutes, $2 reason
  if [ "$DRY" = 1 ]; then
    say "DRYRUN POWEROFF in $1 min: $2"; kill_tree "$RP"
  else
    say "POWEROFF in $1 min: $2"; shutdown -h "+$1" "ei watchdog: $2" >> "$LOG" 2>&1
  fi
}
say "START runner_pid=$RP hard_limit=${HARD}min grace=${GRACE}min poll=${POLL}s dryrun=$DRY"
if [ "$DRY" = 1 ]; then say "DRYRUN would schedule backstop shutdown +$HARD_CEIL"
else shutdown -h "+$HARD_CEIL" "ei watchdog: hard limit ${HARD} min" >> "$LOG" 2>&1; fi
T0=$(date +%s)
while true; do
  if ! kill -0 "$RP" 2>/dev/null; then
    tail -2 "${LOG%/*}/$(basename "${LOG#*watchdog_}" .log).log" 2>/dev/null | sed 's/^/  runner: /' >> "$LOG"
    poweroff "$GRACE" "runner $RP ended"; exit 0
  fi
  if [ $(( $(date +%s) - T0 )) -ge "$HARD_S" ]; then poweroff 0 "hard limit ${HARD} min reached"; exit 0; fi
  sleep "$POLL"
done
