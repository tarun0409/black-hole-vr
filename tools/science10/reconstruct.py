"""SCIENCE-01/10 standalone reconstruction of the main tables from the review bundle (NumPy only; no repository code).

  python reconstruct.py BUNDLE_DIR
reads BUNDLE_DIR/structure/force_check.json, tables/state_integrals.json, tables/frames.txt and analysis/compact-rgb16-*.npz and prints
  1. force check   the Gaussian support deficit 1 - (P_g0 + dP_rad)/W recomputed from each annulus's inputs (SI constants below)
  2. states        E/P - 1, V/P - 1, V/E - 1 and 100 (V - E)/P per profile at the key states, and the changes from the /09 Gaussian
  3. film          frame means and integrated ratios of V/E - 1 and E/P - 1 over the 27,000 frames (linear in ln R between states), the strict
                   interior (frames 24,976-26,999, frame 24,975 the horizon)
  4. display       solid-angle-weighted RGB16/257 maximum-channel fractions over 1, 3, 10 codes for the paired kinds and the change of the
                   signed V - E residual, and within the forward 100 degree window over 10, decoded from the compact lossless evidence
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
KEYS = (300.0, 14.0, 5.0, 2.0, 1.25, 1.0, 0.750363429512)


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
    print("1. force check: Gaussian support deficit")
    fc = json.loads((folder / "structure" / "force_check.json").read_text(encoding="utf-8"))
    u = math.sqrt(2 / math.pi)
    for k, a in fc["annuli"].items():
        m0, Q, Hm, F0, t0 = a["m0_kg_m2"], a["Q_s2"], a["H_m"], a["F0_W_m2"], a["tau0"]
        T0 = (3 * F0 * (t0 / 2 + 2 / 3) / (4 * SB)) ** 0.25
        Wt, dP, Pg = u * m0 * Q * Hm, KAPPA * F0 * m0 / (2 * C), u * m0 * KB * T0 / (Hm * MU * MP)
        print("  r %9.4f  tau0 %8.1f  deficit %.6f (bundle %.6f)" % (a["r_rg"], t0, 1 - (Pg + dP) / Wt, a["deficit"]))
    D = json.loads((folder / "tables" / "state_integrals.json").read_text(encoding="utf-8"))
    base = D["09-base"]
    print("2. states: E/P-1, V/P-1, V/E-1, 100(V-E)/P (percent) | change of E/P and V/P from the /09 Gaussian (points)")
    for n in ("09-base", "09-p15", "09-p3", "rmsg", "solved", "quad", "rel"):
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
        for a, b in (("volume", "es"), ("es_solved", "es"), ("volume_solved", "volume"), ("volume_solved", "es_solved"), ("es_rmsg", "es"),
                     ("es_solved", "es_rmsg")):
            dd = np.max(np.abs(F[a].astype(np.int32) - F[b].astype(np.int32)), -1)
            o = [float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]
            print("  %-26s %-14s vs %-9s %.5f / %.5f / %.5f | %.6f" % (p.name, a, b, *o, float((w * (dd > 2570))[fw].sum() / w[fw].sum())))
        D0 = F["volume"].astype(np.int32) - F["es"].astype(np.int32)
        for n, v, e in (("solved", "volume_solved", "es_solved"), ("rmsg", "volume_rmsg", "es_rmsg")):
            dd = np.max(np.abs((F[v].astype(np.int32) - F[e].astype(np.int32)) - D0), -1)
            print("  %-26s dD %-11s %.5f / %.5f / %.5f" % (p.name, n, *[float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
