#!/bin/bash
# supervise.sh JOBFILE HARD_LIMIT_MIN GRACE_MIN — start the runner and its watchdog; no job runs without one.
# Started inside tmux by launch.sh on a VM (EI_DRYRUN unset: watchdog = root systemd unit ei-watchdog-<name>), or
# directly on the Mac for the dry-run test (EI_DRYRUN=1: watchdog = background process that only logs).
HERE=$(cd "$(dirname "$0")" && pwd)
J=${1:?jobfile}; HARD=${2:?"hard limit (minutes) is mandatory"}; GRACE=${3:-10}; NAME=$(basename "$J" .jobs)
source "${EI_ENV_FILE:-$HERE/env_vm.sh}" >/dev/null
export EI_OUT_DIR="${EI_OUT_DIR:-$EI_ARTIFACTS/cpouta/$NAME}"; mkdir -p "$EI_OUT_DIR/logs"
WLOG="$EI_OUT_DIR/logs/watchdog_$NAME.log"
bash "$HERE/run_jobs.sh" "$J" & RP=$!
if [ "${EI_DRYRUN:-0}" = 1 ]; then
  nohup env EI_DRYRUN=1 EI_WD_POLL="${EI_WD_POLL:-30}" bash "$HERE/watchdog.sh" $RP "$HARD" "$GRACE" "$WLOG" >/dev/null 2>&1 &
  WP=$!; sleep 1; kill -0 $WP 2>/dev/null; ok=$?
else
  sudo systemd-run --quiet --collect --unit="ei-watchdog-$NAME" bash "$HERE/watchdog.sh" $RP "$HARD" "$GRACE" "$WLOG"
  sleep 2; systemctl is-active --quiet "ei-watchdog-$NAME"; ok=$?
fi
if [ $ok != 0 ]; then echo "watchdog failed to start -> killing runner" | tee -a "$WLOG"; pkill -P $RP; kill $RP; exit 3; fi
echo "runner $RP under watchdog ($NAME, hard ${HARD} min, grace ${GRACE} min)"
wait $RP
