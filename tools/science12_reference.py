"""SCIENCE-01/12 independent single-ray reference: tools/science10_reference.py (unchanged) with the anchored row blending of the /12 tracer
(atm12 vblend=2), written independently in NumPy (vectorised over samples).

Between rows j and j+1 at radius r: F = face(r)/H(r), f_q = face_q/H_q; for s < F, s_q = s + (f_q - F) phi(s/F) with phi(u) = 3u^2 - 2u^3, or
s_q = s f_q/F where f_q < F/3; above the face s_q = s - F + f_q. k_q is multiplied by ds_q/ds; tau0 g and tau0 k are blended with the row
weights and divided by the interpolated tau0. Rows without a face use s_q = s and the /10 fixed blending.
Use: anchored(vt, MODEL.dat) returns a table dict accepted by tools/science10_reference.ray as vt; install() routes its shapes() here (and
keeps tools/science11_reference's aligned mode for tables marked align).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_reference as R10  # noqa: E402
import science10_structure as ST  # noqa: E402
import science11_reference as R11  # noqa: E402


def anchored(vt, model_dat):
    rows = ST.read_model(model_dat)[1]
    if not np.allclose(rows[:, 0], vt["r"], rtol=1e-12):
        raise ValueError("table and model rows differ")
    return dict(vt, anchor=True, H=rows[:, 1], tau0=rows[:, 2], face=rows[:, 3])


def _map(s, F, fq):
    u = np.where(F > 0, s / np.where(F > 0, F, 1.0), 2.0)
    below = u < 1
    smooth = fq >= F / 3
    phi = u * u * (3 - 2 * u)
    dphi = 6 * u * (1 - u)
    sq = np.where(below, np.where(smooth, s + (fq - F) * phi, s * fq / np.where(F > 0, F, 1.0)), s - F + fq)
    dq = np.where(below, np.where(smooth, 1 + (fq - F) * dphi / np.where(F > 0, F, 1.0), fq / np.where(F > 0, F, 1.0)), 1.0)
    return sq, dq


def shapes(vt, ro, s):
    if not vt.get("anchor"):
        return R11.shapes(vt, ro, s)
    rr = vt["r"]
    j = np.clip(np.searchsorted(rr, ro) - 1, 0, rr.size - 2)
    w = (ro - rr[j]) / (rr[j + 1] - rr[j])
    H, t0, fc = vt["H"], vt["tau0"], vt["face"]
    Hr = H[j] + w * (H[j + 1] - H[j])
    t0r = t0[j] + w * (t0[j + 1] - t0[j])
    F = (fc[j] + w * (fc[j + 1] - fc[j])) / Hr
    both = (fc[j] > 0) & (fc[j + 1] > 0)
    s0, d0 = _map(s, F, fc[j] / H[j])
    s1, d1 = _map(s, F, fc[j + 1] / H[j + 1])
    s0, d0 = np.where(both, s0, s), np.where(both, d0, 1.0)
    s1, d1 = np.where(both, s1, s), np.where(both, d1, 1.0)
    out = []
    for arr, deriv in ((vt["lg"], False), (vt["lk"], True)):
        a0, a1 = R11._row(arr, j, np.maximum(s0, 0), vt["dx"]), R11._row(arr, j + 1, np.maximum(s1, 0), vt["dx"])
        if deriv:
            a0, a1 = a0 * d0, a1 * d1
        an = ((1 - w) * t0[j] * a0 + w * t0[j + 1] * a1) / t0r
        out.append(np.where(both, an, a0 + w * (a1 - a0)))
    return out


def install():
    R10.shapes = shapes
