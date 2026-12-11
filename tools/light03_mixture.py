"""LIGHT-01/03 section 7 (CPU): colour and brightness of filtered thermal mixtures against direct integration.
Texels are drawn from the measured distribution of D5's flux ratio (bounded at LIMIT, and unbounded), averaged in groups of
n, and observed at g T_0. Reconstructions:
  equal   LIGHT-01/02: four luminance responses, colour of the blackbody of equal brightness
  slope   the same four responses; colour of the blackbody whose d ln Y / d ln T equals the mixture's
  mean    the average of the two colour temperatures (in ln T)
  eight   eight luminance responses (a second map), slope colour
  yz      four Y and four Z responses (a second map); X from the blackbody locus at the mixture's Z/Y
Run from the project venv: python tools/light03_mixture.py"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import spectral as S  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/03"
TS = 6000.0
lam = S.grid(2.0)
lt = np.linspace(np.log(300), np.log(1e9), 8000)
X = S.xyz(lam, S.planck_lam(lam, np.exp(lt)[:, None]))
LX = np.log(np.maximum(X, 1e-300))
beta = np.gradient(LX[:, 1], lt)
zy = LX[:, 2] - LX[:, 1]
at = lambda t, k: np.interp(np.log(t), lt, LX[:, k])


def weights(nodes, t):
    s = lambda v: 1 / (1 + np.asarray(v, float) / TS)
    n = s(np.array(nodes))
    return lambda u: np.array([np.prod([(u - n[j]) / (n[i] - n[j]) for j in range(len(n)) if j != i]) for i in range(len(n))])


def main():
    z = np.load(OUT / "d5/rings.npz")
    ax = np.linspace(np.log(1e-4), np.log(1000), 401)
    x0 = np.exp(0.5 * (ax[1:] + ax[:-1]))
    h = z["hist_42"].sum((0, 1)).astype(float); h /= h.sum()
    rng = np.random.default_rng(5)
    four, eight = (5500, 9000, 30000, 1e8), (3500, 5000, 7500, 11000, 17000, 30000, 80000, 1e8)
    res = {}
    for name, cap in (("bounded", 10.0), ("unbounded", 1e12)):
        m2 = x0 / float(z["norm_42"]); y = m2 / (1 + m2 / cap); y = y / (h @ y)
        for n in (1, 4, 16, 64, 256):
            q = rng.choice(y, (600, n), p=h) ** 0.25
            for t in (4e3, 6e3, 8e3, 1.1e4, 1.6434e4, 2.2e4, 2.9225e4, 4.5e4, 7e4, 1.5e5):
                ref = np.stack([np.exp(at(t * q, k)).mean(1) for k in range(3)], -1)
                fy = {k: np.log(np.maximum([np.exp(at(v * q, 1) - at(v, 1)).mean(1) for v in nodes], 6e-8)) for k, nodes in (("four", four), ("eight", eight))}
                fz = np.log(np.maximum([np.exp(at(v * q, 2) - at(v, 2)).mean(1) for v in four], 6e-8))
                u = 1 / (1 + t / TS); du = 1e-4
                y0 = float(at(t, 1)); b0 = float(np.interp(np.log(t), lt, beta)); ds = -u * (1 - u)      # ds/dlnT
                rec = {}
                for k, nodes in (("four", four), ("eight", eight)):
                    w = weights(nodes, t)
                    ly = w(u) @ fy[k] + y0
                    b = b0 + (w(u + du) - w(u - du)) @ fy[k] / (2 * du) * ds
                    te, ts = np.interp(ly, LX[:, 1], lt), np.interp(-b, -beta, lt)
                    rec[k] = (ly, te, ts)
                lz = weights(four, t)(u) @ fz + float(at(t, 2))
                tz = np.interp(lz - rec["four"][0], zy, lt)
                for lab, ly, tc in (("equal", rec["four"][0], rec["four"][1]), ("slope", rec["four"][0], rec["four"][2]), ("mean", rec["four"][0], 0.5 * (rec["four"][1] + rec["four"][2])),
                                    ("eight", rec["eight"][0], rec["eight"][2]), ("yz", rec["four"][0], tz)):
                    col = np.stack([np.exp(np.interp(tc, lt, LX[:, k])) for k in range(3)], -1)
                    duv, ey = S.delta_uv(col, ref), np.abs(np.exp(ly) / ref[:, 1] - 1)
                    res[f"{name} n={n} gT0={t:.0f} {lab}"] = dict(duv_p50=float(np.median(duv)), duv_p95=float(np.percentile(duv, 95)), y_p50=float(np.median(ey)), y_p95=float(np.percentile(ey, 95)))
    (OUT / "filter/mixture.json").write_text(json.dumps(res, indent=1))
    for name in ("bounded", "unbounded"):
        for n in (1, 4, 64):
            print(name, n, "duv p95 / Y p95%")
            for lab in ("equal", "slope", "mean", "eight", "yz"):
                print("  %-6s" % lab, *(f"{res[f'{name} n={n} gT0={t:.0f} {lab}']['duv_p95']:.4f}/{100 * res[f'{name} n={n} gT0={t:.0f} {lab}']['y_p95']:.1f}" for t in (4e3, 6e3, 8e3, 1.1e4, 1.6434e4, 2.9225e4, 7e4, 1.5e5)))


if __name__ == "__main__":
    main()
