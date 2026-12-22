"""SCIENCE-01/14 standalone reconstruction of the main numbers from the review bundle (NumPy only; no repository code).
  python reconstruct.py BUNDLE_DIR
  1. energy    from profiles/bench/*.npz: the spectrum integrated over the solver's own frequency weights against F0, int (cooling - absorption) dm / F0,
               the largest flux error in depth, the local residual int |cooling - absorption - q| dm / F0
  2. bound     T_min = (q/(A rho))^2 for the uniform law: the layers above 1e6 K and their mass fraction
  3. film      E/P - 1 and E_new/E0 over the 27,000 playback radii (linear in ln R) from tables/film-TAG-CASE.json
  4. V         V/E - 1 per repeat re-estimated from the sampled rays and their selection probabilities (vsample/)
  5. display   solid-angle-weighted RGB16/257 fractions over 1, 3, 10 codes from the two lossless checkpoints
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

H, W, HORIZON = 1024, 2048, 24975
KB, MP, C, KES = 1.380649e-23, 1.67262192e-27, 299792458.0, 0.034
A = 8 * math.pi * 3.7e8 * 0.85 * 1e-4 * KB / ((1e3 * MP) ** 2 * C ** 2)


def undo(p):
    v = p[0].astype(np.uint32) | (p[1].astype(np.uint32) << 8)
    return np.moveaxis((np.cumsum(v, axis=2) & 0xFFFF).astype(np.uint16), 0, -1)


def decode(path, base="es"):
    with np.load(path, allow_pickle=False) as z:
        b = undo(z[base])
        return {k: b if k == base else ((undo(z[k]).astype(np.int64) + b) & 0xFFFF).astype(np.uint16) for k in z.files}


def film(st, fr, a, b):
    st = sorted(st, key=lambda s: s["R"])
    x, xr = np.log(fr), np.log([s["R"] for s in st])
    X, Y = (np.array([s[k] for s in st]) for k in (a, b))
    f = np.interp(x, xr, X / Y - 1)
    return [100 * v for v in (f.mean(), np.interp(x, xr, X).mean() / np.interp(x, xr, Y).mean() - 1, f[HORIZON + 1:].mean(), f[HORIZON], X[0] / Y[0] - 1)]


def main(d):
    d = Path(d)
    print("1. energy at 14.149 r_g: F_bol/F0, int(em - abs)/F0, max depth error, int|residual|/F0  2. uniform bound > 1e6 K")
    for f in sorted((d / "profiles" / "bench").glob("*.npz")):
        z = np.load(f)
        F0 = float(z["F0"])
        net = z["Em"] - z["Ab"]
        row = "  %-20s %.5f %.5f %.1e %.1e" % (f.stem, float((z["wn"] * z["Fnu"]).sum()) / F0, np.trapezoid(net, z["m"]) / F0,
                                              np.max(np.abs(z["F"] - z["F_target"])) / F0, np.trapezoid(np.abs(net - z["q"]), z["m"]) / F0)
        if f.stem.endswith("uniform"):
            hot = (z["q"] / (A * z["rho"])) ** 2 > 1e6
            t = z["tau_es"][hot]
            row += "  | mass %.2e, tau_es %.1e-%.3g" % (float((hot * np.gradient(z["mu"])).sum()), t.min(), t.max())
        print(row)
    fr = np.loadtxt(d / "tables" / "frames.txt")
    print("3. film (percent): frame mean, integrated, strict interior, horizon, last")
    for f in sorted((d / "tables").glob("film-*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        print("  %-24s E0/P0 %s | E/P %s | Enew/E0 %s" % (f.stem[5:], *(" ".join("%+.3f" % v for v in film(s["states"], fr, *k)) for k in (
            ("sum_E0", "sum_P0"), ("sum_E_new", "sum_P_new"), ("sum_E_new", "sum_E0")))))
    print("4. V/E - 1 (percent): prescribed; per-repeat estimates from the rays; mean")
    for f in sorted((d / "vsample").rglob("*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        est = []
        for rep in s["repeats"]:
            tot = 0.0
            for h, e in s["strata"].items():
                rr = [r for r in rep["rays"] if r["stratum"] == h]
                if rr:
                    c = np.clip([r["E_new"] / r["E0"] if r["E0"] > 0 else 0.0 for r in rr], 0, 1.5)
                    q = np.array([r["V_new"] / r["V_old"] for r in rr])
                    tot += e["control_total"] + e["V0_share"] * s["V0_total"] * float((q - c).mean())
            est.append(100 * (tot / s["E_new_total"] - 1))
        print("  %-5s %-12s %-7s %+.3f -> %s | %+.3f" % (s["tag"], s["case"], s["state"], s["V0/E0-1"], " ".join("%+.3f" % v for v in est), np.mean(est)))
    print("5. display: sphere over 1 / 3 / 10 codes")
    w = np.cos((0.5 - (np.arange(H) + 0.5) / H) * math.pi)
    w = np.repeat((w / (w.sum() * W))[:, None], W, axis=1)
    for p in sorted((d / "analysis").glob("compact-rgb16-*.npz")):
        F = decode(p)
        for a, b in (("es_skinrho", "es_skin"), ("es_skinramp", "es_skin"), ("es_skinrho", "es_skinramp"), ("es_skinmurho", "es_skinmu"), ("es_skinmurho", "es_skinmuramp")):
            q = np.max(np.abs(F[a].astype(np.int32) - F[b].astype(np.int32)), -1)
            print("  %-26s %-13s vs %-14s %s" % (p.name, a, b, " / ".join("%.5f" % float((w * (q > 257 * k)).sum()) for k in (1, 3, 10))))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
