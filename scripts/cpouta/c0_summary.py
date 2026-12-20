"""Stage C0 summary: synced cPouta outputs (artifacts/cpouta/ei-c0) vs the Mac Phase-0 references.
TFT wrote no JSON (OOM-killed during the chunk test), so its fit and Shapley figures are parsed from the runner log.
Output: results/summary/cpouta/c0_summary.json"""
import ast, csv, json, os, re
from pathlib import Path

S = Path("artifacts/cpouta/ei-c0"); C = S / "cpouta_c0"; P0 = Path("results/summary/phase0")
mac_lasso = json.loads(Path("artifacts/phase0/tuning/lasso/c03_f77.json").read_text())
vm_lasso = json.loads((C / "repro_lasso_c03_f77.json").read_text())
mac = {m: list(csv.DictReader(open(P0 / f"sustained_{m}.csv"))) for m in ("patchtst", "tft")}
med = lambda r: sorted(float(x["seconds_200_probes"]) for x in r)[len(r) // 2]
p8, p16 = (json.loads((C / f"shapley_patchtst_K{k}.json").read_text()) for k in (8, 16))
log = (S / "logs/c0.log").read_text()
tft_fit = ast.literal_eval(re.search(r"tft fit (\{.*\})", log).group(1))  # dict literal written by c0_checks.py
tft_k8 = float(re.search(r"tft K=8 pass 0: ([\d.]+)s", log).group(1))
tft_c2048 = float(re.search(r"tft chunk 2048: ([\d.]+) us/row", log).group(1))
rows_k = lambda k: 200 * 2 ** 10 * k  # TFT: 10 groups -> 1024 coalitions x K background rows per probe
out = {
    "vm": json.loads(Path("results/summary/cpouta/platform_ei-c0.json").read_text()),
    "lasso_c03_f77": {"vm_sum_abs": vm_lasso["sum_abs"], "mac_sum_abs": mac_lasso["sum_abs"],
                      "abs_diff": abs(vm_lasso["sum_abs"] - mac_lasso["sum_abs"]),
                      "rel_diff": abs(vm_lasso["sum_abs"] - mac_lasso["sum_abs"]) / mac_lasso["sum_abs"],
                      "vm_mae": vm_lasso["mae"], "mac_mae": mac_lasso["mae"], "vm_fit_s": vm_lasso["fit_s"],
                      "mac_fit_s": mac_lasso["fit_s"]},
    "lightgbm_c09_f77": "not measured (VM image lacked libgomp1; job failed at import; deferred to hpc.4)",
    "patchtst": {"vm_fit_s": [p8["fit"]["fit_s"], p16["fit"]["fit_s"]], "mac_fit_s": float(mac["patchtst"][0]["fit_s_v11"]),
                 "vm_K8_s_200": p8["seconds_200_probes"], "vm_K16_s_200": p16["seconds_200_probes"],
                 "mac_K16_median_s_200": med(mac["patchtst"])},
    "tft": {"vm_capped_fit": tft_fit, "mac_fit_s": float(mac["tft"][0]["fit_s_v11"]),
            "vm_K8_s_200": tft_k8, "vm_K8_us_per_row": tft_k8 / rows_k(8) * 1e6,
            "mac_K16_s_200": med(mac["tft"]), "mac_K16_us_per_row": med(mac["tft"]) / rows_k(16) * 1e6,
            "vm_predict_us_per_row_chunk2048": tft_c2048,
            "batching_chunks_8192_16384_32768_and_threads": "not measured (OOM-killed at chunk 8192, 31.6 GB RSS; deferred to hpc.4)"},
    "bu": {"created_utc": "2026-12-15T09:03:39Z", "deleted_utc": "2026-12-20T06:32:02Z", "rate_bu_per_h": 8.4,
           "note": "shelved 06:29:27Z (flavor billing assumed stopped from then; confirm in MyCSC)"},
}
from datetime import datetime as D
h_run = (D(2026, 12, 20, 6, 29, 27) - D(2026, 12, 15, 9, 3, 39)).total_seconds() / 3600
out["bu"].update(hours_until_shelved=h_run, bu_estimate=h_run * 8.4, approved_cap_bu=84)
f = Path("results/summary/cpouta/c0_summary.json"); tmp = f.with_suffix(".tmp")
tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, f)
print(json.dumps({k: v for k, v in out.items() if k != "vm"}, indent=1))
