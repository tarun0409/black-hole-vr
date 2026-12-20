"""SCIENCE-01/11 table checks.

  esurface OUT.json NAME[@aligned]=MODEL.dat:MODEL.vprof [...]   (@aligned: the atm11 vblend=1 blending)
      tau_es evaluated on the E surface the tracer actually uses between model rows: H, tau0 and the face linear in r, the shapes blended
      linearly at fixed x = z/H, log-linear in x within a row (tools/science10/atmosphere10.cpp Model::at, Model::vshape, VTable::row).
      Reports per radial range the extreme ln tau_es on 40,000 radii in 6-200 r_g, and the same at the rows themselves.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_structure as ST  # noqa: E402

RANGES = ((6, 8), (8, 40), (40, 100), (100, 200))


def row_g(t, j, x):
    f = x / t["dx"]
    i = np.floor(f).astype(int)
    out = np.zeros_like(x)
    ok = (i >= 0) & (i < t["lg"].shape[1] - 1)
    ii, ff = i[ok], f[ok] - i[ok]
    lg = t["lg"][j[ok], ii] + ff * (t["lg"][j[ok], ii + 1] - t["lg"][j[ok], ii])
    out[ok] = np.exp(lg)
    return out


def tau_on_surface(dat, vprof, r, aligned=False):
    rows = ST.read_model(dat)[1]
    t = ST.read_table(vprof)
    R = rows[:, 0]
    j = np.clip(np.searchsorted(R, r, side="right") - 1, 0, len(R) - 2)
    f = (r - R[j]) / (R[j + 1] - R[j])
    H = rows[j, 1] + f * (rows[j + 1, 1] - rows[j, 1])
    tau0 = rows[j, 2] + f * (rows[j + 1, 2] - rows[j, 2])
    face = rows[j, 3] + f * (rows[j + 1, 3] - rows[j, 3])
    s = face / H
    if aligned:                                     # atm11 vblend=1: each row at its own offset from its face; blend tau0 g
        fa, fb = rows[j, 3] / rows[j, 1], rows[j + 1, 3] / rows[j + 1, 1]
        both = (rows[j, 3] > 0) & (rows[j + 1, 3] > 0)
        sa = np.where(both, np.full_like(s, 0) + fa, s)
        sb = np.where(both, np.full_like(s, 0) + fb, s)
        tau = np.where(both, (1 - f) * rows[j, 2] * row_g(t, j, sa) + f * rows[j + 1, 2] * row_g(t, j + 1, sb),
                       tau0 * (row_g(t, j, s) * (1 - f) + row_g(t, j + 1, s) * f))
        return tau, face / H
    g = row_g(t, j, s) * (1 - f) + row_g(t, j + 1, s) * f
    return tau0 * g, face / H


def esurface(out, specs):
    res = {}
    r = np.linspace(6.0005, 199.9995, 40000)
    for sp in specs:
        name, paths = sp.split("=", 1)
        dat, vprof = paths.split(":")
        tau, sH = tau_on_surface(dat, vprof, r, aligned=name.endswith("@aligned"))
        rows = ST.read_model(dat)[1]
        at_rows = rows[(rows[:, 0] > 6) & (rows[:, 0] < 200), 0]
        tr, _ = tau_on_surface(dat, vprof, at_rows, aligned=name.endswith("@aligned"))
        ent = {"at_rows_max_abs_ln_tau": float(np.max(np.abs(np.log(tr[tr > 0])))) if np.any(tr > 0) else None, "ranges": {}}
        for lo, hi in RANGES:
            m = (r >= lo) & (r < hi) & (sH > 0)
            if not m.any():
                continue
            lt = np.log(np.maximum(tau[m], 1e-300))
            k = int(np.argmax(np.abs(lt)))
            ent["ranges"][f"{lo}-{hi}"] = {"max_abs_ln_tau": float(np.abs(lt[k])), "at_r": float(r[m][k]), "tau_min": float(tau[m].min()),
                                           "tau_max": float(tau[m].max()), "median_abs_ln_tau": float(np.median(np.abs(lt)))}
        res[name] = ent
        print(name, json.dumps(ent["ranges"]), flush=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    if sys.argv[1] == "esurface":
        esurface(sys.argv[2], sys.argv[3:])
