#!/bin/bash
# run_jobs.sh JOBFILE — resumable job runner (started by supervise.sh, never on its own on a VM).
# JOBFILE: one job per line, "<output name>|<limit minutes>|<command>"; '#' lines ignored. The per-job limit is
# mandatory: each command runs under with_limit.py and is killed (exit 124) when it exceeds its limit.
# Each job writes exactly one file, $EI_OUT_DIR/<output name>.json, atomically; jobs whose file exists are skipped,
# so a rerun resumes where it stopped. The runner stops at the first FAILED job (STOP_ON_FAIL=0 to continue).
# EI_OUT_DIR defaults to $EI_ARTIFACTS/cpouta/<jobfile name>; log: $EI_OUT_DIR/logs/<jobfile name>.log.
# EI_ENV_FILE (default scripts/cpouta/env_vm.sh) is sourced first; the Mac dry-run test passes env.sh.
HERE=$(cd "$(dirname "$0")" && pwd)
source "${EI_ENV_FILE:-$HERE/env_vm.sh}" >/dev/null
JOBFILE=$1; NAME=$(basename "$JOBFILE" .jobs)
export EI_OUT_DIR="${EI_OUT_DIR:-$EI_ARTIFACTS/cpouta/$NAME}"; mkdir -p "$EI_OUT_DIR/logs"
LOG="$EI_OUT_DIR/logs/$NAME.log"; PY=$(command -v python3 || command -v python)
echo "$(date -u +%FT%TZ) RUNNER START $JOBFILE pid $$ commit $(git -C "$HERE" rev-parse --short HEAD 2>/dev/null)" >> "$LOG"
while IFS='|' read -r name limit cmd; do
  [[ -z "$name" || "$name" == \#* ]] && continue
  if [ -f "$EI_OUT_DIR/$name.json" ]; then echo "$(date -u +%T) skip $name (done)" >> "$LOG"; continue; fi
  if ! [[ "$limit" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
    echo "$(date -u +%T) FAILED $name: no per-job limit (format name|limit_min|command)" >> "$LOG"; rc=2
  else
    echo "$(date -u +%T) START $name (limit $limit min): $cmd" >> "$LOG"
    "$PY" "$HERE/with_limit.py" "$limit" "$cmd" >> "$LOG" 2>&1; rc=$?
    [ $rc = 0 ] && { echo "$(date -u +%T) DONE $name" >> "$LOG"; continue; }
    echo "$(date -u +%T) FAILED $name (exit $rc$([ $rc = 124 ] && echo ', time limit'))" >> "$LOG"
  fi
  [ "${STOP_ON_FAIL:-1}" = 1 ] && { echo "$(date -u +%FT%TZ) RUNNER STOP (failure)" >> "$LOG"; exit 1; }
done < "$JOBFILE"
echo "$(date -u +%FT%TZ) RUNNER END" >> "$LOG"
