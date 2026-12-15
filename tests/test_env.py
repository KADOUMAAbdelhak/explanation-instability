import os
import sys

# Mac (development): everything on the external SSD, MPS available.
# cPouta VM (Linux, CPU): everything under the VM user's home (scripts/cpouta/env_vm.sh), no MPS needed.
MAC = sys.platform == "darwin"
ROOT = "/Volumes/SAMSUNG/explanation-instability/" if MAC else os.path.expanduser("~") + "/"
CACHE_ROOT = "/Volumes/SAMSUNG/" if MAC else os.path.expanduser("~") + "/"


def test_python_on_ssd():
    assert sys.prefix.startswith(ROOT), sys.prefix


def test_caches_on_ssd():
    names = ("HF_HOME", "TORCH_HOME", "UV_CACHE_DIR", "PIP_CACHE_DIR", "TMPDIR") if MAC else \
            ("HF_HOME", "TORCH_HOME", "UV_CACHE_DIR", "TMPDIR")
    for var in names:
        assert os.environ.get(var, "").startswith(CACHE_ROOT), var


def test_core_imports_and_mps():
    import interpret  # noqa: F401
    import torch

    dev = "mps" if MAC else "cpu"
    if MAC:
        assert torch.backends.mps.is_available()
    x = torch.ones(4, device=dev)
    assert float((x * 2).sum().cpu()) == 8.0


def test_lightgbm_imports_and_fits():
    # Guards lightgbm's native runtime (libgomp on Linux was missing on a fresh cPouta Ubuntu image, 2026-12-15).
    # Run in a subprocess: on macOS lightgbm and torch must not share a process (segfault; see IMP notes).
    import subprocess

    code = ("import numpy as np, lightgbm as lgb; rng = np.random.default_rng(0); X = rng.normal(size=(200, 3)); "
            "m = lgb.LGBMRegressor(n_estimators=20, verbose=-1).fit(X, X[:, 0] * 2.0); "
            "assert np.isfinite(m.predict(X)).all(); print('ok')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr[-2000:]
