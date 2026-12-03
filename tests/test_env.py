import os
import sys


def test_python_on_ssd():
    assert sys.prefix.startswith("/Volumes/SAMSUNG/explanation-instability/"), sys.prefix


def test_caches_on_ssd():
    for var in ("HF_HOME", "TORCH_HOME", "UV_CACHE_DIR", "PIP_CACHE_DIR", "TMPDIR"):
        assert os.environ.get(var, "").startswith("/Volumes/SAMSUNG/"), var


def test_core_imports_and_mps():
    import interpret, lightgbm, shap, captum, river, sklearn, statsmodels  # noqa: F401
    import torch

    assert torch.backends.mps.is_available()
    x = torch.ones(4, device="mps")
    assert float((x * 2).sum().cpu()) == 8.0
