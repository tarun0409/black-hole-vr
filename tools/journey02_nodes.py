"""JOURNEY-01/02 section 6: response nodes for the cooler outer domains (CPU; independent Planck reference).

The scene reconstructs a filtered mixture's visible light at T = g T_0(r) from responses f_k = Y(mixture at T_k) / Y(B(T_k)) at
four nodes (disk_material.py). This tool searches node triples (the fourth stays the hot limit) and the axis constant T_s of
s = 1 / (1 + T / T_s) for a set valid from 900 K to 60,000 K, and measures the accepted set and the chosen set with:
  mixtures   the material's bounded log-normal (0.05, 0.15, 0.25 dex in T, X = 10 and 30) and a 50/50 pair of x = 0.1 and 3
  storage    responses rounded to half float (the maps are RGBA16F) with the shader's floor (6e-8) and ceiling (6e4)
  reference  the exact mixture spectrum, Planck evaluated here from CODATA constants (not the project's function)
  colour     from the mixture's slope through an extended slope table (1/T to 1/450 K, slopes 1 to 60)
Near-black: errors are also given as absolute luminance relative to a 5,000 K surface, the disk's edge at 200 r_g.
Output: renders/refinements/JOURNEY-01/02/spectral/nodes.json. Run: python tools/journey02_nodes.py"""
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import spectral as S  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/spectral"
LAM = S.grid(2.0)
HOT = 1.0e8


def planck(t):
    """W m^-2 sr^-1 nm^-1 from CODATA constants, no project code."""
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    lam = LAM * 1e-9
    return 2 * h * c * c / lam ** 5 / np.expm1(np.minimum(h * c / (lam * k * np.asarray(t, float)[..., None]), 700)) * 1e-9


LNT = np.linspace(math.log(100.0), math.log(1e9), 24001)
XYZ = np.concatenate([S.xyz(LAM, planck(np.exp(a))) for a in np.array_split(LNT, 24)])
LNXYZ = np.log(np.maximum(XYZ, 1e-300))


def xyz(t):
    t = np.asarray(t, float)
    return np.stack([np.exp(np.interp(np.log(t), LNT, LNXYZ[:, i])) for i in range(3)], -1)


def mixtures():
    u = (np.arange(4000) + 0.5) / 4000
    from statistics import NormalDist
    z = np.array([NormalDist().inv_cdf(v) for v in u])
    out = {}
    for sd in (0.05, 0.15, 0.25):
        for X in (10.0, 30.0):
            q = np.exp(4 * sd * math.log(10) * z)
            q = q / (1 + q / X)
            out[f"sd{sd}-X{X:.0f}"] = q / q.mean()
    out["texel"] = np.array([1.0])
    out["pair"] = np.array([0.1, 3.0])
    return out


T = np.geomspace(900, 60000, 70)
MIX = mixtures()
EXACT = {k: np.stack([xyz(t * x ** 0.25).mean(0) for t in T]) for k, x in MIX.items()}
SLOPE = np.gradient(LNXYZ[:, 1], LNT)
B_SORT, T_SORT = SLOPE[::-1], LNT[::-1]


def uv(c):
    d = c[..., 0] + 15 * c[..., 1] + 3 * c[..., 2]
    return np.stack([4 * c[..., 0] / d, 9 * c[..., 1] / d], -1)


def responses(x, nodes):
    f = np.array([(xyz(t * x ** 0.25)[:, 1] / xyz(np.array([t]))[0, 1]).mean() for t in nodes])
    return np.clip(np.float16(np.clip(f, 0, 6e4)).astype(float), 6e-8, 6e4)


def evaluate(nodes, ts, colour=True):
    n = 1 / (1 + np.array(nodes) / ts)
    s = 1 / (1 + T / ts)
    w = lambda u: np.stack([np.prod([(u - n[j]) / (n[i] - n[j]) for j in range(4) if j != i], 0) for i in range(4)], -1)
    res = {}
    for k, x in MIX.items():
        lf = np.log(responses(x, nodes))
        y = np.exp(w(s) @ lf) * xyz(T)[:, 1]
        e = y / EXACT[k][:, 1] - 1
        duv = np.zeros_like(e)
        if colour:
            b = np.interp(np.log(T), LNT, SLOPE) - s * (1 - s) * ((w(s + 1e-5) - w(s - 1e-5)) / 2e-5 @ lf)
            tc = np.exp(np.interp(np.clip(b, 1.0, 60.0), B_SORT, T_SORT))
            duv = np.linalg.norm(uv(xyz(tc)) - uv(EXACT[k]), axis=-1)
        res[k] = (e, duv)
    return res


def worst(res, lo, hi, keys=None):
    m = (T >= lo) & (T <= hi)
    return [max(float(np.abs(res[k][i][m]).max()) for k in (keys or res)) for i in (0, 1)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Core ranges: g 0.41 to 1.5 times each domain's ring-mean T_eff (D2 5,600-13,000 K, D3 2,600-6,000 K), with the hot side
    # (strong blueshift near the hole) weighted by half. Below 1,500 K the absolute light is < 1e-4 of a 5,000 K surface.
    sets, tops = {"accepted": ((3500.0, 6000.0, 16000.0, HOT), 3000.0)}, {}
    for dom, lo, hi, top in (("D2", 2300, 20000, 60000), ("D3", 1500, 9000, 35000)):
        best = []
        for ts in (1000.0, 1500.0, 2000.0, 3000.0, 4500.0):
            for nodes in itertools.product((1250, 1500, 1800, 2200, 2600), (2500, 3000, 3500, 4200, 5000), (5000, 6000, 7500, 9000, 11000, 14000)):
                if nodes[2] <= nodes[1]:
                    continue
                r = evaluate((*map(float, nodes), HOT), ts, colour=False)
                best.append((max(worst(r, lo, hi)[0], 0.5 * worst(r, hi, top)[0]), ts, nodes))
        best.sort()
        tops[dom] = best[:6]
        print(dom, [(round(v, 4), t, n) for v, t, n in best[:4]])
        sets[dom] = ((*map(float, best[0][2]), HOT), best[0][1])
    out = {"sets": sets, "search_top": tops, "bands": {}}
    ref = float(xyz(np.array([5000.0]))[0, 1])
    for name, (nd, t_s) in sets.items():
        r = evaluate(nd, t_s)
        for lo, hi in ((900, 1200), (1200, 1500), (1500, 2500), (2500, 3500), (3500, 9000), (9000, 20000), (20000, 60000)):
            m = (T >= lo) & (T <= hi)
            absolute = max(float(np.abs(r[k][0] * EXACT[k][:, 1])[m].max()) for k in r) / ref
            main_, wide = worst(r, lo, hi, [k for k in r if "0.25" not in k]), worst(r, lo, hi)
            out["bands"][f"{name}_{lo}_{hi}"] = {"lum": main_[0], "duv": main_[1], "lum_wide": wide[0], "duv_wide": wide[1], "abs_vs_5000K": absolute}
            print(f"{name:8s} {lo:5}-{hi:5}: lum {main_[0]*100:7.2f}% duv {main_[1]:.4f} | incl. 0.25 dex {wide[0]*100:7.2f}% {wide[1]:.4f} | abs/5000K {absolute:.2e}")
        print(name, "responses", {k: ["%.2g" % v for v in responses(MIX[k], nd)] for k in ("sd0.15-X10", "sd0.25-X30")})
    out["luminance_vs_5000K"] = {str(t): float(xyz(np.array([float(t)]))[0, 1] / ref) for t in (600, 900, 1200, 2000, 2500, 3500)}
    print(out["luminance_vs_5000K"])
    (OUT / "nodes.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
