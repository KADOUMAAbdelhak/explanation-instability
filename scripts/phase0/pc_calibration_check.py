"""Phase 0 positive-control calibration check (development VMs only): injection placement, beta = 0 baseline TV(v6, v7) for L*, group shares. Output: results/summary/phase0/pc_calibration_check.txt"""
import sys, json, numpy as np
sys.argv = ["x", "none"]
exec(open("scripts/phase0/positive_control.py").read().split('if __name__ == "__main__":')[0])
from ei.explain import stability as st
g = tuple(range(10))
print("REFIT v6, v7 =", REFIT[5], REFIT[6])
tr6, tr7 = train_rows(6), train_rows(7)
Kk = meta.K.to_numpy()
print("injected rows in v6 train:", int((Kk[tr6] >= SWITCH_K).sum()), " in v7 train:", int((Kk[tr7] >= SWITCH_K).sum()), "of", len(tr7))
print("probe K range:", Kk[P].min(), Kk[P].max(), " probes after switch:", int((Kk[P] >= SWITCH_K).sum()))
for beta in (1.0, 8.0):
    yi = injected_y(beta); on = Kk[tr7] >= SWITCH_K
    d = (yi - y)[tr7][on]
    print(f"beta {beta}: injected shift on v7 injected rows mean|d| {np.abs(d).mean():.2f} pp, sd {d.std():.2f}; target sd {y[tr7].std():.2f}")
# beta = 0 baseline
from ei.models.ladder import make
import time
t=time.time()
_, phi6, *_ = fit_and_explain("lasso", y, tr6, 0)
_, phi7, *_ = fit_and_explain("lasso", y, tr7, 0)
print(f"beta 0: TV(v6,v7) = {st.pair_metrics(phi6, phi7, g)['tv']:.4f}  ({time.time()-t:.0f}s)")
def share(phi):
    I = st.importance(phi); return I / I.sum()
print("G-shares beta0 v6:", np.round(share(phi6), 3)); print("G-shares beta0 v7:", np.round(share(phi7), 3))
for beta in BETAS:
    R = load_runs("lasso", beta)
    print(f"beta {beta}: v6 same as beta0 v6: {np.allclose(R['r1_s0_v6'], phi6)}; G3 share v6 {share(R['r1_s0_v6'])[2]:.3f} -> v7 {share(R['r1_s0_v7'])[2]:.3f}")
R = load_runs("lasso", 8.0); print("G-shares beta8 v7:", np.round(share(R['r1_s0_v7']), 3))
