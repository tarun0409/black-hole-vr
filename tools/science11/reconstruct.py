"""SCIENCE-01/11 standalone reconstruction of the main numbers from the review bundle (NumPy only; no repository code).

  python reconstruct.py BUNDLE_DIR
reads BUNDLE_DIR/structure/inversion.json, tables/state_integrals.json, tables/frames.txt and analysis/compact-rgb16-*.npz and prints
  1. force         the Gaussian's required extra acceleration a_req/x at tau_es = 10, 1, 0.1, 0.01 and the extra pressure at the midplane over
                   the weight (the /10 deficit), recomputed from each annulus's Gamma, eps_top and tau0 (closed forms, quadrature in height)
  2. states        E/P - 1, V/P - 1, V/E - 1 and 100 (V - E)/P per case at the key states, and the changes from the zero-force control f0b
  3. film          frame means and integrated ratios of V/E - 1 and E/P - 1 over the 27,000 frames (linear in ln R between states), the strict
                   interior (frames 24,976-26,999, frame 24,975 the horizon)
  4. display       solid-angle-weighted RGB16/257 maximum-channel fractions over 1, 3, 10 codes for the paired kinds and the change of the
                   signed V - E residual against the zero-force control, and within the forward 100 degree window over 10, decoded from the
                   compact lossless evidence
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H, W = 1024, 2048
HORIZON_FRAME = 24975
C, SB, KB, MP = 299792458.0, 5.670374419e-8, 1.380649e-23, 1.67262192e-27
KAPPA, MU = 0.034, 0.62
KEYS = (300.0, 14.0, 5.0, 3.0, 2.0, 1.25, 1.0, 0.750363429512)


def undo(planes):
    words = planes[0].astype(np.uint32) | (planes[1].astype(np.uint32) << 8)
    words = np.cumsum(words, axis=2) & 0xFFFF
    return np.moveaxis(words.astype(np.uint16), 0, -1)


def decode(path, base="es"):
    with np.load(path, allow_pickle=False) as z:
        b = undo(z[base])
        return {k: (b if k == base else ((undo(z[k]).astype(np.int64) + b.astype(np.int64)) & 0xFFFF).astype(np.uint16)) for k in z.files}


def weights():
    w = np.cos((0.5 - (np.arange(H) + 0.5) / H) * math.pi)
    return np.repeat((w / (w.sum() * W))[:, None], W, axis=1)


def forward():
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * math.pi
    lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi
    lon, lat = np.meshgrid(lon, lat)
    d = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), np.cos(lon) * np.cos(lat)], -1)
    t = math.tan(math.radians(50))
    z = np.maximum(d[..., 2], 1e-12)
    return (d[..., 2] > 0) & (np.abs(d[..., 0]) <= t * z) & (np.abs(d[..., 1]) <= t * z)


def at(d, R):
    return min(d["states"], key=lambda s: abs(s["R"] - R))


def film(d, fr):
    st = sorted(d["states"], key=lambda s: -s["R"])
    R = np.array([s["R"] for s in st])
    L = {k: np.array([s["sum_" + k] for s in st]) for k in ("P", "E", "V")}
    x, xr = np.log(fr), np.log(R[::-1])
    out = {}
    for name, a, b in (("V/E", "V", "E"), ("E/P", "E", "P")):
        f = np.interp(x, xr, (L[a] / L[b] - 1)[::-1])
        A, B = np.interp(x, xr, L[a][::-1]), np.interp(x, xr, L[b][::-1])
        inside = np.arange(fr.size) > HORIZON_FRAME
        out[name] = (f.mean(), A.mean() / B.mean() - 1, f[inside].mean(), int(inside.sum()))
    return out


def main(folder):
    folder = Path(folder)
    print("1. force: the Gaussian's required extra acceleration a_req/x at tau_es = 10, 1, 0.1, 0.01; extra pressure at the midplane / weight")
    inv = json.loads((folder / "structure" / "inversion.json").read_text(encoding="utf-8"))
    for k, a in inv["annuli"].items():
        g, et, t0 = a["gamma"], a["eps_top"], a["tau0"]

        def eps(mu):
            return et * ((t0 * (mu - mu * mu / 2) + 2 / 3) / (2 / 3)) ** 0.25

        def areq(x):
            mu = np.array([math.erfc(v / math.sqrt(2)) for v in np.atleast_1d(x)])
            h = math.sqrt(2 / math.pi) * np.exp(-np.atleast_1d(x) ** 2 / 2)
            e = eps(mu)
            de = e * t0 * (1 - mu) / (4 * (t0 * (mu - mu * mu / 2) + 2 / 3))
            return x - g * (1 - mu) - (x * e + h * de), mu, h
        vals = []
        for t in (10.0, 1.0, 0.1, 0.01):
            lo, hi = 0.0, 12.0
            for _ in range(100):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if math.erfc(mid / math.sqrt(2)) > t / t0 else (lo, mid)
            x = 0.5 * (lo + hi)
            vals.append(float(areq(np.array([x]))[0][0] / x))
        x = np.linspace(0, 12, 200001)
        a_, mu, h = areq(x)
        px = np.trapezoid(a_ * h, x)                    # int_0^1 a_req dmu = int a_req h dx
        wt = np.trapezoid(x * h, x)
        bund = a["p2"]["depths"]
        print("  r %9.4f  %.4f %.4f %.4f %.4f  p_x/W %.5f  (bundle %.4f %.4f %.4f %.4f, %.5f)" % (
            float(k), *vals, px / wt, *[bund[t]["a_req_over_x"] for t in ("10", "1", "0.1", "0.01")], a["p2"]["midplane"]["p_x_total_over_weight"]))
    D = json.loads((folder / "tables" / "state_integrals.json").read_text(encoding="utf-8"))
    base = D["f0b"]
    print("2. states: E/P-1, V/P-1, V/E-1, 100(V-E)/P (percent) | change of E/P and V/P from the zero-force control f0b (points)")
    for n in ("10-g10", "f0b", "f25", "f50", "f70", "f80", "skin70-t10", "skin70-t3", "skm70", "hg70", "f70-in40w20", "f70-out40w20", "f70-rel"):
        if n not in D:
            continue
        for R in KEYS:
            s, b = at(D[n], R), at(base, R)
            P = s["sum_P"]
            print("  %-8s R %-8.4g %+8.4f %+8.4f %+8.4f %+8.4f | dE %+8.4f dV %+8.4f" % (
                n, s["R"], 100 * (s["sum_E"] / P - 1), 100 * (s["sum_V"] / P - 1), 100 * (s["sum_V"] / s["sum_E"] - 1), 100 * (s["sum_V"] - s["sum_E"]) / P,
                100 * (s["sum_E"] - b["sum_E"]) / b["sum_P"], 100 * (s["sum_V"] - b["sum_V"]) / b["sum_P"]))
    print("3. film (percent): V/E-1 frame mean, integrated, strict interior | E/P-1 frame mean, integrated, strict interior")
    fr = np.loadtxt(folder / "tables" / "frames.txt")
    for n, d in sorted(D.items()):
        if len(d["states"]) >= 21:
            f = film(d, fr)
            print("  %-14s %+.4f %+.4f %+.4f | %+.4f %+.4f %+.4f (interior frames %d, %d states)" % (
                n, *[100 * v for v in f["V/E"][:3]], *[100 * v for v in f["E/P"][:3]], f["V/E"][3], len(d["states"])))
    print("4. display: fraction of the sphere over 1 / 3 / 10 codes | within the forward 100 degree window over 10")
    w, fw = weights(), forward()
    for p in sorted((folder / "analysis").glob("compact-rgb16-*.npz")):
        F = decode(p)
        for a, b in (("volume", "es"), ("volume_f0b", "es_f0b"), ("volume_f70", "es_f70"), ("volume_skm70", "es_skm70"), ("volume_hg70", "es_hg70"),
                     ("es_f70", "es_f0b"), ("volume_f70", "volume_f0b"), ("es_skm70", "es_f70"), ("volume_skm70", "volume_f70"), ("volume_hg70", "volume_f70")):
            dd = np.max(np.abs(F[a].astype(np.int32) - F[b].astype(np.int32)), -1)
            o = [float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]
            print("  %-26s %-14s vs %-9s %.5f / %.5f / %.5f | %.6f" % (p.name, a, b, *o, float((w * (dd > 2570))[fw].sum() / w[fw].sum())))
        D0 = F["volume_f0b"].astype(np.int32) - F["es_f0b"].astype(np.int32)
        for n, v, e in (("f70", "volume_f70", "es_f70"), ("skm70", "volume_skm70", "es_skm70"), ("hg70", "volume_hg70", "es_hg70")):
            dd = np.max(np.abs((F[v].astype(np.int32) - F[e].astype(np.int32)) - D0), -1)
            print("  %-26s dD %-11s %.5f / %.5f / %.5f" % (p.name, n, *[float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
