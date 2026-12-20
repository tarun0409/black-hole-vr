"""SCIENCE-01/09 standalone reconstruction of the principal tables from the review bundle (NumPy only; no repository code).

  python reconstruct.py BUNDLE_DIR
reads BUNDLE_DIR/tables/state_integrals.json, tables/frames.txt and analysis/compact-rgb16-*.npz and prints
  1. overlap       the share of the baseline's signed V - E by ray status and edge-crossing combination (legacy window flags, ordered slab
                   crossings, crossings inside the gas) at the horizon, 1.25 r_g and the last frame
  2. intervention  for each inner/outer taper pair: Q0, Qi - Q0, Qo - Q0 and the interaction for (V - E)/P0 and V/E - 1
  3. film          frame means and integrated ratios of V/E - 1 over the 27,000 frames (linear in ln R between states), the strict interior
                   (frames 24,976-26,999) and the changes from the baseline
  4. display       solid-angle-weighted RGB16/257 maximum-channel fractions over 1, 3, 10 codes for the paired kinds, sphere and the
                   six faces plus the forward 100 degree window, decoded from the compact lossless evidence
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H, W = 1024, 2048
FACTORIALS = {"narrow": ("base", "ti0.05", "to1", "tio0.05-1"), "mid": ("base", "ti0.25", "to5", "tio0.25-5"), "wide": ("base", "ti1", "to20", "tio1-20"),
              "p15-wide": ("p15", "p15-ti1", "p15-to20", "p15-tio1-20"), "p3-wide": ("p3", "p3-ti1", "p3-to20", "p3-tio1-20")}
HORIZON_FRAME = 24975


def undo(planes, channels):
    words = planes[0].astype(np.uint32) | (planes[1].astype(np.uint32) << 8)
    words = np.cumsum(words, axis=2) & 0xFFFF
    return np.moveaxis(words.astype(np.uint16), 0, -1)


def decode(path, base="es"):
    with np.load(path, allow_pickle=False) as z:
        b = undo(z[base], 3)
        return {k: (b if k == base else ((undo(z[k], 3).astype(np.int64) + b.astype(np.int64)) & 0xFFFF).astype(np.uint16)) for k in z.files}


def weights():
    w = np.cos((0.5 - (np.arange(H) + 0.5) / H) * math.pi)
    return np.repeat((w / (w.sum() * W))[:, None], W, axis=1)


def regions():
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * math.pi
    lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi
    lon, lat = np.meshgrid(lon, lat)
    d = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), np.cos(lon) * np.cos(lat)], -1)
    a = np.abs(d)
    k = a.argmax(-1)
    s = np.take_along_axis(d, k[..., None], -1)[..., 0] > 0
    out = {"front": (k == 2) & s, "back": (k == 2) & ~s, "right": (k == 0) & s, "left": (k == 0) & ~s, "up": (k == 1) & s, "down": (k == 1) & ~s}
    t = math.tan(math.radians(50))
    z = np.maximum(d[..., 2], 1e-12)
    out["forward100"] = (d[..., 2] > 0) & (np.abs(d[..., 0]) <= t * z) & (np.abs(d[..., 1]) <= t * z)
    return out


def states(d):
    return {s["label"]: s for s in d["states"] if s.get("label")}


def film(d, fr):
    st = sorted(d["states"], key=lambda s: -s["R"])
    R = np.array([s["R"] for s in st])
    L = {k: np.array([s["sum_" + k] for s in st]) for k in ("P", "E", "V")}
    x = np.log(fr)
    xr = np.log(R[::-1])
    f = np.interp(x, xr, (L["V"] / L["E"] - 1)[::-1])
    V, E = np.interp(x, xr, L["V"][::-1]), np.interp(x, xr, L["E"][::-1])
    idx = np.arange(fr.size)
    inside = idx > HORIZON_FRAME
    return {"frame_mean": f.mean(), "integral": V.mean() / E.mean() - 1, "interior": f[inside].mean(), "interior_frames": int(inside.sum())}


def main(folder):
    folder = Path(folder)
    D = json.loads((folder / "tables" / "state_integrals.json").read_text(encoding="utf-8"))
    fr = np.loadtxt(folder / "tables" / "frames.txt")
    print("1. overlap: share of the baseline's signed V - E (status x crossing)")
    for lab in ("horizon", "1.25rg", "last"):
        s = states(D["base"])[lab]
        net = s["sum_V"] - s["sum_E"]
        for lev in ("legacy", "slab", "gas"):
            t = s["crosstab"][lev]
            cells = {"%s/%s" % (a, b): t[a][b]["signed_VE"] / net for a in t for b in t[a] if abs(t[a][b]["signed_VE"]) > 1e-6 * abs(net)}
            print("  %-8s %-6s %s" % (lab, lev, " ".join("%s %+.4f" % kv for kv in sorted(cells.items()))))
    print("2. intervention: (V - E)/P0 and V/E - 1, percent")
    for name, (b0, bi, bo, bio) in FACTORIALS.items():
        if not all(k in D for k in (b0, bi, bo, bio)):
            continue
        S = [states(D[k]) for k in (b0, bi, bo, bio)]
        for lab in ("5rg", "horizon", "1.25rg", "last"):
            if not all(lab in x for x in S):
                continue
            P0 = S[0][lab]["sum_P"]
            q = [(x[lab]["sum_V"] - x[lab]["sum_E"]) / P0 for x in S]
            r = [x[lab]["sum_V"] / x[lab]["sum_E"] - 1 for x in S]
            print("  %-9s %-8s D: Q0 %+.5f i %+.5f o %+.5f x %+.5f | V/E: Q0 %+.5f i %+.5f o %+.5f x %+.5f" % (
                name, lab, 100 * q[0], 100 * (q[1] - q[0]), 100 * (q[2] - q[0]), 100 * (q[3] - q[1] - q[2] + q[0]),
                100 * r[0], 100 * (r[1] - r[0]), 100 * (r[2] - r[0]), 100 * (r[3] - r[1] - r[2] + r[0])))
    print("3. film: V/E - 1, percent (frame mean, integrated, strict interior)")
    base = film(D["base"], fr)
    for n, d in sorted(D.items()):
        if len(d["states"]) >= 21:
            f = film(d, fr)
            print("  %-14s %+.4f %+.4f %+.4f (interior frames %d) | change of frame mean %+.4f" % (n, 100 * f["frame_mean"], 100 * f["integral"], 100 * f["interior"],
                                                                                              f["interior_frames"], 100 * (f["frame_mean"] - base["frame_mean"])))
    print("4. display: fraction of the sphere over 1 / 3 / 10 codes, and within the forward 100 degree window over 10")
    w, reg = weights(), regions()
    for p in sorted((folder / "analysis").glob("compact-rgb16-*.npz")):
        F = decode(p)
        for a, b in (("volume", "es"), ("volume_ti1", "volume"), ("es_ti1", "es"), ("volume_to20", "volume"), ("es_to20", "es"), ("volume_tio", "volume")):
            if a not in F or b not in F:
                continue
            dd = np.max(np.abs(F[a].astype(np.int32) - F[b].astype(np.int32)), -1)
            o = [float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]
            fw = float((w * (dd > 2570))[reg["forward100"]].sum() / w[reg["forward100"]].sum())
            print("  %-26s %-12s vs %-8s %.5f / %.5f / %.5f | forward100 %.6f" % (p.name, a, b, *o, fw))
        D0 = F["volume"].astype(np.int32) - F["es"].astype(np.int32)
        for n, v, e in (("ti1", "volume_ti1", "es_ti1"), ("to20", "volume_to20", "es_to20"), ("tio", "volume_tio", "es_tio")):
            if v in F:
                dd = np.max(np.abs((F[v].astype(np.int32) - F[e].astype(np.int32)) - D0), -1)
                print("  %-26s dD %-9s %.5f / %.5f / %.5f" % (p.name, n, *[float((w * (dd > 257 * k)).sum()) for k in (1, 3, 10)]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
