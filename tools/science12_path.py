"""SCIENCE-01/12 path diagnostic: electron-scattering depth integrated along polar angle at fixed spherical radius r, from the midplane to
the rotation axis, through a profile table (anchored blending, tools/science12_interp.blend): cylindrical radius R = r sin(theta), height
z = r cos(theta), path element r dtheta, dtau = tau0(R) k(R, z/H(R)) / H(R) dl. No gas inside R = 6 r_g or beyond 200 r_g. Also the polar
angle (from the midplane) where the path depth reaches 1, and the vertical one-sided tau0(r) for comparison.

This is a geometry diagnostic for comparing with polar-path optical depths published from global simulations (e.g. Jiang et al. 2019, Fig. 6:
Rosseland kappa_R Sigma/2 midplane-to-axis, absorption included). It is not a calibration: opacity, domain (gas inside the ISCO) and the
simulations' own column differ.
Usage: python tools/science12_path.py OUT.json NAME=MODEL.dat:MODEL.vprof [...]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_structure as ST  # noqa: E402
import science12_interp as I  # noqa: E402

RADII = (6.5, 8.0, 10.0, 14.0, 20.0, 30.0, 40.0)


def path(rows, t, r, n=20000):
    th = np.concatenate([[0.0], np.geomspace(1e-7, math.pi / 2, n)])           # angle from the midplane
    R, z = r * np.cos(th), r * np.sin(th)
    dens = np.zeros_like(th)
    ok = (R >= rows[0, 0]) & (R <= 200.0)
    for i in np.flatnonzero(ok):
        Hr = float(np.interp(R[i], rows[:, 0], rows[:, 1]))
        g, k, info = I.blend(rows, t, float(R[i]), np.array([z[i] / Hr]), "anchored")
        dens[i] = info["tau0"] * k[0] / (info["H"])                            # per r_g
    tau = np.concatenate([[0.0], np.cumsum(0.5 * (dens[1:] + dens[:-1]) * np.diff(th) * r)])
    total = float(tau[-1])
    # angle of tau = 1 counted from the axis down: total - tau(theta) = 1
    from_axis = total - tau
    ang = None
    if total > 1:
        i = int(np.flatnonzero(from_axis >= 1)[-1])
        ang = float(th[i] + (from_axis[i] - 1) / max(from_axis[i] - from_axis[i + 1], 1e-300) * (th[i + 1] - th[i]))
    return total, ang


def main(out, cases):
    res = {}
    for c in cases:
        name, rest = c.split("=", 1)
        dat, vprof = rest.split(":")
        rows = ST.read_model(dat)[1]
        t = ST.read_table(vprof)
        ent = {}
        for r in RADII:
            tot, ang = path(rows, t, r)
            j = int(np.argmin(np.abs(rows[:, 0] - r)))
            ent[f"{r:g}"] = {"path_tau_midplane_to_axis": tot, "vertical_tau0": float(np.interp(r, rows[:, 0], rows[:, 2])),
                             "tau1_angle_deg": None if ang is None else math.degrees(ang),
                             "tau1_z_over_r": None if ang is None else math.tan(ang), "face_over_r": float(np.interp(r, rows[:, 0], rows[:, 3]) / r)}
        res[name] = ent
        print(name, " ".join("%g:%.3g/%.3g(%s)" % (float(k), v["path_tau_midplane_to_axis"], v["vertical_tau0"],
                                                 ("%.2f deg" % v["tau1_angle_deg"]) if v["tau1_angle_deg"] else "-") for k, v in ent.items()), flush=True)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
