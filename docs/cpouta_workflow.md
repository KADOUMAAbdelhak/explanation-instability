# cPouta workflow (CSC, project_2023206)

Standing rule (CLAUDE.md "Compute environment"): cPouta is the primary environment for heavy runs. The Mac does
development, unit tests, small smoke tests, git, and drives cPouta over SSH. This file is the working procedure.
It was first used in Stage C0 (2026-12-15).

## 0. Prerequisites on the Mac (one-off)
- **OpenStack CLI:** in a tool venv on the SSD, `.cache/tools/osc` (gitignored, kept out of `uv.lock`). Install:
  `uv venv --python 3.12 .cache/tools/osc && VIRTUAL_ENV=.cache/tools/osc uv pip install python-openstackclient`.
- **Credential:** an application credential created by the user in the Pouta web UI, saved as
  `~/.config/openstack/clouds.yaml` (mode 600, cloud name `openstack`). Use it with `export OS_CLOUD=openstack`.
  It is never printed, copied or committed.
- **SSH:** the public key `~/.ssh/id_ed25519.pub` is uploaded as key pair `ei-mac`. VM host keys are kept in
  `.cache/tools/known_hosts`, and the current VM address in `.cache/tools/cpouta_host` (both untracked).
- **Security group `ei-ssh`:** TCP 22 from the owner's current IPv4 /32 only. If that IP changes, replace the rule.

