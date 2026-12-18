"""SCIENCE-01/05 section 6: where the steady GPU disk and the float64 thin reference agree, by region and by light (CPU; stored layers).

On fully covered pixels at least two pixels from any edge (as tools/science05_present.calibrate), the ratio GPU / (K reference) with K the
state's median: its 1st-99th percentiles beyond rho = 6.5 r_g, its median on the inner edge 6-6.5 r_g (where the Page-Thorne flux falls to zero),
the light-weighted mean |GPU - K reference| over all those pixels, and the inner edge's share of the disk light (solid-angle weights).
Run: python tools/science05_calibration.py -> renders/refinements/SCIENCE-01/05/present/calibration-by-region.json"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "renders/refinements/SCIENCE-01/05"
LUM = np.array([0.2126, 0.7152, 0.0722])
STATES = ("opening-300rg", "60rg", "30rg", "14rg", "8rg", "5rg", "3rg", "horizon", "1.25rg", "last")


def main():
    out = {}
    for s in STATES:
        g = np.load(B / f"layers/STEADY-{s}.npz")
        ref = np.load(B / f"pixels/{s}-2048.npz")
        disk = g["full"].astype(np.float64) - g["sky"].astype(np.float64)
        m = ref["k0_cover"] > 0.999
        e = m.copy()
        for ax in (0, 1):
            for sh in (1, 2, -1, -2):
                e &= np.roll(m, sh, ax)
        yc, yg = ref["k0_rgb"].astype(np.float64) @ LUM, disk @ LUM
        e &= (yc > 0) & (yg > 0)
        h, w = yc.shape
        c = np.broadcast_to(np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)[:, None], (h, w))
        K = float(np.median(yg[e] / yc[e]))
        rho = ref["k0_rho"]
        outer, inner = e & (rho > 6.5), e & (rho <= 6.5)
        ratio = np.where(e, yg / np.where(yc > 0, K * yc, 1.0), np.nan)
        light = K * yc * c
        out[s] = {"K": K, "beyond_6.5_p1_p99": [float(v) for v in np.percentile(ratio[outer], [1, 99])],
                  "inner_edge_median": float(np.median(ratio[inner])) if inner.any() else None,
                  "light_weighted_abs_disagreement": float((np.abs(yg - K * yc) * c)[e].sum() / light[e].sum()),
                  "inner_edge_share_of_light": float(light[inner].sum() / light[e].sum())}
        print(s, {k: (round(v, 5) if isinstance(v, float) else v) for k, v in out[s].items()}, flush=True)
    (B / "present/calibration-by-region.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
