"""SCIENCE-01/02 section 2 (CPU): a continuous lookback for the later images of the inner material domain (6-17 r_g).

sample   at 72 observer radii, uniform in ln(r + 2), the visible second image is sampled on a grid graded towards the critical curve (300 distances on
         each side x 240 azimuths: the band is 0.6 pixels wide at 8K from 300 r_g, so a uniform sky grid misses it); solid-angle weights.
         Statistics of D over 6-17 r_g: the mean weighted by solid angle x omega (the definition of the first images' pivot), the same with omega^2,
         and the solid-angle median (SCIENCE-01/01's emulation)
fit      Chebyshev in x(ln(r + 2)) over 0.75 to 300 r_g, orders compared; node residuals; off-node radii traced afresh; derivative, and the rate of the
         later slice's emission time dT_l / dT_obs = 1 + V dD/dr, which must stay positive
Run: python tools/science02_fit.py sample|fit"""
import json
import math
import sys

import numpy as np

from science01_delay import DELIVERED, OUT, critical_angle, omega, trace, visible
from science01_survey import variable, wquant

PATH = OUT / "fit"
ORDER, INNER, WEIGHT = 5, 14.0, 3.0     # order 5, nodes inside 14 r_g weighted 3 x: the later images hold under 0.3% of the light farther out. The slice's time
                 # advances at 1.1 to 6.5 times the observer's everywhere. Higher orders gain tenths of an M (the real kink near 8 r_g, where the visible
                 # part of the second image changes) and swing that rate. A first fit of the solid angle x omega mean (the first images' definition)
                 # lay 1 M too old near the end and cost a third of the gain in the second image there (docs/SCIENCE-01-02.md)
NODES = np.exp(np.linspace(math.log(2.75), math.log(302.0), 72)) - 2
OFF = (270.0, 150.0, 75.0, 45.0, 22.0, 17.0, 10.5, 7.0, 5.0, 4.2, 3.4, 2.3, 2.0, 1.6, 1.1, 0.9, 0.7503634295124912)


def band(r0, n=300, nb=240, kmax=2, step=0.015):
    """Rays, solid angles (sr) and visible crossing of a sky grid graded towards the critical curve."""
    ac, be = critical_angle(r0), (np.arange(nb) + 0.5) / nb * 2 * math.pi
    rays, w = [], []
    for side in (-1, 1):
        far = min(ac if side < 0 else math.pi - ac, 1.2)
        edges = np.concatenate([[0.0], far * np.geomspace(1e-7, 1, n)])
        mid = 0.5 * (edges[1:] + edges[:-1])
        A, B = np.meshgrid(ac + side * mid, be, indexing="ij")
        rays.append(np.stack([np.sin(A) * np.cos(B), np.sin(A) * np.sin(B), np.cos(A)], -1).reshape(-1, 3))
        w.append(np.repeat(np.abs(np.cos(ac + side * edges[1:]) - np.cos(ac + side * edges[:-1])) * 2 * math.pi / nb, nb))
    order, v = visible(trace(r0, np.concatenate(rays), kmax=kmax, step=step))
    return order, v, np.concatenate(w)


def statistics(r0, **grid):
    order, v, w = band(r0, **grid)
    m = (order == 1) & (v["rho"] < 17)
    D, rho, w = v["D"][m], v["rho"][m], w[m]
    q = {f"mean_omega{p}": float((D * w * omega(rho) ** p).sum() / (w * omega(rho) ** p).sum()) for p in (1, 2)}
    q.update(radius=float(r0), median=wquant(D, w, (0.5,))[0], p5=wquant(D, w, (0.05,))[0], p95=wquant(D, w, (0.95,))[0], rays=int(m.sum()), solid_angle_sr=float(w.sum()))
    for s in ("mean_omega1", "mean_omega2", "median"):
        q[f"phase_p95_{s}"] = wquant(np.abs(D - q[s]) * omega(rho), w, (0.95,))[0]
    return q


