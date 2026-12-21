"""SCIENCE-01/12 standalone reconstruction of the main numbers from the review bundle (NumPy only; no repository code).

  python reconstruct.py BUNDLE_DIR
reads BUNDLE_DIR/column/column_check.json, interp/probes.json, tables/state_integrals.json, tables/frames.txt and analysis/compact-rgb16-*.npz
and prints
  1. interpolation  the column integral g(0) and int k ds over all intervals for the fixed (/10), aligned (/11) and anchored (/12) blending
  2. column         the depth-one height (H) at 8-40 r_g for C = 1, 0.3, 0.1, 0.04 and each law, its change with C, and the difference of the
                    changes between uniform and skin support
  3. states         E/P - 1, V/P - 1, V/E - 1 and 100 (V - E)/P per case at the key states, and the changes from the reference case
  4. film           frame means and integrated ratios of V/E - 1 and E/P - 1 over the 27,000 frames (linear in ln R between states), the strict
                    interior (frames 24,976-26,999, frame 24,975 the horizon)
  5. display        solid-angle-weighted RGB16/257 maximum-channel fractions over 1, 3, 10 codes for the paired kinds and the change of the
                    signed V - E residual with the column, and within the forward 100 degree window over 10, from the compact lossless evidence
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
    print("1. interpolation: g(0) and int k ds over all intervals in 6-200 r_g (target 1)")
    pr = json.loads((folder / "interp" / "probes.json").read_text(encoding="utf-8"))
    for n, e in pr.items():
        for m, a in e["all_intervals"].items():
            print("  %-12s %-9s g(0) %.5f-%.5f  int k %.5f-%.5f" % (n, m, *a["g0_range"], *a["int_k_range"]))
    print("2. column: depth-one height z1/H at 8-40 r_g; change from C = 1")
    cc = json.loads((folder / "column" / "column_check.json").read_text(encoding="utf-8"))
    H = {k: {r["r"]: r["heights_over_H"]["1"] for r in c["rows"] if 8 <= r["r"] <= 40} for k, c in cc["cases"].items()}
    for law in cc["laws"]:
        base = H["C1/" + law]
        for C in cc["C"]:
            h = H["C%g/%s" % (C, law)]
            dz = [h[r] - base[r] for r in base]
            print("  %-11s C %-5g z1 %.3f-%.3f  dz %.3f..%.3f" % (law, C, min(h.values()), max(h.values()), min(dz), max(dz)))
    for C in cc["C"]:
        u, s_ = H["C%g/f70" % C], H["C%g/skin70-t10" % C]
        d = [(u[r] - H["C1/f70"][r]) - (s_[r] - H["C1/skin70-t10"][r]) for r in u]
        print("  difference of changes (uniform - skin), C %-5g: %.3f..%.3f" % (C, min(d), max(d)))
    D = json.loads((folder / "tables" / "state_integrals.json").read_text(encoding="utf-8"))
    REF = {"none-C1": "11-f0b", "f70-C1": "11-f70", "skm70-C1": "11-skm70", "skin70-C1": "11-skin70-t10", "f70in-C1": "11-f70-in40w20",
           "none-C0.1": "none-C1", "f70-C0.1": "f70-C1", "skin70-C0.1": "skin70-C1", "none-C0.04": "none-C1", "f70-C0.04": "f70-C1",
           "skin70-C0.04": "skin70-C1", "f70-Cin0.1": "f70-C1", "skinmu-C0.1": "skin70-C1"}
    print("3. states: E/P-1, V/P-1, V/E-1, 100(V-E)/P (percent) | change of E/P and V/P from the reference case (points)")
    for n, rn in REF.items():
        if n not in D or rn not in D:
            continue
        for R in KEYS:
            s, b = at(D[n], R), at(D[rn], R)
            P = s["sum_P"]
            print("  %-8s R %-8.4g %+8.4f %+8.4f %+8.4f %+8.4f | dE %+8.4f dV %+8.4f" % (
                n, s["R"], 100 * (s["sum_E"] / P - 1), 100 * (s["sum_V"] / P - 1), 100 * (s["sum_V"] / s["sum_E"] - 1), 100 * (s["sum_V"] - s["sum_E"]) / P,
                100 * (s["sum_E"] - b["sum_E"]) / b["sum_P"], 100 * (s["sum_V"] - b["sum_V"]) / b["sum_P"]))
    print("4. film (percent): V/E-1 frame mean, integrated, strict interior | E/P-1 frame mean, integrated, strict interior")
    fr = np.loadtxt(folder / "tables" / "frames.txt")
    for n, d in sorted(D.items()):
        if len(d["states"]) >= 21:
            f = film(d, fr)
            print("  %-14s %+.4f %+.4f %+.4f | %+.4f %+.4f %+.4f (interior frames %d, %d states)" % (
                n, *[100 * v for v in f["V/E"][:3]], *[100 * v for v in f["E/P"][:3]], f["V/E"][3], len(d["states"])))
    print("5. display: fraction of the sphere over 1 / 3 / 10 codes | within the forward 100 degree window over 10")
    w, fw = weights(), forward()
    for p in sorted((folder / "analysis").glob("compact-rgb16-*.npz")):
        F = decode(p)
        for a, b in (("volume", "es"), ("volume_f70c1", "es_f70c1"), ("volume_f70cr", "es_f70cr"), ("volume_skinc1", "es_skinc1"), ("volume_skincr", "es_skincr"),
                     ("es_f70cr", "es_f70c1"), ("volume_f70cr", "volume_f70c1"), ("es_skincr", "es_skinc1"), ("volume_skincr", "volume_skinc1"),
                     ("es_skinc1", "es_f70c1"), ("volume_skinc1", "volume_f70c1")):
            dd = np.max(np.abs(F[a].astype(np.int32) - F[b].astype(np.int32)), -1)
            o = [float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]
            print("  %-26s %-14s vs %-9s %.5f / %.5f / %.5f | %.6f" % (p.name, a, b, *o, float((w * (dd > 2570))[fw].sum() / w[fw].sum())))
        for n, v, e, v0, e0 in (("f70", "volume_f70cr", "es_f70cr", "volume_f70c1", "es_f70c1"), ("skin", "volume_skincr", "es_skincr", "volume_skinc1", "es_skinc1")):
            dd = np.max(np.abs((F[v].astype(np.int32) - F[e].astype(np.int32)) - (F[v0].astype(np.int32) - F[e0].astype(np.int32))), -1)
            print("  %-26s dD %-11s %.5f / %.5f / %.5f" % (p.name, n, *[float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
