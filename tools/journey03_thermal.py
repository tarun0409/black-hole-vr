"""JOURNEY-01/03 section 7: observed temperatures of the working disk (200 r_g, domains blended at about 17, 51 and 153 r_g) against the
temperature range in which each domain's response nodes were validated (JOURNEY-01/02, section 7) (CPU, float64).

Material temperature scatter: a lognormal of 0.15 dex about the ring mean, over -3..3 sigma. Per observer radius: share of the disk's
solid angle and of its photopic light outside the range, and the brightest such sample relative to a 5,000 K surface.
Output: renders/refinements/JOURNEY-01/03/thermal/thermal.json. Run: python tools/journey03_thermal.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from journey01_reach import NORMAL  # noqa: E402
from journey02_retarded import sphere, trace  # noqa: E402
from journey02_tobs import photopic, t_eff_of  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/thermal"
#        radii        validated range, K   worst mixture luminance error inside it
DOMAINS = (("inner + D1", 6, 51, 3500, 60000, 0.011), ("D2", 51, 153, 2500, 60000, 0.015), ("D3", 153, 200, 1500, 60000, 0.03))
Z = np.linspace(-3, 3, 13)


def hot():
    """Mixture error of the adopted nodes above 60,000 K (the same evaluation as JOURNEY-01/02, continued to 400,000 K)."""
    import journey02_nodes as N
    from cosmic_engine.disk_domains import COOL_BASIS
    N.T = np.geomspace(60000, 400000, 40)
    N.EXACT = {k: np.stack([N.xyz(t * x ** 0.25).mean(0) for t in N.T]) for k, x in N.MIX.items()}
    out = {}
    for name, (nodes, ts) in zip([d[0] for d in DOMAINS], COOL_BASIS):
        lum, duv = N.worst(N.evaluate(nodes, ts), 60000, 400000)
        out[name] = {"nodes": list(nodes), "ts": ts, "worst_luminance": lum, "worst_duv": duv}
        print(f"{name} 60,000-400,000 K: luminance {100 * lum:.2f}%, colour {duv:.4f}", flush=True)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = sphere(240, 360)
    wz = np.exp(-Z ** 2 / 2)
    wz /= wz.sum()
    tt = np.logspace(2, 6.5, 400)
    logy = np.log(np.maximum(photopic(tt), 1e-300))
    Y = lambda t: np.exp(np.interp(np.log(t), np.log(tt), logy))
    y5 = float(Y(np.array([5000.0]))[0])
    res = {"hot": hot()}
    for r0 in (300, 60, 14, 6, 3, 2, 1, 0.75):
        rho = trace(float(r0), d, r_out=200.0, kmax=3)[0]
        hit = np.isfinite(rho)
        i = np.nonzero(hit.any(1))[0]
        r = rho[i, hit.argmax(1)[i]]
        s = np.maximum(np.hypot(d[i, 0], d[i, 1]), 1e-12)
        t = np.stack([d[i, 0] / s, d[i, 1] / s, 0 * s], -1)
        g = np.sqrt(1 - 3 / r) / (1 + math.sqrt(2 / r0) * d[i, 2] + r0 * s * (np.cross(np.array([0, 0, 1.0]), t) @ NORMAL) * r ** -1.5)
        T = (g * t_eff_of(r))[:, None] * 10 ** (0.15 * Z)
        y = Y(T)
        tot = (y * wz).sum()
        row = {"T_obs_1_50_99": np.percentile(T[:, 6], [1, 50, 99]).tolist(), "g_1_99": np.percentile(g, [1, 99]).tolist(), "domains": {}}
        for n, a, b, lo, hi, err in DOMAINS:
            m = (r >= a) & (r < b)
            for side, q in (("below", T[m] < lo), ("above", T[m] > hi)):
                yy = y[m]
                row["domains"][f"{n} {side} {lo if side == 'below' else hi} K"] = {"solid_angle": float((q * wz).sum() / len(r)), "photopic_light": float((q * yy * wz).sum() / tot),
                                                                               "brightest_vs_5000K": float(yy[q].max() / y5) if q.any() else 0.0}
        res[str(r0)] = row
        print(f"{r0:>5} r_g T {row['T_obs_1_50_99'][0]:.0f}/{row['T_obs_1_50_99'][1]:.0f}/{row['T_obs_1_50_99'][2]:.0f} K | " +
              ", ".join(f"{k}: {100 * v['solid_angle']:.2f}% area {100 * v['photopic_light']:.3f}% light" for k, v in row["domains"].items() if v["solid_angle"] > 0), flush=True)
    (OUT / "thermal.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
