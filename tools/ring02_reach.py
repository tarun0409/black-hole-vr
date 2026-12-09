"""RING-01/02: how far from the critical curve third-order disk images reach, per observer radius (float64).

For a radially falling observer at radius r and every orbital plane psi, the escaping-side launch angles at which
the third disk-plane crossing lands on the disk's inner (6 r_g) and outer (18 r_g) edges are found with the
closed-form orbits of tools/ring02_orbit.py; the reach is the largest alpha_c - alpha over psi. The graded
second pass (shaders/lens_disk.glsl, LENS_DISK_GRADED) flags samples whose footprint overlaps that band; the table
is stored in cosmic_engine/data/ring_graded.json and interpolated in log r (cosmic_engine/lens.py graded_reach).
Run from the project venv: python tools/ring02_reach.py
"""
import json
from pathlib import Path

import numpy as np

import ring02_orbit as orb

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "cosmic_engine/data/ring_graded.json"


def reach(r, crossing=3, psis=96):
    normal = orb.disk_normal()
    ac = orb.critical_alpha(r)
    deltas = np.geomspace(1e-12, 0.6, 3000)
    best = 0.0
    for psi in np.linspace(0, 2 * np.pi, psis, endpoint=False):
        alphas = ac - deltas
        o = orb.Orbits(r, alphas, ac)
        phi = orb.first_crossing(np.full(alphas.shape, psi), normal) + (crossing - 1) * np.pi
        u = o.u_at(phi)
        valid = (phi < o.phi_end) & (o.kind <= 1) & (u > 0)
        rk = np.where(valid, 1.0 / np.where(u > 0, u, 1.0), np.inf)
        on = (rk >= 6.0) & (rk <= 18.0)
        if on.any():
            best = max(best, float(deltas[on].max()))
    return best


def main():
    radii = np.geomspace(0.75, 60.0, 40)
    table = [[float(r), reach(r)] for r in radii]
    for r, d in table[::4]:
        print(f"r = {r:7.3f}  reach {d:.3e} rad = {d / (np.pi / 3840):.2f} px at the 8K pitch", flush=True)
    DATA.write_text(json.dumps({"note": "RING-01/02 tools/ring02_reach.py: largest alpha_c - alpha (rad) at which the third "
                                        "disk-plane crossing lands on the 6-18 r_g disk, falling observer, all orbital planes",
                                "crossing": 3, "reach": table}, indent=1))


if __name__ == "__main__":
    main()
