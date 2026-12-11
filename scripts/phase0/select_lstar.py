"""Design v4.1 §5.2: L* = the rung-1 model (lasso or l1q) with the lower tuning objective (§5.3). Exact tie -> lasso
(listed first in §5.1). Writes results/summary/phase0/l_star.json."""
import json, os
from pathlib import Path

OUT = Path("results/summary/phase0")
sel = json.loads((OUT / "tuning_selected.json").read_text())
obj = {m: sel[m]["objective_p95_mae"] for m in ("lasso", "l1q")}
lstar = min(obj, key=lambda m: (obj[m], ("lasso", "l1q").index(m)))
res = {"l_star": lstar, "objectives": obj, "config": sel[lstar]["config"], "index": sel[lstar]["index"]}
tmp = OUT / "l_star.tmp.json"; tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, OUT / "l_star.json")
print(json.dumps(res, indent=1))
