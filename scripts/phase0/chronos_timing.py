"""Phase 0 (design v4.1 §5.2, §10): Chronos-2 fine-tuning and grouped-Shapley timing on MPS; rung-6 rule.
Adapted from scripts/stage2/chronos_timing.py (pilot version, never run); the PatchTST reference is now the Phase 0
tuned PatchTST: median seconds per 200-probe Shapley pass in results/summary/phase0/sustained_patchtst.csv.

Rung-6 rule: keep fine-tuned Chronos-2 only if fine-tuning takes ≤ 30 min per version on MPS AND its grouped-Shapley
time per version is ≤ 2× PatchTST's (tuned PatchTST, sustained timing, per 200-probe version).

Fine-tuning (AMD-5c), largest window (version 11, refit at end of day 84), 50 development VMs: target = hourly-p95
series, past covariate = hourly mean, known-future covariates = hour of day and weekday (G9); missing hours forward-
filled (AMD-8); context 168 h; prediction length 24; library defaults otherwise (full fine-tuning, 1,000 steps,
batch 256, lr 1e-6). If the run passes 35 min it is stopped and the full time is extrapolated from the steps done.
Shapley cost: Chronos-2 consumes G1–G9 → 2^9 coalitions × K = 16 draws = 8,192 forecasts per probe, 200 probes per
version. Measured as median batch throughput over 5 batches of 1,024 forecasts with the same input structure, then
extrapolated (the calibration a + b·s is negligible).
"""
import json, os, time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from transformers import TrainerCallback

from ei.data import prep
from ei.data.bitbrains import read_vm, to_grid, window_bounds
from ei.data.calendar import bitbrains_calendar, bitbrains_origin_unix
from ei.data.cleaning import EAAI_RULE

OUT = Path("results/summary/phase0"); OUT.mkdir(parents=True, exist_ok=True)
A = Path(os.environ["EI_ARTIFACTS"]) / "phase0"
dev = json.loads(Path("cohorts/bitbrains_cohorts.json").read_text())["development"]
s, e = window_bounds()
n_h = 84 * 24
cal = bitbrains_calendar(bitbrains_origin_unix(1, 0) + np.arange(n_h + 24) * 3600)


def ffill(x):
    return pd.Series(x).ffill().bfill().to_numpy()


series = []
for vm in dev:
    raw = read_vm(Path(os.environ["EI_DATA"]) / "raw/bitbrains/extracted", vm)
    h = prep.hourly(to_grid(raw[~EAAI_RULE(raw)], s, e, ["cpu_pct"])[0]["cpu_pct"].to_numpy(dtype=float))
    series.append({"target": ffill(h["p95"][:n_h]),
                   "past_covariates": {"mean": ffill(h["mean"][:n_h]), "hour": cal.hour[:n_h].astype(float),
                                       "weekday": cal.weekday[:n_h].astype(float)},
                   "future_covariates": {"hour": None, "weekday": None}})

from chronos import Chronos2Pipeline  # noqa: E402

pipe = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="mps", torch_dtype=torch.float32)


class Clock(TrainerCallback):
    def __init__(self, limit_s):
        self.t0, self.limit, self.steps = None, limit_s, 0

    def on_train_begin(self, args, state, control, **kw):
        self.t0 = time.time()

    def on_step_end(self, args, state, control, **kw):
        self.steps = state.global_step
        if time.time() - self.t0 > self.limit:
            control.should_training_stop = True


clock = Clock(35 * 60)
t0 = time.time()
pipe.fit(series, prediction_length=24, context_length=168, num_steps=1000, batch_size=256,
         output_dir=str(A / "chronos_ft"), callbacks=[clock], report_to="none", save_strategy="no")
ft_wall = time.time() - t0
train_s = time.time() - clock.t0
ft_full = train_s / max(clock.steps, 1) * 1000 + (ft_wall - train_s)

# Shapley throughput (zero-shot weights; same architecture and cost as the fine-tuned model)
rng = np.random.default_rng(0)
B_ = 1024


def batch():
    out = []
    for _ in range(B_):
        i = rng.integers(0, len(series)); k = rng.integers(168, n_h)
        tg = series[i]["target"][k - 168:k]; pc = series[i]["past_covariates"]
        out.append({"target": tg, "past_covariates": {"mean": pc["mean"][k - 168:k], "hour": pc["hour"][k - 168:k],
                                                       "weekday": pc["weekday"][k - 168:k]},
                    "future_covariates": {"hour": cal.hour[k:k + 24].astype(float), "weekday": cal.weekday[k:k + 24].astype(float)}})
    return out


times = []
for b in range(6):
    inp = batch()
    torch.mps.synchronize(); t = time.time()
    pipe.predict_quantiles(inp, prediction_length=24, quantile_levels=[0.5])
    torch.mps.synchronize(); times.append(time.time() - t)
per_forecast = float(np.median(times[1:])) / B_  # first batch = warm-up
shap_version_s = per_forecast * 2**9 * 16 * 200

pt = pd.read_csv(OUT / "sustained_patchtst.csv")
pt_shap = float(pt.seconds_200_probes.median())
res = {"finetune_steps_done": clock.steps, "finetune_train_s_measured": train_s, "finetune_wall_s_measured": ft_wall,
       "finetune_s_projected_1000_steps": ft_full, "predict_batch_s": times, "per_forecast_s": per_forecast,
       "shapley_s_per_version_projected": shap_version_s, "patchtst_shapley_s_per_version_median": pt_shap,
       "rule_finetune_le_30min": ft_full <= 1800, "rule_shapley_le_2x_patchtst": shap_version_s <= 2 * pt_shap}
res["rung6_keep"] = bool(res["rule_finetune_le_30min"] and res["rule_shapley_le_2x_patchtst"])
print(json.dumps(res, indent=1, default=float))
tmp = OUT / "chronos_timing.tmp.json"; tmp.write_text(json.dumps(res, indent=1, default=float)); os.replace(tmp, OUT / "chronos_timing.json")
