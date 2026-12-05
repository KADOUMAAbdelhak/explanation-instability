import numpy as np
import pandas as pd
import pytest

from ei.data.bitbrains import SLOT_S, to_grid
from ei.data.cohorts import assign, rank_by_hash, vm_hash


def test_hash_is_deterministic_and_corpus_specific():
    assert vm_hash("bitbrains", "1") == vm_hash("bitbrains", "1")
    assert vm_hash("bitbrains", "1") != vm_hash("azure", "1")
    # pinned value guards against accidental change of the rule
    assert hex(vm_hash("bitbrains", "1"))[:12] == hex(int(__import__("hashlib").sha256(b"bitbrains:1").hexdigest(), 16))[:12]


def test_rank_is_order_invariant():
    ids = [str(i) for i in range(1, 200)]
    assert rank_by_hash("bitbrains", ids) == rank_by_hash("bitbrains", list(reversed(ids)))


def test_assign_partitions_and_sizes():
    ids = [str(i) for i in range(1, 404)]
    c = assign("bitbrains", ids, 50, None)
    assert len(c["development"]) == 50 and len(c["confirmatory"]) == 353
    assert not set(c["development"]) & set(c["confirmatory"])
    assert set(c["development"]) | set(c["confirmatory"]) == set(ids)
    a = assign("azure", [f"v{i}" for i in range(1000)], 20, 500)
    assert len(a["development"]) == 20 and len(a["confirmatory"]) == 500
    a2 = assign("azure", [f"v{i}" for i in range(100)], 20, 500)
    assert len(a2["confirmatory"]) == 80


def test_assign_rejects_duplicates_and_too_few():
    with pytest.raises(ValueError):
        rank_by_hash("x", ["1", "1"])
    with pytest.raises(ValueError):
        assign("x", ["1"], 2, None)


def _df(ts, vals):
    return pd.DataFrame({"ts": np.asarray(ts, dtype="int64"), "v": np.asarray(vals, dtype=float)})


def test_grid_regular_and_jitter():
    t0 = 1_000_000
    ts = [t0 + i * SLOT_S + j for i, j in zip(range(6), [0, 5, -7, 20, -40, 3])]
    g, c = to_grid(_df(ts, range(6)), t0, t0 + 6 * SLOT_S, ["v"])
    assert g["v"].tolist() == [0, 1, 2, 3, 4, 5]
    assert c["observed_slots"] == 6 and c["slot_collisions"] == 0


def test_grid_gap_over_450s_leaves_missing_slot_no_interpolation():
    t0 = 0
    ts = [0, 300, 300 + 451 + 150, 1200]  # 300 -> 901 is a 601 s gap
    g, _ = to_grid(_df(ts, [1, 2, 3, 4]), t0, 1500, ["v"])
    assert g["v"].iloc[0] == 1 and g["v"].iloc[1] == 2
    assert np.isnan(g["v"].iloc[2])
    assert g["v"].iloc[3] == 3 and g["v"].iloc[4] == 4


def test_grid_duplicates_and_collisions():
    ts = [0, 0, 0, 290, 310]
    vals = [1, 1, 9, 2, 3]  # exact dup, conflicting dup (first kept), collision in slot 1 (310 closer? no: 290 dist 10, 310 dist 10 -> first by sort)
    g, c = to_grid(_df(ts, vals), 0, 600, ["v"])
    assert c["exact_dup"] == 1 and c["conflict_dup"] == 1 and c["slot_collisions"] == 1
    assert g["v"].iloc[0] == 1


def test_azure_merge_counts_boundary_dedup():
    from ei.data.azure import merge_counts
    f1 = pd.DataFrame({"n": [3, 2], "smin": [0, 5], "smax": [2, 6]}, index=["a", "b"])
    f2 = pd.DataFrame({"n": [3, 1], "smin": [2, 8], "smax": [4, 8]}, index=["a", "b"])  # a: slot 2 straddles
    m = merge_counts([f1, f2])
    assert m["a"] == 5 and m["b"] == 3


def test_azure_count_and_extract(tmp_path):
    import gzip

    import pyarrow as pa

    from ei.data.azure import count_readings, extract
    rows = ["0,x,1,2,1.5", "300,x,1,2,1.5", "300,x,1,2,1.5", "600,y,0,1,0.5", "900,x,1,3,2"]
    p = tmp_path / "trace_data_vm_cpu_readings_vm_cpu_readings-file-1-of-195.csv.gz"
    with gzip.open(p, "wt") as f:
        f.write("\n".join(rows) + "\n")
    agg, st = count_readings(p, pa.array(["x"]))
    assert agg.loc["x", "n"] == 3 and agg.loc["x", "smin"] == 0 and agg.loc["x", "smax"] == 3
    assert st["rows"] == 5 and st["ts_min"] == 0 and st["ts_max"] == 900
    t = extract(p, pa.array(["y"]))
    assert t.num_rows == 1 and t.column("vmid").to_pylist() == ["y"]
