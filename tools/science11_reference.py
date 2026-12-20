"""SCIENCE-01/11 independent single-ray reference: tools/science10_reference.py (unchanged) with the aligned row blending of the /11 tracer
(atm11 vblend=1), written independently in NumPy.

Between model rows j and j+1 each row's shape is evaluated at a fixed offset from its own depth-one height, s_j = s - face(r)/H(r) + face_j/H_j
(face, H linear in r), and tau0 g and tau0 k are blended linearly, then divided by the interpolated tau0. Rows without a face blend at fixed s.
Use: aligned(vt, MODEL.dat) returns a table dict that tools/science10_reference.ray accepts as vt (install() routes its shapes() here).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_reference as R10  # noqa: E402
import science10_structure as ST  # noqa: E402

_plain = R10.shapes


def aligned(vt, model_dat):
    rows = ST.read_model(model_dat)[1]
    if not np.allclose(rows[:, 0], vt["r"], rtol=1e-12):
        raise ValueError("table and model rows differ")
    return dict(vt, align=True, H=rows[:, 1], tau0=rows[:, 2], face=rows[:, 3])


def _row(arr, j, s, dx):
    xi = s / dx
    i = np.clip(np.floor(xi).astype(int), 0, arr.shape[1] - 2)
    t = np.clip(xi - i, 0, 1)
    beyond = xi >= arr.shape[1] - 1
    return np.where(beyond, 0.0, np.exp(arr[j, i] + t * (arr[j, i + 1] - arr[j, i])))


def shapes(vt, ro, s):
    if not vt.get("align"):
        return _plain(vt, ro, s)
    rr = vt["r"]
    j = np.clip(np.searchsorted(rr, ro) - 1, 0, rr.size - 2)
    f = (ro - rr[j]) / (rr[j + 1] - rr[j])
    H, t0, fc = vt["H"], vt["tau0"], vt["face"]
    Hr = H[j] + f * (H[j + 1] - H[j])
    t0r = t0[j] + f * (t0[j + 1] - t0[j])
    off = (fc[j] + f * (fc[j + 1] - fc[j])) / Hr
    both = (fc[j] > 0) & (fc[j + 1] > 0)
    s0 = np.where(both, np.maximum(0.0, s - off + fc[j] / H[j]), s)
    s1 = np.where(both, np.maximum(0.0, s - off + fc[j + 1] / H[j + 1]), s)
    out = []
    for arr in (vt["lg"], vt["lk"]):
        a0, a1 = _row(arr, j, s0, vt["dx"]), _row(arr, j + 1, s1, vt["dx"])
        al = ((1 - f) * t0[j] * a0 + f * t0[j + 1] * a1) / t0r
        pl = a0 + f * (a1 - a0)
        out.append(np.where(both, al, pl))
    return out


def install():
    R10.shapes = shapes
