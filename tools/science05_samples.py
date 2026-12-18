"""SCIENCE-01/05: independent ray samples for review (CPU). For 300 random directions at each of five observer radii, every quantity needed to
reconstruct a hit by hand, for the thin plane and the 4H slab (C200): launch direction (observer frame, +z outward radial), E, L, b, the hit's orbit
angle, r, rho, z, kind, image label, u' there, p^r, p_theta, L_z, Omega, u^t, the outward unit normal's covariant (r, theta) components, g, mu and
the PG delay. Conventions as tools/science05_surface.py. Run: python tools/science05_samples.py -> renders/refinements/SCIENCE-01/05/samples.csv"""
import csv
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science05_surface as SF  # noqa: E402


def main():
    rng = np.random.default_rng(2026)
    rows = []
    for R in (150.0, 30.0, 5.0, 2.0, 0.750363429512):
        d = rng.normal(size=(300, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        tr = SF.trace(R, d, [("C200", 0.0), ("C200", 4.0)])
        for si, (e, k) in enumerate(tr["surfaces"]):
            em = SF.emission(R, tr, si)
            r, rho, st = em["r"], em["rho"], em["rho"] / em["r"]
            cz = em["z"] / r
            s = np.where(em["kind"] == -1, -1.0, 1.0)
            dF_r = s * cz - k * SF.dH(rho) * st
            dF_t = -s * r * st - k * SF.dH(rho) * r * cz
            N = np.sqrt((1 - 2 / r) * dF_r ** 2 + dF_t ** 2 / r ** 2)
            for i in np.nonzero(tr["entries"][si] > 0)[0]:
                rows.append({"R": R, "surface": f"{e} k={k:g}", "dx": d[i, 0], "dy": d[i, 1], "dz": d[i, 2], "E": tr["E"][i], "L": tr["L"][i],
                             "b": tr["L"][i] / tr["E"][i], "phi_hit": tr["phi"][si, 0, i], "r": r[i], "rho": rho[i], "z": em["z"][i], "kind": int(em["kind"][i]),
                             "image": int(tr["crossings"][si, 0, i]), "du_dphi": tr["w"][si, 0, i], "p_r_up": em["pr"][i], "p_theta": em["p_theta"][i], "L_z": em["Lz"][i],
                             "Omega": rho[i] ** -1.5, "u_t_up": em["ut"][i], "n_r": dF_r[i] / N[i], "n_theta": dF_t[i] / N[i], "g": em["g"][i], "mu": em["mu"][i],
                             "delay_M": em["delay"][i]})
    out = SF.OUT / "samples.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for row in rows:
            w.writerow({k: (f"{v:.15g}" if isinstance(v, float) else v) for k, v in row.items()})
    print(out, len(rows))


if __name__ == "__main__":
    main()
