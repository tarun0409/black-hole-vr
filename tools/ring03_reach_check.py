"""RING-01/03 section 12: is the interpolated reach table conservative at every supported observer radius?

For 240 observer radii log-spaced over [0.75, 60] r_g (none of them the 40 table radii) and 192 orbital planes,
the true largest critical distance at which crossings 3-6 land on the 6-18 r_g disk (float64 closed form) is
compared with cosmic_engine.lens.graded_reach (the tabulated crossing-3 reach, interpolated in log r, +10%).
Reported: the smallest margin (graded_reach / true reach - 1) and where it occurs; crossings 4-6 lie inside
crossing 3's band by construction of the strong-deflection law, which is checked here too.
Run from the project venv: python tools/ring03_reach_check.py
"""
import json
import sys

import numpy as np

import ring02_orbit as orb
from ring02_patchref import OUT as REFS

sys.path.insert(0, str(REFS.parents[4]))
from cosmic_engine.lens import graded_reach  # noqa: E402

OUT = REFS.parents[1] / "03" / "reach"


def true_reach(r, crossing, psis=192):
    normal = orb.disk_normal()
    ac = orb.critical_alpha(r)
    deltas = np.geomspace(1e-12, 0.6, 2400)
    best = 0.0
    psi = np.linspace(0, 2 * np.pi, psis, endpoint=False)
    D, P = np.meshgrid(deltas, psi, indexing="ij")
    o = orb.Orbits(r, ac - D.ravel(), ac)
    phi = orb.first_crossing(P.ravel(), normal) + (crossing - 1) * np.pi
    u = o.u_at(phi)
    valid = (phi < o.phi_end) & (o.kind <= 1) & (u > 0)
    rk = np.where(valid, 1 / np.where(u > 0, u, 1), np.inf)
    on = ((rk >= 6) & (rk <= 18)).reshape(D.shape)
    if on.any():
        best = float(D[on].max())
    return best


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    radii = np.geomspace(0.75, 60.0, 240) * (1 + 0.003)
    radii = np.clip(radii, 0.75, 60.0)
    rows = []
    for r in radii:
        reach = {k: true_reach(r, k) for k in (3, 4, 5, 6)}
        g = graded_reach(r)
        rows.append(dict(r=float(r), graded_reach=g, **{f"true_{k}": v for k, v in reach.items()},
                         margin_3=g / reach[3] - 1 if reach[3] > 0 else None))
    margins = [x["margin_3"] for x in rows if x["margin_3"] is not None]
    worst = min(rows, key=lambda x: x["margin_3"] if x["margin_3"] is not None else 9)
    inside = all(max(x["true_4"], x["true_5"], x["true_6"]) <= x["true_3"] for x in rows)
    summary = dict(radii=len(rows), min_margin=min(margins), worst_radius=worst["r"], max_margin=max(margins),
                   higher_crossings_inside_crossing_3=inside)
    (OUT / "reach_check.json").write_text(json.dumps(dict(summary=summary, rows=rows), indent=1))
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
