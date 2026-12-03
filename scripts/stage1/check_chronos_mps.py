"""§14.8: Chronos-2 loads and predicts on MPS; report fine-tuning API presence."""
import inspect, time, torch, numpy as np
from chronos import Chronos2Pipeline
p = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="mps", torch_dtype=torch.float32)
print("device:", next(p.model.parameters()).device, "params:", sum(x.numel() for x in p.model.parameters()))
print("fit/finetune methods:", [m for m in dir(p) if "fit" in m.lower() or "tune" in m.lower() or "train" in m.lower()])
if hasattr(p, "fit"): print("fit signature:", inspect.signature(p.fit))
x = torch.tensor(np.sin(np.arange(2016) / 288 * 2 * np.pi) * 20 + 40, dtype=torch.float32)[None, None, :]
t = time.time(); out = p.predict(x, prediction_length=288); torch.mps.synchronize()
print("predict ok, out:", [o.shape for o in out][:1], f"{time.time()-t:.2f}s")
