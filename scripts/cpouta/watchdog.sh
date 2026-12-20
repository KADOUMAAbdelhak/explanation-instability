#!/bin/bash
# watchdog.sh SESSION HARD_LIMIT_MIN GRACE_MIN — auto-shutdown watchdog, started by launch.sh as a root systemd unit
# (outside the user's slice, so an OOM kill of the job or of tmux does not take it down).
#  1. Hard limit: schedules `shutdown -h +HARD_LIMIT_MIN` at once. That schedule is held by systemd-logind and
#     fires even if this watchdog dies.
#  2. Job end/failure: polls every 60 s; as soon as the tmux session SESSION is gone (runner finished, stopped at
#     the first FAILED job, crashed or was killed) it reschedules shutdown to +GRACE_MIN (time to sync back), then exits.
# Cancel a pending shutdown on the VM with `sudo shutdown -c` (only while someone is actively watching).
# NOTE: a shut-off cPouta VM still consumes BU. Shutdown stops the job and caps the damage only until the VM is
# shelved or deleted from the Mac (teardown); see docs/cpouta_workflow.md.
set -u
S=$1; HARD=$2; GRACE=$3; LOG=/home/ubuntu/ei_artifacts/logs/watchdog_$S.log
mkdir -p "$(dirname "$LOG")"
echo "$(date -u +%FT%TZ) WATCHDOG START session=$S hard_limit=${HARD}min grace=${GRACE}min" >> "$LOG"
shutdown -h "+$HARD" "ei watchdog: hard time limit ($HARD min)" >> "$LOG" 2>&1
sleep 30  # let the tmux session come up
while sudo -u ubuntu tmux has-session -t "$S" 2>/dev/null; do sleep 60; done
echo "$(date -u +%FT%TZ) session $S ended -> shutdown in $GRACE min" >> "$LOG"
tail -3 "/home/ubuntu/ei_artifacts/logs/$S.log" >> "$LOG" 2>/dev/null
shutdown -h "+$GRACE" "ei watchdog: job session $S ended" >> "$LOG" 2>&1
