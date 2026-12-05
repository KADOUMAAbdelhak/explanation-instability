"""DLinear and PatchTST pilot models with direct scalar heads (rungs 1b and 5). See pilot_models docstring."""
from __future__ import annotations

import math

import numpy as np
import torch
from neuralforecast.models.dlinear import SeriesDecomp
from neuralforecast.models.patchtst import TSTiEncoder
from torch import nn

from ei.explain.shapley import CONTEXT_H

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"


class DLinearScalar(nn.Module):
    def __init__(self, L=CONTEXT_H, c=2, kernel=25):
        super().__init__()
        self.decomp = SeriesDecomp(kernel)
        self.seasonal = nn.ModuleList([nn.Linear(L, 1) for _ in range(c)])
        self.trend = nn.ModuleList([nn.Linear(L, 1) for _ in range(c)])

    def forward(self, x):  # (B, c, L)
        out = 0
        for ch in range(x.shape[1]):
            res, trend = self.decomp(x[:, ch])
            out = out + self.seasonal[ch](res) + self.trend[ch](trend)
        return out.squeeze(-1)


class PatchTSTScalar(nn.Module):
    def __init__(self, L=CONTEXT_H, c=2, patch_len=16, stride=8, d=64, layers=3, heads=4, ffn=128, dropout=0.1):
        super().__init__()
        self.patch_len, self.stride = patch_len, stride
        n = (L - patch_len) // stride + 1
        self.enc = TSTiEncoder(c, patch_num=n, patch_len=patch_len, n_layers=layers, hidden_size=d, n_heads=heads,
                               linear_hidden_size=ffn, dropout=dropout, attn_dropout=0.0)
        self.head = nn.Sequential(nn.Flatten(1), nn.Dropout(dropout), nn.Linear(c * d * n, 1))

    def forward(self, x):  # (B, c, L)
        z = x.unfold(-1, self.patch_len, self.stride).permute(0, 1, 3, 2)  # (B, c, patch_len, n)
        return self.head(self.enc(z)).squeeze(-1)


def _to_seq(X: np.ndarray) -> torch.Tensor:
    return torch.tensor(X[:, : 2 * CONTEXT_H].reshape(-1, 2, CONTEXT_H), dtype=torch.float32)


SCALE_EPS = 1.0  # pp; keeps near-flat histories from blowing up


class InstanceNorm(nn.Module):
    """Per-sample normalisation (RevIN without affine parameters): both channels are centred and scaled by the
    sample's own hourly-p95 history (mean, sd + 1 pp); the backbone predicts in that scale; the output is mapped back,
    so the loss is L1 in CPU percentage points (AMD-5a)."""

    def __init__(self, net: nn.Module):
        super().__init__()
        self.net = net

    def forward(self, x):  # x in CPU %
        p95 = x[:, 1]
        loc = p95.mean(-1, keepdim=True)
        scale = p95.std(-1, keepdim=True) + SCALE_EPS
        out = self.net((x - loc[:, None]) / scale[:, None])
        return loc.squeeze(-1) + scale.squeeze(-1) * out


class Deep:
    """cfg (pilot 2, IMP-17) overrides the IMP-16 defaults: lr, weight_decay, batch, epochs; DLinear kernel; PatchTST
    patch, stride, d, layers, heads, dropout (FFN = 2d)."""
    groups = tuple(range(8))
    EPOCHS, MIN_STEPS, BATCH, LR, WD = 15, 1500, 256, 1e-3, 0.01  # WD = AdamW default (pilot 1)

    def __init__(self, kind: str, cfg: dict | None = None):
        self.name, self.kind, self.cfg = kind, kind, dict(cfg or {})

    def _net(self):
        c = self.cfg
        if self.kind == "dlinear":
            return DLinearScalar(kernel=c.get("kernel", 25))
        if not c:
            return PatchTSTScalar()
        d = c["d"]
        return PatchTSTScalar(patch_len=c["patch"], stride=c["stride"], d=d, layers=c["layers"], heads=c["heads"],
                              ffn=2 * d, dropout=c["dropout"])

    def fit(self, X, y, seed: int):
        torch.manual_seed(seed)
        rng = np.random.default_rng(seed)
        c = self.cfg
        batch, lr = c.get("batch", self.BATCH), c.get("lr", self.LR)
        self.net = InstanceNorm(self._net()).to(DEVICE)
        xs, ys = _to_seq(X).to(DEVICE), torch.tensor(y, dtype=torch.float32, device=DEVICE)
        nb = math.ceil(len(y) / batch)
        epochs = max(c.get("epochs", self.EPOCHS), math.ceil(self.MIN_STEPS / nb))
        opt = torch.optim.AdamW(self.net.parameters(), lr=lr, weight_decay=c.get("weight_decay", self.WD))
        self.net.train()
        for _ in range(epochs):
            perm = torch.tensor(rng.permutation(len(y)), device=DEVICE)
            for b in range(nb):
                i = perm[b * batch:(b + 1) * batch]
                loss = (self.net(xs[i]) - ys[i]).abs().mean()
                opt.zero_grad(); loss.backward(); opt.step()
        self.net.eval()
        self.steps = epochs * nb
        return self

    @torch.no_grad()
    def predict(self, Z, chunk: int = 32768):
        out = [self.net(_to_seq(Z[i:i + chunk]).to(DEVICE)).float().cpu().numpy() for i in range(0, len(Z), chunk)]
        return np.clip(np.concatenate(out).astype(np.float64), 0.0, 100.0)  # target domain (IMP-16)
