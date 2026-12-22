"""SCIENCE-01/15 standalone reconstruction of the main numbers from the review bundle (NumPy only; no repository code).
  python reconstruct.py BUNDLE_DIR
  1. atmosphere  from profiles/bench/*.npz (T, rho, J_nu, cells, weights): free-free and Compton rates rebuilt from their formulas, photon number, the
                 residual int |cooling - q| dm / F0, the exchange against its analytic moment, the angle-resolved surface flux of the stored field
  2. V (/14)     the reviewer's direct estimator on the /14 draws: /14 path; converged path with the /14 table reading; both repaired
  3. V (/15)     V/E - 1 per heating law from the paired draws and their probabilities, with standard errors and paired differences
  4. film        E/P - 1, E/E0 and P/P0 over the 27,000 playback radii from the state sums
  5. display     solid-angle-weighted RGB16/257 fractions over 1, 3, 10 codes from the lossless checkpoints
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

KB, HP, C, MP, KES = 1.380649e-23, 6.62607015e-34, 299792458.0, 1.67262192e-27, 0.034
MC2 = 9.1093837015e-31 * C * C
HORIZON = 24975
LAWS = ("uniform", "rho", "ramp")


def kff(nu, rho, T):
    rc, mp = rho * 1e-3, MP * 1e3
    return 3.7e8 * T ** -0.5 * 0.85 * (rc / mp) ** 2 * nu ** -3 * -np.expm1(-HP * nu / (KB * T)) / rc * 0.1


def atmosphere(f):
    z = np.load(f)
    m, dm, rho, T, J, q, nu, w, y, F0, Teff = (z[k] for k in ("m", "dm", "rho", "T", "J", "q", "nu", "weights", "y", "F0", "Teff"))
    x = HP * nu[None] / (KB * T[:, None])
    ka = kff(nu[None], rho[:, None], T[:, None])
    bn = 2 * HP * nu ** 3 / C ** 2
    B = np.where(x < 690, bn / np.expm1(np.minimum(x, 700)), 0)
    n, h, ths = J / bn, math.log(y[1] / y[0]), KB * Teff / MC2
    a, c = n[:, :-1], n[:, 1:]
    P = ths * (y[1:] * y[:-1]) ** 2 * (c * (1 + a) + (c - a) / np.expm1(np.minimum(np.diff(y)[None] * Teff / T[:, None], 700)))
    P = np.pad(P, ((0, 0), (1, 1)))
    K = np.diff(P, axis=1) / (y ** 3 * h)
    s = 4 * math.pi * w
    em, ab, cc = (ka * B * s).sum(1), (ka * J * s).sum(1), KES * (bn * K * s).sum(1)
    mom = KES / MC2 * (s * J * (4 * KB * T[:, None] - HP * nu * (1 + n))).sum(1)
    chi = ka + KES
    S = (ka * B + KES * J + KES * bn * K) / chi                                          # emergent flux: formal integral of the stored field's source
    dt = 0.5 * (chi[1:] + chi[:-1]) * np.diff(m)[:, None]
    tau = np.vstack([np.zeros(nu.size), np.cumsum(dt, 0)])
    tt, ss = np.vstack([tau, 2 * tau[-1] - tau[-2::-1]]), np.vstack([S, S[-2::-1]])
    X, W = np.polynomial.legendre.leggauss(16)
    flux = 0.0
    for u, wu in zip(0.5 * (X + 1), 0.5 * W):
        d = np.diff(tt, axis=0) / u
        e0, e1 = np.exp(-np.minimum(tt[:-1] / u, 700)), np.exp(-np.minimum(tt[1:] / u, 700))
        with np.errstate(all="ignore"):
            b = np.where(d > 1e-6, (e0 - e1 * (1 + d)) / np.where(d > 1e-6, d, 1), 0.5 * d * e0)
        flux += 2 * math.pi * u * wu * float((w * (ss[:-1] * (e0 - e1) + np.diff(ss, axis=0) * b).sum(0)).sum())
    num = np.abs((y ** 3 * h * K).sum(1)) / (y ** 3 * h * np.abs(K)).sum(1)
    I = lambda v: float((v * dm).sum() / F0)
    print("  %-20s emergent/F0-1 %+.1e  int|res|/F0 %.1e  C %+.4f |C| %.4f |C-moment| %.4f  photons %.0e  Tmax %.3g  min J %.0e" % (
        f.stem, flux / F0 - 1, I(np.abs(em - ab + cc - q)), I(cc), I(np.abs(cc)), I(np.abs(cc - mom)), num.max(), T.max(), J.min()))


def se(v):
    v = np.array(v)
    return "%+.3f +- %.3f" % (v.mean(), v.std(ddof=1) / math.sqrt(v.size))


def film(st, fr, a, b):
    st = sorted(st, key=lambda s: s["R"])
    x, xr = np.log(fr), np.log([s["R"] for s in st])
    X, Y = (np.array([s[k] for s in st]) for k in (a, b))
    f = np.interp(x, xr, X / Y - 1)
    return " ".join("%+.3f" % (100 * v) for v in (f.mean(), np.interp(x, xr, X).mean() / np.interp(x, xr, Y).mean() - 1, f[HORIZON + 1:].mean(), f[HORIZON], X[0] / Y[0] - 1))


def undo(p):
    v = p[0].astype(np.uint32) | (p[1].astype(np.uint32) << 8)
    return np.moveaxis((np.cumsum(v, axis=2) & 0xFFFF).astype(np.uint16), 0, -1)


def main(d):
    d = Path(d)
    print("1. atmosphere, 14.149 r_g")
    for f in sorted((d / "profiles/bench").glob("*.npz")):
        atmosphere(f)
    print("2. /14 draws, V/E - 1 (percent): rho | ramp, direct with the /14 path, path repaired, path and table reading repaired")
    R = json.loads((d / "clarifications/clarifications14.json").read_text(encoding="utf-8"))["V"]
    for k in sorted(k for k in R if not k.endswith("population")):
        case, state = k.rsplit("-", 1)
        s = {t: json.loads((d / f"v14/draws-{case}-{state}-{t}.json").read_text(encoding="utf-8")) for t in ("rho", "ramp")}
        out = {}
        for rep in range(4):
            new, lnS = (json.loads((d / f"v14/{n}-{case}-{state}-{rep}.json").read_text(encoding="utf-8"))["rays"] for n in ("redo", "redo-lnS"))
            for t in s:
                o14, path, conv = 0.0, 0.0, 0.0
                for h, e in s[t]["strata"].items():
                    j = [i for i, r in enumerate(new) if r["stratum"] == h]
                    old = [s[t]["repeats"][rep][i] for i in j]
                    c = np.clip([r["E_new"] / r["E0"] if r["E0"] > 0 else 0 for r in old], 0, 1.5)
                    V0 = np.array([new[i]["V0"] for i in j])
                    Vh = e["V0_share"] * s[t]["V0_total"]
                    o14 += e["control_total"] + Vh * (np.array([r["V_new"] for r in old]) / V0 - c).mean()
                    path += e["control_total"] + Vh * (np.array([lnS[i]["V_new_" + t] for i in j]) / V0 - c).mean()
                    conv += e["control_total"] + Vh * (np.array([new[i]["V_new_" + t] for i in j]) / V0 - c).mean()
                out.setdefault(t + " /14 path", []).append(100 * (o14 / s[t]["E_new_total"] - 1))
                out.setdefault(t + " path only", []).append(100 * (path / s[t]["E_new_total"] - 1))
                out.setdefault(t + " repaired", []).append(100 * (conv / s[t]["E_new_total"] - 1))
        print("  %-20s" % k, " | ".join("%s %s" % (a, se(v)) for a, v in out.items()))
    print("3. /15 V/E - 1 (percent), paired draws")
    by = {}
    for f in sorted((d / "vsample").glob("*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        e = {}
        for law in LAWS:
            t = 0.0
            for h, x in s["strata"].items():
                g = lambda k: np.array([r[k] for r in s["rays"] if r["stratum"] == h])
                c = np.clip(np.divide(g("E_" + law), g("E0"), out=np.zeros(g("E0").size), where=g("E0") > 0), 0, 1.5)
                t += x["known"][law] + ((g("w") * g("V_" + law) - g("w") * g("V0") * c) / g("p")).mean()
            e[law] = 100 * (t / s["E_total"][law] - 1)
        by.setdefault(s["case"] + " " + s["state"], []).append(e)
    for k, v in by.items():
        print("  %-20s" % k, " | ".join("%s %s" % (law, se([e[law] for e in v])) for law in LAWS), "| uniform-ramp", se([e["uniform"] - e["ramp"] for e in v]))
    fr = np.loadtxt(d / "tables/frames.txt")
    print("4. film (percent): frame mean, integrated, strict interior, horizon, last")
    for f in sorted((d / "tables").glob("state-*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))["states"]
        print("  %-22s E/P %s | E/E0 %s | P/P0 %s" % (f.stem[6:], film(s, fr, "sum_E_new", "sum_P_new"), film(s, fr, "sum_E_new", "sum_E0"), film(s, fr, "sum_P_new", "sum_P0")))
    if not list((d / "analysis").glob("compact-rgb16-*.npz")):
        return
    print("5. display: sphere over 1 / 3 / 10 codes")
    H, W = 1024, 2048
    w = np.cos((0.5 - (np.arange(H) + 0.5) / H) * math.pi)
    w = np.repeat((w / (w.sum() * W))[:, None], W, axis=1)
    for p in sorted((d / "analysis").glob("compact-rgb16-*.npz")):
        with np.load(p) as z:
            b = undo(z["es"]).astype(np.int64)
            F = {k: b if k == "es" else (undo(z[k]).astype(np.int64) + b) & 0xFFFF for k in z.files}
        for a, c in (("es_skinU", "es_skin"), ("es_skinU", "es_skinM"), ("es_skinR", "es_skinM"), ("es_skinR", "es_skin14rho"), ("es_skinmuU", "es_skinmuM")):
            q = np.max(np.abs(F[a] - F[c]), -1)
            print("  %-26s %-11s vs %-13s %s" % (p.name, a, c, " / ".join("%.5f" % float((w * (q > 257 * k)).sum()) for k in (1, 3, 10))))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
