#!/bin/bash
# run_jobs.sh — resumable job runner, run ON the VM inside tmux (see launch.sh).
# JOBFILE: one job per line, "<output name>|<command>"; '#' lines ignored. A job is skipped when
# $EI_ARTIFACTS/cpouta_c0/<output name>.json exists (each job writes exactly one file, atomically), so a
# rerun after a disconnect, reboot or failure resumes where it stopped. Log: $EI_ARTIFACTS/logs/<jobfile>.log
# The runner stops at the first FAILED job (STOP_ON_FAIL=0 to continue); when it exits, the tmux session ends and
# the watchdog (watchdog.sh) shuts the VM down after its grace period.
source ~/explanation-instability/scripts/cpouta/env_vm.sh
JOBFILE=$1; mkdir -p "$EI_ARTIFACTS/logs"; LOG="$EI_ARTIFACTS/logs/$(basename "$JOBFILE" .jobs).log"
echo "$(date -u +%FT%TZ) RUNNER START $JOBFILE commit $(git rev-parse --short HEAD)" >> "$LOG"
while IFS='|' read -r name cmd; do
  [[ -z "$name" || "$name" == \#* ]] && continue
  if [ -f "$EI_ARTIFACTS/cpouta_c0/$name.json" ]; then echo "$(date -u +%T) skip $name (done)" >> "$LOG"; continue; fi
  echo "$(date -u +%T) START $name: $cmd" >> "$LOG"
  bash -c "$cmd" >> "$LOG" 2>&1 && echo "$(date -u +%T) DONE $name" >> "$LOG" || { echo "$(date -u +%T) FAILED $name" >> "$LOG"; [ "${STOP_ON_FAIL:-1}" = 1 ] && { echo "$(date -u +%FT%TZ) RUNNER STOP (failure)" >> "$LOG"; exit 1; }; }
done < "$JOBFILE"
echo "$(date -u +%FT%TZ) RUNNER END" >> "$LOG"
