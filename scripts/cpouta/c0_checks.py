"""Stage C0 platform checks on a cPouta VM (development VMs only; design v4.1 untouched).

  repro MODEL INDEX FOLD     refit Phase-0 tuning candidate INDEX on fold FOLD (seed 0, same code path as
                             scripts/phase0/tune.py) and write the fold MAE; compare with the Mac JSON afterwards.
  shapley MODEL K PASSES [STEPS]
                             fit the version-11 model with the tuned configuration (full fit, or, with STEPS,
                             a training loop capped at STEPS optimiser steps that records seconds per step: Shapley
                             cost does not depend on the weights), then time exact grouped Shapley for the 200
                             primary probes with the first K of the 16 background draws per probe, PASSES times.
                             For TFT also times predict() on one fixed batch with several chunk sizes and threads.
Every job writes one JSON atomically to $EI_ARTIFACTS/cpouta_c0/ (skipped by the runner if it already exists).
"""
import json, math, os, platform, socket, sys, time
from pathlib import Path

import numpy as np

from ei.config import BITBRAINS_R1_REFIT_DAYS as REFIT
from ei.pilot.data import load_or_build

OUT = Path(os.environ["EI_ARTIFACTS"]) / "cpouta_c0"; OUT.mkdir(parents=True, exist_ok=True)
SEL = json.loads(Path("results/summary/phase0/tuning_selected.json").read_text())


def write(name, obj):
    import torch
    obj["meta"] = {"host": socket.gethostname(), "platform": platform.platform(), "flavor": os.environ.get("EI_FLAVOR", ""),
                   "torch_threads": torch.get_num_threads(), "cpus": os.cpu_count(), "finished_unix": time.time()}
    f = OUT / f"{name}.json"; tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1)); os.replace(tmp, f)
    print(f"{time.strftime('%H:%M:%S')} wrote {f.name}", flush=True)


def log(msg):
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


d = load_or_build(Path(os.environ["EI_ARTIFACTS"]) / "pilot")
meta, X, y = d["meta"], d["X"], d["y"]
cmd, MODEL = sys.argv[1], sys.argv[2]

if cmd == "repro":
    from ei.models.ladder import make
    from ei.tuning.spaces import candidates, fold_rows
    i, c = int(sys.argv[3]), int(sys.argv[4])
    cfg = candidates(MODEL)[i]
    tr, va = fold_rows(meta, c)
    t0 = time.time()
    m = make(MODEL, cfg).fit(X[tr], y[tr], 0)
    err = np.abs(m.predict(X[va]) - y[va])
    write(f"repro_{MODEL}_c{i:02d}_f{c:02d}", {"model": MODEL, "index": i, "fold": c, "sum_abs": float(err.sum()),
          "n": len(va), "mae": float(err.mean()), "n_train": len(tr), "fit_s": time.time() - t0, "config": cfg})

elif cmd == "shapley":
    import torch
    from ei.explain.shapley import grouped_shapley
    from ei.models.ladder import make
    K, passes = int(sys.argv[3]), int(sys.argv[4])
    cap = int(sys.argv[5]) if len(sys.argv) > 5 else None
    cfg = SEL[MODEL]["config"]
    P, B, draws = d["P"], d["B"], d["draws"]
    tr = np.flatnonzero(((meta.K + 24) <= REFIT[-1] * 24).to_numpy())
    mod = make(MODEL, cfg)
    t0 = time.time()
    fit = {"n_train_v11": len(tr)}
    if cap is None:
        mod.fit(X[tr], y[tr], 0)
        fit.update(mode="full", fit_s=time.time() - t0, steps=int(getattr(mod, "steps", -1)))
    else:  # same loop as ei.models.deep4.DeepX.fit, stopped after `cap` steps (CPU device)
        torch.manual_seed(0); rng = np.random.default_rng(0)
        batch, lr = cfg.get("batch", mod.BATCH), cfg.get("lr", mod.LR)
        from ei.models.deep import DEVICE
        from ei.models.deep4 import NormX
        mod.net = NormX(mod._net()).to(DEVICE)
        xs = torch.tensor(X[tr], dtype=torch.float32, device=DEVICE)
        ys = torch.tensor(y[tr], dtype=torch.float32, device=DEVICE)
        nb = math.ceil(len(tr) / batch)
        epochs = max(cfg.get("epochs", mod.EPOCHS), math.ceil(mod.MIN_STEPS / nb))
        opt = torch.optim.AdamW(mod.net.parameters(), lr=lr, weight_decay=cfg.get("weight_decay", mod.WD))
        mod.net.train(); perm = torch.tensor(rng.permutation(len(tr)), device=DEVICE); s = 0; t_step0 = None
        while s < cap:
            i = perm[(s % nb) * batch:((s % nb) + 1) * batch]
            loss = (mod.net(xs[i]) - ys[i]).abs().mean()
            opt.zero_grad(); loss.backward(); opt.step(); s += 1
            if s == 20:
                t_step0 = time.time()  # exclude warm-up steps from the per-step rate
        mod.net.eval()
        sps = (time.time() - t_step0) / (cap - 20)
        fit.update(mode=f"capped_{cap}_steps", capped_s=time.time() - t0, s_per_step=sps, full_steps=epochs * nb,
                   projected_full_fit_s=sps * epochs * nb, batch=batch)
    log(f"{MODEL} fit {fit}")
    rows = []
    for k in range(passes):
        t1 = time.time()
        for j, p in enumerate(P):
            grouped_shapley(mod.predict, X[p], X[B][draws[j][:K]], mod.groups)
        rows.append(time.time() - t1)
        log(f"{MODEL} K={K} pass {k}: {rows[-1]:.1f}s")
    res = {"model": MODEL, "K": K, "n_probes": len(P), "seconds_200_probes": rows, "fit": fit, "config": cfg}
    if MODEL == "tft":
        # One fixed batch: the Z matrices of the first 4 probes (4 x 2^10 coalitions x K rows).
        from ei.explain.shapley import coalition_masks
        M = coalition_masks(list(mod.groups))
        Z = np.concatenate([np.where(M[:, None, :], X[p][None, None, :], X[B][draws[j][:K]][None]).reshape(-1, X.shape[1])
                            for j, p in enumerate(P[:4])])
        chunks = {}
        for ch in (2048, 8192, 16384, 32768):
            mod.predict(Z[:ch], chunk=ch)  # warm-up
            t1 = time.time(); mod.predict(Z, chunk=ch); chunks[ch] = (time.time() - t1) / len(Z) * 1e6
            log(f"tft chunk {ch}: {chunks[ch]:.1f} us/row")
        best = min(chunks, key=chunks.get)
        threads = {}
        for th in (1, 2, 4, 8):
            torch.set_num_threads(th)
            t1 = time.time(); mod.predict(Z[:16384], chunk=best); threads[th] = (time.time() - t1) / 16384 * 1e6
            log(f"tft threads {th} (chunk {best}): {threads[th]:.1f} us/row")
        torch.set_num_threads(os.cpu_count())
        res.update(chunk_rows=len(Z), us_per_row_by_chunk=chunks, us_per_row_by_threads_at_best_chunk=threads,
                   best_chunk=best)
    write(f"shapley_{MODEL}_K{K}", res)