## 1. Create a VM (only after the user has approved flavor, count, hours and BU)
```
O=.cache/tools/osc/bin/openstack; export OS_CLOUD=openstack
$O server create --flavor <flavor> --image Ubuntu-24.04 --network project_2023206 --key-name ei-mac \
   --security-group default --security-group ei-ssh \
   --user-data <(printf '#!/bin/bash\nshutdown -h +%d "ei: VM hard limit"\n' <minutes>) --wait <name>
FIP=$($O floating ip create public -f value -c floating_ip_address); $O server add floating ip <name> $FIP
echo $FIP > .cache/tools/cpouta_host
```
The `--user-data` line is mandatory. At first boot it schedules a shutdown after `<minutes>`, so bootstrap and
interactive work are covered by a hard limit even before any job runs. Choose `<minutes>` as the approved campaign
hours plus a small margin; a later `launch.sh` replaces this schedule with its own limit.
Record the creation time (UTC). BU are counted from creation to deletion; a stopped VM still bills.
Security groups: create `ei-ssh` for each campaign (TCP 22 from the owner's current /32) and delete it at teardown.

## 2. Bootstrap (`scripts/cpouta/bootstrap_vm.sh <commit>`, run on the VM)
1. Clone the public repository and check out the pushed commit.
2. Install uv and the uv-managed Python 3.12, then `uv sync --frozen`. This uses the same `uv.lock` as the Mac;
   on Linux torch comes with its CUDA dependencies, about 6 GB of venv.
3. Run the full pytest suite.
4. Write `results/summary/cpouta/platform_<host>.json` with the platform, CPU model, flavor, torch threads and
   library versions.

The VM environment is `scripts/cpouta/env_vm.sh`, the counterpart of `env.sh`: venv, caches, data and artifacts
all live under the VM user's home directory. `tests/test_env.py` is platform-aware: on the Mac it checks the SSD
and MPS, on a VM it checks home-directory paths and CPU torch.

## 3. Inputs (`scripts/cpouta/push_inputs.sh`)
- Copies only processed development-cohort inputs: the `artifacts/pilot/` cache, 282 MB.
- Raw data never leave the SSD. Confirmatory cohorts are not copied before the freeze and the OSF registration.
- Writes the SHA-256 list to `results/summary/cpouta/inputs_sha256.txt` and checks it with `sha256sum -c` on the
  VM; every file must report OK.
- Use Allas instead of scp only for large or shared inputs.

## 4. Runs: always under the auto-shutdown watchdog (user rule 2026-12-20, restated 2026-12-22)
Components (all in `scripts/cpouta/`):

| file | role |
|---|---|
| `launch.sh JOBFILE HARD_LIMIT_HOURS [GRACE_MIN]` | Mac side. Checks out the pushed HEAD on the VM and starts `supervise.sh` in a detached tmux session named after the job file. Refuses to start without a limit, and checks that the watchdog unit is active. |
| `supervise.sh JOBFILE HARD_MIN GRACE_MIN` | Starts `run_jobs.sh` and then the watchdog, as a root systemd unit `ei-watchdog-<name>` outside the user slice, so an OOM kill of the job or of tmux cannot take it down. If the watchdog does not start, it kills the runner: no job runs unwatched. |
| `run_jobs.sh JOBFILE` | Resumable runner. Job file lines are `<output name>\|<limit minutes>\|<command>`, and a line without a limit is refused. Each command runs under `with_limit.py`. Jobs whose `$EI_OUT_DIR/<name>.json` exists are skipped. Stops at the first failed or timed-out job (`STOP_ON_FAIL=0` to continue). |
| `with_limit.py LIMIT_MIN COMMAND` | Per-job wall-clock limit. Runs the command in its own process group; at the limit it sends SIGTERM to the whole group, then SIGKILL after 30 s, and exits 124. |
| `watchdog.sh RUNNER_PID HARD_MIN GRACE_MIN LOG` | At start it schedules `shutdown -h +HARD` (held by systemd-logind, fires even if every process dies). It polls the runner every 30 s. When the runner is gone (queue done, stopped at a failure, killed), it powers off after `GRACE_MIN` minutes (default 10, time to sync). It also powers off itself when the hard limit is reached. |
| `test_watchdog.sh OUTDIR` | Mac dry-run test (`EI_DRYRUN=1`: "power-off" is logged and the runner tree killed). Rerun it after any change to these files. |

- **Mac dry-run test (2026-12-22, `results/summary/cpouta/watchdog_test_mac.txt`): 8/8 pass.** The scenarios:
  1. normal completion;
  2. a failed job stops the queue;
  3. the per-job limit kills the job;
  4. the hard limit powers off while a job runs;
  5. the runner is SIGKILLed;
  6. a line without a limit is refused;
  7. a rerun skips finished jobs;
  8. a start without a limit is refused.

  The real `shutdown`/`systemd-run` path cannot run on the Mac. It is tested first on each new VM type with a
  2-minute job file and grace 0; the VM must reach SHUTOFF on its own.
- **Outputs:** `EI_OUT_DIR` defaults to `$EI_ARTIFACTS/cpouta/<jobfile name>`. Each job writes exactly one JSON
  there, atomically (tmp + `os.replace`). Logs are `$EI_OUT_DIR/logs/<name>.log` (runner) and
  `watchdog_<name>.log`.
- **Watching:** `scripts/cpouta/vm.sh 'tail ~/ei_artifacts/cpouta/<name>/logs/<name>.log'`. Attach with
  `scripts/cpouta/vm.sh -t tmux attach -t <name>`. Cancel a pending shutdown with `sudo shutdown -c`, but only
  while someone is actively watching.
- **One scheduled shutdown at a time:** systemd keeps a single scheduled shutdown. The watchdog's hard-limit
  schedule replaces the boot-time one (§1), and the grace-period power-off replaces the hard-limit one.
- **Billing caveat:** a shut-off cPouta VM still consumes BU. After every power-off, start the VM if needed, sync
  (§5), then shelve or delete it (§6). Check the VM state at every session start. Stopping billing automatically
  from inside the VM would need an OpenStack credential on the VM; this is not set up and would be the user's
  decision.
- **Resume:** after a failure or power-off, start the VM and rerun `launch.sh`; finished jobs are skipped.
- **Metadata:** every output carries host, platform, flavor (from the metadata service), CPU count and torch
  threads. Results from the Mac (MPS) and from cPouta (Linux CPU) are never mixed in one pre-registered analysis
  without a record of it.

## 5. Sync back (`scripts/cpouta/sync_back.sh`)
- Builds `MANIFEST.sha256` on the VM, rsyncs the outputs and logs to `artifacts/cpouta/<vm>/` on the SSD, and
  verifies the manifest there; any line that is not OK is printed.
- Small summaries derived from synced outputs go to `results/summary/cpouta/` and are committed.

## 6. Teardown (after every campaign, and whenever the watchdog has shut a VM down)
- Sync and verify first. Ask the user before deleting anything whose data are not yet synced.
- Then:
  ```
  $O server delete --wait <name>; $O floating ip delete <ip>
  $O volume list
  ```
  Delete any listed volumes only with approval.
- Then delete the floating IP and the `ei-ssh` security group. Keep the `ei-mac` key pair; it costs nothing.
- Report BU = hours from creation to deletion × flavor rate (standard.xxlarge 8.4 BU/h), plus any volume BU.
  Compare this with the project's billing view in MyCSC.

## 7. Lesson from Stage C0 (2026-12-15 to 12-20)
The TFT job was OOM-killed about 3.3 h after the VM was created. The session driving it ended, and nothing shut
the VM down, so it sat idle for 4 d 21 h: 117.4 h, about 986 BU, against an approved cap of 84 BU. The watchdog
rule (§4), the boot-time hard limit (§1) and the stop-at-first-failure runner exist because of this.
