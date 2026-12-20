# Stage C0 report: cPouta setup on the default quota (2026-12-15 to 12-20)

Development VMs only. Study (a) is unchanged: no freeze, no use of confirmatory data. Numbers come from
`results/summary/cpouta/c0_summary.json`, produced by `scripts/cpouta/c0_summary.py` from the synced outputs in
`artifacts/cpouta/ei-c0/`; those were checked against the VM's SHA-256 manifest and all matched.

## Findings
1. **BU overrun.** Approved: 10 h / 84 BU. Estimated use: **117.4 h ≈ 986 BU**.
   - The TFT job was OOM-killed on 2026-12-15 at about 12:23 UTC, 3.3 h after the VM was created.
   - The session driving the VM had ended. Nothing shut the VM down, so it sat idle and billing until it was
     shelved on 2026-12-20 at 06:29 UTC. It was deleted at 06:32 UTC.
   - The estimate is 117.43 h × 8.4 BU/h. The project's billing view in MyCSC is the authoritative figure.
   - New rule, from the user, applied from now on: every job runs under an auto-shutdown watchdog with a hard
     time limit (CLAUDE.md; `docs/cpouta_workflow.md` §1, §4, §6).
2. **Same results on both platforms (Lasso).** Refitting candidate c03 on fold d77 on the VM gives an
   absolute-error sum of 11454.690873687581, against 11454.690873687583 on the Mac. The difference is 1.8·10⁻¹² in
   absolute terms and 1.6·10⁻¹⁶ in relative terms, i.e. the same up to float64 rounding.
3. **The standard CPU flavor is 3–8× slower than the Mac (M3, MPS) for the deep models.** The ratios below are
   cPouta time divided by Mac time:

   | | cPouta standard.xxlarge (8 vCPU Skylake) | Mac M3 (MPS) | ratio |
   |---|---|---|---|
   | PatchTST v11 fit (14,730 steps) | 2,684 s and 2,603 s | 334 s | ≈ 8.0× |
   | PatchTST Shapley, 200 probes, K = 16 | 277 s (1 pass) | 57.4 s (median) | ≈ 4.8× |
   | PatchTST Shapley, 200 probes, K = 8 | 83.5 s and 82.6 s | — | — |
   | TFT v11 fit | 11,207 s, projected from 1.52 s/step × 7,380 steps (300-step capped run) | 3,445 s | ≈ 3.3× |
   | TFT Shapley, 200 probes | K = 8: 4,706 s, i.e. 2,872 µs per predicted row | K = 16: 2,750 s, i.e. 839 µs/row | ≈ 3.4× per row |

   - **PatchTST:** K = 16 cost 3.3 times K = 8 rather than twice, so Shapley cost was not linear in K on this CPU.
   - **TFT:** a separate prediction measurement with 2,048-row chunks gave 2,814 µs/row, close to the per-row rate
     inside the Shapley pass. At this chunk size, TFT's cost is model compute rather than per-call overhead.
4. **Not measured, deferred to the hpc.4 VMs (user decision, 2026-12-20):**
   - **LightGBM refit (c09, fold d77).** The VM image lacked the OpenMP runtime `libgomp1`, so the job failed at
     import. The bootstrap now installs it. The test suite never imported lightgbm, which is why the gap went
     unnoticed; there is now a test for it.
   - **TFT batching:** predictions with 8,192, 16,384 and 32,768-row chunks, and thread scaling. The 8,192-row
     chunk was OOM-killed at 31.6 GB resident memory on the 31 GB flavor. On larger-memory flavors, cap the chunk
     (or test sizes in increasing order inside a memory guard).
   - **Part (c), the compute-plan projection for hpc flavors.** The standard-flavor timings above are not
     representative of hpc.4 (user decision), so no projection was made. Timings for the compute plan must come
     from the hpc.4 VMs.

## What was set up and verified
- **VM:** ei-c0, standard.xxlarge (8 vCPU, 32 GB, 80 GB disk), Ubuntu 24.04, kernel 6.8, CPU "Intel Xeon
  Processor (Skylake, IBRS, no TSX)" with AVX-512.
- **Software:** Python 3.12.16, torch 2.15.0 (CPU, 8 threads), numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1,
  lightgbm 4.7.0, neuralforecast 3.4.0, interpret 0.7.8. Recorded in `results/summary/cpouta/platform_ei-c0.json`.
- **Bootstrap:** from git with `uv sync --frozen`, using the same `uv.lock` as the Mac.
- **Tests:** 55/55 passed on the VM after `tests/test_env.py` was made platform-aware. Now 56/56 on the Mac, with the
  added lightgbm runtime test.
- **Inputs:** only the development-cohort cache (`artifacts/pilot/`, 282 MB) was copied. SHA-256 matched on both
  sides for all six files (`results/summary/cpouta/inputs_sha256.txt`). Raw data stayed on the SSD.
- **Tooling:** tmux job runner with skip-if-done atomic outputs; checksum-verified sync back; workflow doc.
  Since C0 the tooling also has the watchdog (`scripts/cpouta/watchdog.sh`), a mandatory hard limit in
  `launch.sh`, stop-at-first-failure in the runner, and the flavor recorded from the metadata service. In C0 the
  per-run metadata field `flavor` was empty; the platform record has it.
  - **Not yet tested:** the watchdog and the boot-time limit. There was no VM to test them on after the rule was
    set. Test them first on the next VM: a 2-minute dummy job with a short grace period, then check that the VM
    reaches SHUTOFF.
- **Teardown (2026-12-20):** the VM is deleted, the floating IP released and the `ei-ssh` security group removed.
  There are no volumes. The `ei-mac` key pair (free) is kept.

## Incidents
- **Commit 2b6e499** added an in-process lightgbm test that segfaulted on the Mac (torch and lightgbm in one
  process). It was on `main` for a few minutes; ec8869b runs the check in a subprocess instead.
- **The user's IP changed between sessions**, which locked out SSH until the `ei-ssh` rule was updated. Expect this
  whenever the Mac changes network.

## Decisions needed
- None for C0. Next: once the hpc.4 quota is approved, a costed plan for the deferred checks and the compute-plan
  timings, run under the watchdog.
