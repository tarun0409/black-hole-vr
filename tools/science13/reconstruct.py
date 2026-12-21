"""SCIENCE-01/13 standalone reconstruction of the main numbers from the review bundle (NumPy only; no repository code).

  python reconstruct.py BUNDLE_DIR
reads BUNDLE_DIR/transfer/energy.csv, spectra.json and angular_spectra.csv, tables/state-*.json, tables/frames.txt, vrays/vrays13.json and
analysis/compact-rgb16-*.npz and prints
  1. energy    F(m)/F0 at the top, at tau_es = 1 and at the midplane, and 4 pi int kappa_a (B - J) dnu / (F0/m0): its maximum over 1e-6 < mu < 0.999 and its column integral (equal to the emergent F/F0), per case and opacity
  2. limb      I(u)/I(1) at 550 nm and 1000 nm for the solved spectra against the film's (1 + 2.06 u)/3.06
  3. states    E/P - 1 with the prescribed source (old) and with the solved spectra (new), and E_new/E0, P_new/P0, at the key states
  4. film      frame means, integrated ratios and strict-interior means of E/P - 1 (old, new) over the 27,000 frames (linear in ln R)
  5. V rays    V/E - 1 on identical selected rays with the prescribed source and with the solved spectra
  6. display   solid-angle-weighted RGB16/257 maximum-channel fractions over 1, 3, 10 codes for the paired kinds (compact lossless evidence)
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

H, W = 1024, 2048
HORIZON_FRAME = 24975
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


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def film(st, fr, a, b):
    st = sorted(st, key=lambda s: -s["R"])
    R = np.array([s["R"] for s in st])
    A, B = (np.array([s[k] for s in st]) for k in (a, b))
    x, xr = np.log(fr), np.log(R[::-1])
    f = np.interp(x, xr, (A / B - 1)[::-1])
    inside = np.arange(fr.size) > HORIZON_FRAME
    return f.mean(), np.interp(x, xr, A[::-1]).mean() / np.interp(x, xr, B[::-1]).mean() - 1, f[inside].mean()


def main(folder):
    folder = Path(folder)
    print("1. energy at 14.149 r_g: F/F0 top, at tau_es = 1, midplane | heating 4 pi int k_a (B - J) dnu / (F0/m0): max (subsampled), and its column integral against F/F0 at the top")
    sp = json.loads((folder / "transfer" / "spectra.json").read_text(encoding="utf-8"))
    g = defaultdict(list)
    for r in rows(folder / "transfer" / "energy.csv"):
        g[(r["case"], r["opacity"])].append(r)
    for (c, o), rr in g.items():
        F = np.array([float(r["F_over_F0"]) for r in rr])
        t = np.array([float(r["tau_es"]) for r in rr])
        h = np.array([float(r["heating_over_F0_per_m0"]) for r in rr])
        mc = np.array([float(r["mu_column"]) for r in rr])
        s = (mc > 1e-6) & (mc < 0.999)                              # the report's selection (spectra.json); energy.csv is subsampled in depth
        x = sp[c][next(iter(sp[c]))]["ff" if o == "ff" else "grey"]          # full depth grid (energy.csv is subsampled)
        print("  %-12s %-4s F/F0 %.4f %.4f %.4f | heat max %.3g | full grid: F_bol/F0 %.4f, int heat dm / F0 %.4f" % (
            c, o, F[0], F[np.argmin(np.abs(t - 1))], F[-1], h[s].max(), x["Fbol_over_F0"], x["heating_over_F0_m0"]["integral_over_F0"]))
    print("2. limb: I(u)/I(1) at u = 0.1, 0.5 against the film law (1 + 2.06 u)/3.06 = %.3f, %.3f" % (1.206 / 3.06, 2.03 / 3.06))
    for r in rows(folder / "transfer" / "angular_spectra.csv"):
        if r["lambda_nm"] in ("550", "1000") and r["u"] in ("0.1", "0.5"):
            print("  %-12s %-4s %5s nm u %-4s %.3f (film %.3f)" % (r["case"], r["opacity"], r["lambda_nm"], r["u"], float(r["I_over_I_normal"]), float(r["film_limb_law_over_normal"])))
    fr = np.loadtxt(folder / "tables" / "frames.txt")
    print("3. states: E/P-1 old, new (percent); E_new/E0, P_new/P0")
    D = {p.stem[6:]: json.loads(p.read_text(encoding="utf-8")) for p in sorted((folder / "tables").glob("state-*.json"))}
    for n, d in D.items():
        for R in KEYS:
            s = min(d["states"], key=lambda s: abs(s["R"] - R))
            print("  %-12s R %-8.4g %+8.4f %+8.4f | %.4f %.4f" % (n, s["R"], 100 * (s["sum_E0"] / s["sum_P0"] - 1), 100 * (s["sum_E_new"] / s["sum_P_new"] - 1),
                                                                 s["sum_E_new"] / s["sum_E0"], s["sum_P_new"] / s["sum_P0"]))
    print("4. film E/P-1 (percent): frame mean, integrated, strict interior | old, then new")
    for n, d in D.items():
        if len(d["states"]) < 21:
            print("  %-12s screen only (%d states, N = %d): no film estimate" % (n, len(d["states"]), d["N"]))
            continue
        o, w_ = film(d["states"], fr, "sum_E0", "sum_P0"), film(d["states"], fr, "sum_E_new", "sum_P_new")
        print("  %-12s old %+.4f %+.4f %+.4f | new %+.4f %+.4f %+.4f" % (n, *[100 * v for v in o], *[100 * v for v in w_]))
    print("5. V rays: V/E-1 (percent) prescribed -> solved on identical rays, and V_old against the tracer's V0")
    vr = json.loads((folder / "vrays" / "vrays13.json").read_text(encoding="utf-8"))
    for c, e in vr.items():
        for lab, x in e.items():
            for name in ("bright-E", "uniform"):
                rr = [r for r in x["rays"] if r["set"] == name]
                w = np.array([r["w"] for r in rr])
                S = {k: (w * np.array([r[k] for r in rr])).sum() for k in ("E0", "E_new", "V0", "V_old", "V_new")}
                print("  %-12s %-8s %-9s %+.3f -> %+.3f  (V_old/V0 - 1 %+.1e)" % (c, lab, name, 100 * (S["V0"] / S["E0"] - 1), 100 * (S["V_new"] / S["E_new"] - 1), S["V_old"] / S["V0"] - 1))
    print("6. display: fraction of the sphere over 1 / 3 / 10 codes")
    wt = weights()
    for p in sorted((folder / "analysis").glob("compact-rgb16-*.npz")):
        F = decode(p)
        for a, b in (("es_f70n", "es_f70"), ("es_skinn", "es_skin"), ("es_skinmun", "es_skinmu"), ("plane_skinn", "plane"), ("es_skinn", "es_f70n"),
                     ("es_skin", "es_f70"), ("es_skinmun", "es_skinn"), ("es_skinmu", "es_skin")):
            dd = np.max(np.abs(F[a].astype(np.int32) - F[b].astype(np.int32)), -1)
            print("  %-26s %-13s vs %-10s %.5f / %.5f / %.5f" % (p.name, a, b, *[float((wt * (dd > 257 * k)).sum()) for k in (1, 3, 10)]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
