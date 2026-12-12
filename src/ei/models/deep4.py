"""Torch rungs of design v4.1 §5 (IMP-19): DLinear, PatchTST (pilot classes, unchanged), N-BEATS-interpretable, TFT and
iTransformer, each as its native neuralforecast backbone plus a direct scalar head, trained with L1 loss in pp.

Common rules (§5.2): per-sample instance normalisation of the history by the sample's own hourly-p95 history (RevIN
without affine; both history channels use the p95 location and scale, as in the pilots); calendar and static values are
passed unnormalised but rescaled to [0, 1]; AdamW; at least 1,500 optimiser steps; MPS; output clipped to [0, 100] %.

- nbeats (rung 4, G1–G8): neuralforecast NBEATS with interpretable stacks (trend, seasonality) on the hourly-p95
  history (N-BEATS is univariate; the hourly-mean channel is not used), native forecast over 24 hourly steps, then a
  linear scalar head (24 -> 1). With h = 1 the seasonality basis has no parameters, hence the 24-step latent path.
- tft (rung 4, G1–G10): neuralforecast TFT with h = 1; target = hourly p95, historical exogenous = hourly mean,
  future exogenous = hour of day and weekday along the 169 positions (derived from the origin's calendar values),
  static exogenous = core and memory bucket codes. The h = 1 output is the scalar.
- itransformer (rung 5, G1–G10): neuralforecast iTransformer (use_norm off; our normalisation instead) over 6 variate
  tokens of length 168: hourly mean, hourly p95, hour-of-day series, weekday series, core code, memory code (constant
  series). The h = 1 output of the hourly-p95 token is the scalar.
Candidate 0 (default) = library architecture defaults + the pilot training defaults (lr 1e-3, batch 256, 15 epochs,
weight decay 0.01).
"""
from __future__ import annotations

import math

import numpy as np
import torch
from torch import nn

from ei.explain.shapley import CONTEXT_H
from ei.models.deep import DEVICE, SCALE_EPS, Deep

L = CONTEXT_H


def _norm_stats(hist):  # hist (B, 2, L) in CPU %
    p95 = hist[:, 1]
    return p95.mean(-1, keepdim=True), p95.std(-1, keepdim=True) + SCALE_EPS


def _calendar_series(ex, n):
    """ex (B, 4) raw [hour, weekday, core code, memory code]; returns hour and weekday at positions 0..n-1, where
    position i is hour K - 168 + i (i = 168 is the origin). 168 h = 7 whole days, so hour_i = (hour0 + i) mod 24 and
    weekday_i = (weekday0 + floor((hour0 + i) / 24) - 7) mod 7."""
    i = torch.arange(n, device=ex.device, dtype=ex.dtype)[None, :]
    h0, d0 = ex[:, :1], ex[:, 1:2]
    hr = torch.remainder(h0 + i, 24.0)
    dw = torch.remainder(d0 + torch.floor((h0 + i) / 24.0) - 7.0, 7.0)
    return hr / 23.0, dw / 6.0


class NBEATSScalar(nn.Module):
    def __init__(self, n_blocks=1, width=512, n_harmonics=2, n_basis=2, h_latent=24):
        super().__init__()
        from neuralforecast.models import NBEATS
        self.nb = NBEATS(h=h_latent, input_size=L, stack_types=["trend", "seasonality"], n_blocks=[n_blocks, n_blocks],
                         mlp_units=3 * [[width, width]], n_harmonics=n_harmonics, n_basis=n_basis)
        self.head = nn.Linear(h_latent, 1)

    def forward(self, hist_n, ex):
        y = hist_n[:, 1].unsqueeze(-1)  # (B, L, 1)
        f = self.nb({"insample_y": y, "insample_mask": torch.ones_like(y)})  # (B, h, 1)
        return self.head(f.squeeze(-1)).squeeze(-1)


class TFTScalar(nn.Module):
    def __init__(self, hidden=128, n_head=4, dropout=0.1):
        super().__init__()
        from neuralforecast.models import TFT
        self.t = TFT(h=1, input_size=L, hist_exog_list=["mean"], futr_exog_list=["hour", "weekday"],
                     stat_exog_list=["core", "mem"], hidden_size=hidden, n_head=n_head, dropout=dropout)

    def forward(self, hist_n, ex):
        hr, dw = _calendar_series(ex, L + 1)
        b = {"insample_y": hist_n[:, 1].unsqueeze(-1), "hist_exog": hist_n[:, 0].unsqueeze(-1),
             "futr_exog": torch.stack([hr, dw], -1), "stat_exog": ex[:, 2:4] / 5.0}
        return self.t(b)[:, 0, 0]


