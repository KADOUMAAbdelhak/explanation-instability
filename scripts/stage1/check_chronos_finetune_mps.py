"""§14.8: 5-step Chronos-2 fine-tune on MPS (synthetic series) to confirm training runs on MPS. Not a timing."""
import os, time, torch, numpy as np
from chronos import Chronos2Pipeline
p = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="mps")
rng = np.random.default_rng(0)
xs = [np.sin(np.arange(2304) / 288 * 2 * np.pi + rng.uniform(0, 6)) * 20 + 40 + rng.normal(0, 2, 2304) for _ in range(32)]
t = time.time()
ft = p.fit(xs, prediction_length=288, num_steps=5, batch_size=8, context_length=2016,
           output_dir=os.path.join(os.environ["EI_ARTIFACTS"], "stage1_checks/chronos_ft"), report_to="none")
print("fit ok on", next(ft.model.parameters()).device, f"{time.time()-t:.1f}s for 5 steps (bs 8) — smoke test only")