def sample():
    rows = [statistics(r) for r in NODES]
    off = [statistics(r) for r in OFF]
    fine = [statistics(r, n=600, nb=480) for r in (60.0, 14.0, 5.0, 2.0, 0.75)]
    coarse = [statistics(r) for r in (60.0, 14.0, 5.0, 2.0, 0.75)]
    for a, b in zip(coarse, fine):
        print(a["radius"], "median", a["median"], "grid doubling", {k: round(a[k] - b[k], 4) for k in ("median", "mean_omega1", "mean_omega2")}, "rays", a["rays"], "p95 phase about each", [round(a[f"phase_p95_{s}"], 3) for s in ("mean_omega1", "mean_omega2", "median")], flush=True)
    PATH.mkdir(parents=True, exist_ok=True)
    (PATH / "sample.json").write_bytes(json.dumps({"nodes": rows, "off": off, "grid_doubling": [[a, b] for a, b in zip(coarse, fine)]}, indent=1).encode())


def fit(statistic="median"):
    d = json.loads((PATH / "sample.json").read_text())
    r, y = np.array([q["radius"] for q in d["nodes"]]), np.array([q[statistic] for q in d["nodes"]])
    ro, yo = np.array([q["radius"] for q in d["off"]]), np.array([q[statistic] for q in d["off"]])
    best, weight = {}, np.where(r < INNER, WEIGHT, 1.0)
    for n in (4, 5, 6, 7, 8, 10, 12, 16):
        c = np.polynomial.chebyshev.chebfit(variable(r), y, n, w=weight)
        f = lambda x: np.polynomial.chebyshev.chebval(variable(x), c)
        g = np.geomspace(0.75, 300, 3000)
        rates = 1 + np.sqrt(2 / g) * np.gradient(f(g), g)
        best[n] = (float(np.abs(f(r) - y).max()), float(np.abs(f(ro) - yo).max()), float(rates.min()), float(rates.max()))
        print("order", n, "largest residual at nodes", round(best[n][0], 3), "off nodes", round(best[n][1], 3), "rate", np.round(best[n][2:], 2))
    n = ORDER
    c = [round(float(v), 5) for v in np.polynomial.chebyshev.chebfit(variable(r), y, n, w=weight)]
    f = lambda x: np.polynomial.chebyshev.chebval(variable(x), c)
    grid = np.geomspace(0.75, 300, 3000)
    slope = np.gradient(f(grid), grid)
    rate = 1 + np.sqrt(2 / grid) * slope
    out = {"statistic": statistic, "order": n, "node_weight_inside": [INNER, WEIGHT], "coefficients": c, "residuals_by_order_nodes_off": {str(k): v for k, v in best.items()}, "off_node": [{"radius": float(a), "traced": float(b), "fit": float(f(a))} for a, b in zip(ro, yo)],
           "rate_min_max": [float(rate.min()), float(rate.max())], "curve": [{"r": float(a), "D": float(f(a)), "dD_dr": float(b), "rate": float(e)} for a, b, e in zip(grid[::60], slope[::60], rate[::60])],
           "second_derivative_sign_changes_inside_10": int((np.diff(np.sign(np.gradient(slope, grid)[grid < 10])) != 0).sum())}
    (PATH / "fit.json").write_bytes(json.dumps(out, indent=1).encode())
    print("chosen order", n, c)
    print("later slice rate min, max", out["rate_min_max"])
    for q in out["off_node"]:
        print(round(q["radius"], 3), round(q["traced"], 3), round(q["fit"] - q["traced"], 4), "dD/dr", round(float(np.interp(q["radius"], grid, slope)), 3), "rate", round(float(np.interp(q["radius"], grid, rate)), 3))


if __name__ == "__main__":
    {"sample": sample, "fit": fit}[sys.argv[1]](*sys.argv[2:])