class ITransformerScalar(nn.Module):
    def __init__(self, hidden=512, n_heads=8, e_layers=2, d_ff=2048, dropout=0.1):
        super().__init__()
        from neuralforecast.models import iTransformer
        self.it = iTransformer(h=1, input_size=L, n_series=6, hidden_size=hidden, n_heads=n_heads, e_layers=e_layers,
                               d_ff=d_ff, dropout=dropout, use_norm=False)

    def forward(self, hist_n, ex):
        hr, dw = _calendar_series(ex, L)
        cst = (ex[:, 2:4] / 5.0)[:, None, :].expand(-1, L, -1)
        z = torch.cat([hist_n.permute(0, 2, 1), hr[..., None], dw[..., None], cst], -1)  # (B, L, 6)
        return self.it.forecast(z)[:, 0, 1]


class NormX(nn.Module):
    """Instance normalisation of the history (as ei.models.deep.InstanceNorm); exogenous values pass through."""

    def __init__(self, net):
        super().__init__()
        self.net = net

    def forward(self, x):  # x (B, 340) raw
        hist = x[:, : 2 * L].reshape(-1, 2, L)
        loc, scale = _norm_stats(hist)
        out = self.net((hist - loc[:, None]) / scale[:, None], x[:, 2 * L:])
        return loc.squeeze(-1) + scale.squeeze(-1) * out


class DeepX(Deep):
    """Training loop of ei.models.deep.Deep (AdamW, L1 in pp, max(epochs, 1,500 steps)) on the full raw vector."""
    groups_by_kind = {"nbeats": tuple(range(8)), "tft": tuple(range(10)), "itransformer": tuple(range(10))}

    def __init__(self, kind, cfg=None):
        super().__init__(kind, cfg)
        self.groups = self.groups_by_kind[kind]

    def _net(self):
        c = self.cfg
        if self.kind == "nbeats":
            return NBEATSScalar(n_blocks=c.get("n_blocks", 1), width=c.get("width", 512),
                                n_harmonics=c.get("n_harmonics", 2), n_basis=c.get("n_basis", 2))
        if self.kind == "tft":
            return TFTScalar(hidden=c.get("hidden", 128), n_head=c.get("n_head", 4), dropout=c.get("dropout", 0.1))
        h = c.get("hidden", 512)
        return ITransformerScalar(hidden=h, n_heads=c.get("heads", 8), e_layers=c.get("e_layers", 2),
                                  d_ff=c.get("ff_mult", 4) * h, dropout=c.get("dropout", 0.1))

    def fit(self, X, y, seed: int):
        torch.manual_seed(seed)
        rng = np.random.default_rng(seed)
        c = self.cfg
        batch, lr = c.get("batch", self.BATCH), c.get("lr", self.LR)
        self.net = NormX(self._net()).to(DEVICE)
        xs = torch.tensor(X, dtype=torch.float32, device=DEVICE)
        ys = torch.tensor(y, dtype=torch.float32, device=DEVICE)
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
                if DEVICE == "mps":  # bound the queued-command memory (TFT reached 28 GiB per epoch otherwise; IMP-20)
                    torch.mps.synchronize()
        self.net.eval()
        self.steps = epochs * nb
        return self

    PRED_CHUNK = {"tft": 2048}  # TFT attention over 169 steps: 16,384-row chunks need several GiB on MPS (IMP-20)

    @torch.no_grad()
    def predict(self, Z, chunk: int | None = None):
        chunk = chunk or self.PRED_CHUNK.get(self.kind, 16384)
        out = [self.net(torch.tensor(Z[i:i + chunk], dtype=torch.float32, device=DEVICE)).float().cpu().numpy()
               for i in range(0, len(Z), chunk)]
        return np.clip(np.concatenate(out).astype(np.float64), 0.0, 100.0)


def make_deep(name, cfg=None):
    m = DeepX(name, cfg) if name in DeepX.groups_by_kind else Deep(name, cfg)
    m.deterministic = False
    return m
