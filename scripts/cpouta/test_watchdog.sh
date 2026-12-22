#!/bin/bash
# test_watchdog.sh OUTDIR — dry-run test of the auto-shutdown watchdog on the Mac (EI_DRYRUN=1: "power off" is
# logged and the runner tree killed instead of shutting the machine down). Writes a PASS/FAIL line per scenario.
HERE=$(cd "$(dirname "$0")" && pwd); BASE=${1:?outdir}; rm -rf "$BASE"; mkdir -p "$BASE"
export EI_DRYRUN=1 EI_ENV_FILE=/Volumes/SAMSUNG/explanation-instability/env.sh EI_WD_POLL=1
W='python3 -c "import os,sys; open(os.environ[\"EI_OUT_DIR\"]+\"/\"+sys.argv[1]+\".json\",\"w\").write(\"{}\")"'
fails=0
run() {  # name hard_min jobfile-content -> starts supervise in background, sets D, J, SP
  D="$BASE/$1"; J="$BASE/$1.jobs"; printf '%b' "$3" > "$J"
  EI_OUT_DIR="$D" bash "$HERE/supervise.sh" "$J" "$2" 0 > "$BASE/$1.supervise.txt" 2>&1 & SP=$!
}
wait_poweroff() {  # wait up to 40 s for the watchdog to "power off"
  for _ in $(seq 40); do grep -q "POWEROFF" "$D/logs/watchdog_$(basename "$J" .jobs).log" 2>/dev/null && return 0; sleep 1; done; return 1
}
check() {  # name condition-description command...
  local n=$1 desc=$2; shift 2
  if "$@"; then echo "PASS $n: $desc"; else echo "FAIL $n: $desc"; fails=$((fails+1)); fi
}
wlog() { cat "$D/logs/watchdog_$(basename "$J" .jobs).log"; }
rlog() { cat "$D/logs/$(basename "$J" .jobs).log"; }

t=$(date +%s); run t1_normal 1 "a|1|$W a\nb|1|$W b\n"; wait_poweroff
check T1 "queue completes, both outputs written, power-off after runner end ($(( $(date +%s)-t ))s)" \
  bash -c "[ -f $D/a.json ] && [ -f $D/b.json ] && grep -q 'RUNNER END' $D/logs/t1_normal.log && grep -q 'DRYRUN POWEROFF in 0 min: runner' $D/logs/watchdog_t1_normal.log"

t=$(date +%s); run t2_fail 1 "a|1|$W a\nb|1|exit 3\nc|1|$W c\n"; wait_poweroff
check T2 "failed job stops the queue (c not run) and triggers power-off ($(( $(date +%s)-t ))s)" \
  bash -c "[ -f $D/a.json ] && [ ! -f $D/c.json ] && grep -q 'FAILED b (exit 3)' $D/logs/t2_fail.log && grep -q 'RUNNER STOP' $D/logs/t2_fail.log && grep -q 'POWEROFF in 0 min: runner' $D/logs/watchdog_t2_fail.log"

t=$(date +%s); run t3_joblimit 1 "a|0.05|sleep 30; $W a\n"; wait_poweroff; e=$(( $(date +%s)-t ))
check T3 "per-job limit (3 s) kills the job (exit 124) and triggers power-off (${e}s)" \
  bash -c "[ ! -f $D/a.json ] && grep -q 'FAILED a (exit 124, time limit)' $D/logs/t3_joblimit.log && grep -q 'POWEROFF in 0 min: runner' $D/logs/watchdog_t3_joblimit.log && [ $e -lt 20 ]"

t=$(date +%s); run t4_hardlimit 0.1 "a|5|sleep 61; $W a\n"; wait_poweroff; e=$(( $(date +%s)-t )); sleep 2
check T4 "hard wall-clock limit (6 s) powers off while the job is still running; job tree killed (${e}s)" \
  bash -c "grep -q 'POWEROFF in 0 min: hard limit' $D/logs/watchdog_t4_hardlimit.log && [ $e -lt 20 ] && ! pgrep -f 'sleep 61' >/dev/null"

run t5_killed 5 "a|5|sleep 62; $W a\n"; sleep 3
RP=$(sed -n 's/.*RUNNER START .* pid \([0-9]*\).*/\1/p' "$D/logs/t5_killed.log"); kill -9 "$RP"; t=$(date +%s); wait_poweroff
check T5 "runner killed with SIGKILL (OOM-like) -> watchdog notices and powers off ($(( $(date +%s)-t ))s after kill)" \
  bash -c "grep -q 'POWEROFF in 0 min: runner $RP ended' $D/logs/watchdog_t5_killed.log"
pkill -f 'sleep 62'  # on a VM the power-off ends orphans; here clean up by hand

run t6_nolimit 1 "x|echo hi\n"; wait_poweroff
check T6 "job line without a per-job limit is refused (FAILED) and powers off" \
  bash -c "grep -q 'FAILED x: no per-job limit' $D/logs/t6_nolimit.log && grep -q POWEROFF $D/logs/watchdog_t6_nolimit.log"

D="$BASE/t1_normal"; J="$BASE/t1_normal.jobs"; rm "$D/logs/watchdog_t1_normal.log"
EI_OUT_DIR="$D" bash "$HERE/supervise.sh" "$J" 1 0 > /dev/null 2>&1 & wait_poweroff
check T7 "rerun resumes: finished jobs are skipped" bash -c "[ \$(grep -c 'skip' $D/logs/t1_normal.log) = 2 ]"

bash "$HERE/supervise.sh" "$BASE/t1_normal.jobs" > "$BASE/t8.txt" 2>&1; rc=$?
check T8 "supervise.sh refuses to start without a hard limit" bash -c "[ $rc != 0 ] && grep -q 'hard limit' $BASE/t8.txt"

wait 2>/dev/null
echo "TOTAL: $((8-fails))/8 passed"
