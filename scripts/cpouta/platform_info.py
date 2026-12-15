"""Record platform, CPU and library versions (written atomically to results/summary/cpouta/platform_<host>.json)."""
import json, os, platform, socket, subprocess, sys
from importlib.metadata import version
from pathlib import Path

lscpu = subprocess.run(["lscpu"], capture_output=True, text=True).stdout if sys.platform == "linux" else ""
cpu = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in lscpu.splitlines() if ":" in l)}
import torch
info = {
    "host": socket.gethostname(), "platform": platform.platform(), "python": sys.version.split()[0],
    "cpu_model": cpu.get("Model name", platform.processor()), "cpus": os.cpu_count(),
    "cpu_flags_avx512": "avx512f" in cpu.get("Flags", ""), "flavor": os.environ.get("EI_FLAVOR", ""),
    "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
    "torch_threads": torch.get_num_threads(), "torch_cuda": torch.cuda.is_available(),
    "libs": {p: version(p) for p in ["numpy", "pandas", "scikit-learn", "scipy", "lightgbm", "torch",
                                       "neuralforecast", "interpret", "pyarrow"]},
}
out = Path("results/summary/cpouta"); out.mkdir(parents=True, exist_ok=True)
f = out / f"platform_{info['host']}.json"; tmp = f.with_suffix(".tmp")
tmp.write_text(json.dumps(info, indent=1)); os.replace(tmp, f)
print(json.dumps(info, indent=1))
