"""JOURNEY-01/01 section 13: the bounded D5 material's physical assumptions at larger radii (scenario B, alpha = 0.1).

The accepted bound q = m^p / (1 + m^p / X) with X = 10 was motivated by the one-zone thickness: in the radiation-pressure disk
at 14-18 r_g, H/r reaches 0.1 at about 10 times the mean flux. Here, with the same one-zone model (light02_scenario.vertical),
per radius: the mean-flux H (r_g) and H/r, the flux multiple X(r) at which H/r would reach 0.1 (bisection on the flux), the
pressure regime, and the timescales against the procedural material: orbital period, thermal time 1/(alpha Omega), and the
morphology's filament scale (scale r/10 r_g times its parameters, flow_morphology_indexed.glsl) against H.
Output: renders/refinements/JOURNEY-01/01/disk/material.json. Run from the project venv: python tools/journey01_material.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light02_scenario as LS  # noqa: E402
import journey01_disk as JD  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/01/disk"
RADII = (10.0, 14.0, 18.0, 30.0, 60.0, 100.0, 200.0, 400.0)


def h_over_r(r, flux):
    v = LS.vertical(JD.M, r, flux)
    return (v[-1]["H_over_r"], v[-1]["rad_over_gas"]) if v else (None, None)


def multiple_for(r, flux, target=0.1):
    lo, hi = 1.0, 1e5
    if (h_over_r(r, flux * hi)[0] or 0) < target:
        return None
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        if (h_over_r(r, flux * mid)[0] or 0) < target:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def main():
    sc = JD.scenario()
    rows = {}
    for r in RADII:
        flux = float(LS.pt_closed(np.array([r]))[0] * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2)
        hr, prg = h_over_r(r, flux)
        rows[str(r)] = {"mean_flux_W_m2": flux, "H_over_r": hr, "H_rg": hr * r if hr else None, "rad_over_gas": prg,
                        "flux_multiple_for_H_over_r_0p1": multiple_for(r, flux),
                        "filament_scale_rg": r / 10.0, "filament_scale_over_H": (r / 10.0) / (hr * r) if hr else None}
        print(r, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[str(r)].items()}, flush=True)
    (OUT / "material.json").write_bytes(json.dumps(rows, indent=1).encode())


if __name__ == "__main__":
    main()
