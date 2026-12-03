"""§14.8: each deep model in neuralforecast trains 3 steps + predicts on MPS (synthetic hourly data)."""
import warnings, time, logging; warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
import numpy as np, pandas as pd, torch
from neuralforecast import NeuralForecast
import pytorch_lightning as pl
seen = []
class Dev(pl.Callback):
    def on_train_batch_start(self, tr, m, *a): seen.append(str(m.device))
    def on_predict_batch_start(self, tr, m, *a): seen.append("pred:" + str(m.device))
from neuralforecast.models import DLinear, PatchTST, NBEATS, TFT, iTransformer
rng = np.random.default_rng(0); n = 24 * 30
df = pd.concat([pd.DataFrame({"unique_id": f"v{i}", "ds": pd.date_range("2013-07-01", periods=n, freq="h"),
                              "y": 40 + 20*np.sin(np.arange(n)/24*2*np.pi) + rng.normal(0, 2, n)}) for i in range(4)])
kw = dict(h=24, input_size=168, max_steps=3, accelerator="mps", devices=1, enable_progress_bar=False, logger=False, enable_model_summary=False, callbacks=[Dev()])
models = {"DLinear": DLinear(**kw), "PatchTST": PatchTST(**kw),
          "NBEATS-interp": NBEATS(stack_types=["trend", "seasonality"], **kw),
          "TFT": TFT(**kw), "iTransformer": iTransformer(n_series=4, **kw)}
for name, m in models.items():
    try:
        seen.clear(); t = time.time(); nf = NeuralForecast(models=[m], freq="h"); nf.fit(df); out = nf.predict()
        print(f"{name:14s} OK  devices_seen={sorted(set(seen))}  {time.time()-t:.1f}s  rows={len(out)}")
    except Exception as e:
        print(f"{name:14s} FAIL {type(e).__name__}: {str(e)[:200]}")
