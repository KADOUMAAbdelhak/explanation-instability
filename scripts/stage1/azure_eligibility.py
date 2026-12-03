"""§14.3 / §1 Azure eligibility and cohorts. Resumable.

Pass 1 (count): per reading file, distinct 5-min slots per lifetime-candidate VM -> data/interim/azure/counts/<n>.parquet
Pass 2 (merge): eligible = candidate & >= 95% of 8,640 slots; cohorts by identity hash (20 dev, next 500 conf).
Pass 3 (extract): readings of the selected 520 VMs -> data/processed/azure/readings/<n>.parquet

Only completed (read-only) downloads are processed. Uses no CPU values for selection.
Usage: python scripts/stage1/azure_eligibility.py {count|merge|extract}
"""
import json, os, sys, time
from pathlib import Path
import pandas as pd, pyarrow as pa, pyarrow.parquet as pq
from ei.data.azure import read_vmtable, candidates, reading_files, count_readings, merge_counts, extract, N_SLOTS, SLOT_S, TRACE_S
from ei.data.cohorts import assign

D = Path(os.environ["EI_DATA"]); RAW = D / "raw/azure"; INT = D / "interim/azure"; PROC = D / "processed/azure"
(INT / "counts").mkdir(parents=True, exist_ok=True); (PROC / "readings").mkdir(parents=True, exist_ok=True)
done = lambda p: p.exists() and not os.access(p, os.W_OK)
fileno = lambda p: int(p.name.split("-file-")[1].split("-of-")[0])
T_FIRST = 0  # trace start; T_LAST = max(vmdeleted) = end-of-trace marker (2,591,400 s, shared by 224,509 VMs)


def lifetime_candidates():
    vmt = read_vmtable(RAW / "trace_data_vmtable_vmtable.csv.gz")
    global T_LAST
    T_LAST = int(vmt.vmdeleted.max())
    return vmt, candidates(vmt, T_FIRST, T_LAST)


def count():
    _, cand = lifetime_candidates()
    arr = pa.array(cand.vmid.astype(str).tolist())
    for p in reading_files(RAW):
        out = INT / "counts" / f"{fileno(p):03d}.parquet"
        if out.exists() or not done(p):
            continue
        t = time.time(); agg, st = count_readings(p, arr)
        agg.reset_index().assign(**{k: v for k, v in st.items() if k != "file"}).to_parquet(out)
        print(f"count {p.name}: rows={st['rows']} ts=[{st['ts_min']},{st['ts_max']}] vms={len(agg)} {time.time()-t:.0f}s", flush=True)


def merge():
    vmt, cand = lifetime_candidates()
    files = sorted((INT / "counts").glob("*.parquet"))
    if len(files) != 195:
        sys.exit(f"only {len(files)}/195 files counted")
    per = [pd.read_parquet(f).set_index("vmid") for f in files]
    ts_min = min(int(a.ts_min.iloc[0]) for a in per if len(a)); ts_max = max(int(a.ts_max.iloc[0]) for a in per if len(a))
    n = merge_counts([a[["n", "smin", "smax"]] for a in per]).reindex(cand.vmid.astype(str), fill_value=0)
    cov = n / N_SLOTS
    elig = cov[cov >= 0.95].index.tolist()
    c = assign("azure", elig, 20, 500)
    summ = {"vmtable_rows": len(vmt), "vmcreated_min": int(vmt.vmcreated.min()), "vmdeleted_max": int(vmt.vmdeleted.max()),
            "reading_ts_min": ts_min, "reading_ts_max": ts_max, "lifetime_candidates": len(cand),
            "coverage_quantiles": cov.quantile([0, .05, .5, 1]).round(4).to_dict(), "eligible": len(elig),
            "development": len(c["development"]), "confirmatory": len(c["confirmatory"])}
    print(json.dumps(summ, indent=1))
    (INT / "eligibility_summary.json").write_text(json.dumps(summ, indent=1))
    pd.DataFrame({"vmid": n.index, "n_slots": n.values}).to_parquet(INT / "slot_counts.parquet")
    Path("cohorts/azure_cohorts.json").write_text(json.dumps({
        "corpus": "azure", "status": "PROVISIONAL until Stage 1 gate",
        "rule": "rank eligible VMs by int(sha256('azure:'+vmid)); lowest 20 = development; next 500 = confirmatory",
        "eligibility": f"vmcreated <= {T_FIRST}, vmdeleted >= {T_LAST}, >= 95% of {N_SLOTS} 5-min slots with a reading",
        "n_eligible": len(elig), **c}, indent=1))


def extract_selected():
    c = json.loads(Path("cohorts/azure_cohorts.json").read_text())
    keep = pa.array(c["development"] + c["confirmatory"])
    for p in reading_files(RAW):
        out = PROC / "readings" / f"{fileno(p):03d}.parquet"
        if out.exists() or not done(p):
            continue
        t = extract(p, keep)
        if t is not None:
            pq.write_table(t, out)
        else:
            pq.write_table(pa.table({"timestamp": pa.array([], pa.int64()), "vmid": pa.array([], pa.string())}), out)
        print(f"extract {p.name}: {0 if t is None else t.num_rows} rows", flush=True)


{"count": count, "merge": merge, "extract": extract_selected}[sys.argv[1]]()
