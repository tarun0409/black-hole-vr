"""SCIENCE-01/16 standalone reconstruction of the main numbers from the review bundle (NumPy only; no repository code).
  python reconstruct.py BUNDLE_DIR
  1. gas          from profiles/profile-*.npz (rho, T): occupation probabilities, partition sums and the charge root by bisection, against the stored ion fractions
  2. atmosphere   models A, B and C: free-free and H I bound-free opacity rebuilt from their formulas, the stored J_nu(m) and frequency cells: heating, cooling, Compton
                  exchange, photon number, int |cooling - q| dm / F0, emergent flux by an angle-resolved formal integral through both halves of the column
  3. film         E/P - 1, E/E0 and the increments over the 27,000 playback radii from the radius-binned light, on all radii and on the credible domain
  4. V            V/E - 1 per source from the paired draws and their probabilities, standard errors, paired differences
  5. display      solid-angle-weighted RGB16/257 fractions over 1, 3, 10 codes from the lossless checkpoints
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

KB, HP, C, MP, ME, KES = 1.380649e-23, 6.62607015e-34, 299792458.0, 1.67262192e-27, 9.1093837015e-31, 0.034
EV, A0, MC2 = 1.602176634e-19, 5.29177210903e-9, 9.1093837015e-31 * 299792458.0 ** 2
RY = 3.2898419602508e15
NUH, NUHE2 = RY / (1 + ME / MP), 4 * RY / (1 + ME / (4 * MP))
CHI, CHI1, CHI2 = HP * NUH / KB, 24.58738880 * EV / KB, HP * NUHE2 / KB
N = np.arange(1, 61.0)
HORIZON = 24975


def occupation(ne, T, nn, Z=1.0):
    ne, T, nn = (np.maximum(v, 1e-300)[:, None] for v in (ne, T, nn))
    a = 0.09 * ne ** (1 / 6) / np.sqrt(T)
    x = (1 + a) ** 3.15
    k = np.where(N <= 3, 1.0, 16 / 3 * N / (N + 1) ** 2)
    b = np.minimum(8.59e14 * Z ** 3 * ne ** (-2 / 3) * k / N ** 4, 1e12)
    f = 0.1402 * (x + 4 * a ** 3) * b ** 3 / (1 + 0.1285 * x * b ** 1.5)
    return f / (1 + f) * np.exp(-np.minimum(4 * math.pi / 3 * nn * (A0 * (N ** 2 / Z + 1)) ** 3, 700))


def gas(rho, T):
    """Charge root by bisection in ln n_e, occupation probabilities iterated to a fixed point."""
    M = rho * 1e-6 / MP
    ne, nn, t = 0.85 * M, np.zeros_like(M), T[:, None]
    ex = lambda e: np.exp(-np.minimum(e / t, 700))
    lam3 = 2e-6 * (2 * math.pi * ME * KB * T / HP ** 2) ** 1.5
    e1 = np.array([0, 19.81961, 20.61577, 20.96409, 21.21802]) * EV / KB
    for _ in range(80):
        w, w2 = occupation(ne, T, nn), occupation(ne, T, nn, 2.0)
        gH, g2 = 2 * N ** 2 * w * ex(CHI * (1 - 1 / N ** 2)), 2 * N ** 2 * w2 * ex(CHI2 * (1 - 1 / N ** 2))
        U1 = (np.array([1, 3, 1, 9, 3]) * w[:, [0, 1, 1, 1, 1]] * ex(e1)).sum(1) + (4 * N[2:] ** 2 * w[:, 2:] * ex(CHI1 - CHI / N[2:] ** 2)).sum(1)
        UH, U2 = gH.sum(1), g2.sum(1)
        SH, S1, S2 = (lam3 * r * np.exp(-np.minimum(c / T, 690)) for r, c in ((1 / UH, CHI), (U2 / U1, CHI1), (1 / U2, CHI2)))
        lo, hi = np.log(M) - 60, np.log(0.85 * M)
        for _ in range(70):
            l = 0.5 * (lo + hi)
            e = np.exp(l)
            h, a, b = SH / e, S1 / e, S1 / e * S2 / e
            f = 0.7 * M * h / (1 + h) + 0.075 * M * (a + 2 * b) / (1 + a + b) > e
            lo, hi = np.where(f, l, lo), np.where(f, hi, l)
        new = np.exp(0.5 * (lo + hi))
        d, ne = np.max(np.abs(new / ne - 1)), new
        nn = 0.7 * M / (1 + SH / ne)
        if d < 1e-11:
            break
    h, a, b = SH / ne, S1 / ne, S1 / ne * S2 / ne
    return {"M": M, "ne": ne, "HI": nn, "HII": 0.7 * M * h / (1 + h), "HeII": 0.075 * M * a / (1 + a + b), "HeIII": 0.075 * M * b / (1 + a + b), "gH": gH, "UH": UH}


def sigma(nu):
    """H I bound-free, 60 levels (cm^2)."""
    out = np.zeros((60, nu.size))
    for n in range(1, 61):
        u = nu * n * n / NUH - 1
        k = u >= 0
        v, z = np.maximum(u[k], 1e-12), n * (1 + u[k])
        if n == 1:
            e = np.sqrt(v)
            out[0, k] = 6.30431e-18 * (1 + v) ** -4 * np.exp(4 - 4 * np.arctan(e) / e) / -np.expm1(-2 * math.pi / e)
        else:
            g = 1 + 0.1728 * (u[k] - 1) / z ** (2 / 3) - 0.0496 * (u[k] ** 2 + 4 * u[k] / 3 + 1) / z ** (4 / 3)
            out[n - 1, k] = 2.815e29 * np.maximum(g, 0) / (n ** 5 * nu[k] ** 3)
    return out


def atmosphere(f, model):
    z = np.load(f)
    m, dm, rho, T, J, q, nu, h, F0, Teff = (z[k] for k in ("m", "dm", "rho", "T", "J", "q", "nu", "ln_width", "F0", "Teff"))
    if model == "A":
        M = rho * 1e-6 / MP
        ne, z2, kes = 0.85 * M, M, np.full(M.size, KES)
        dev = 0.0
    else:
        p = gas(rho, T)
        M, ne, z2 = p["M"], p["ne"], p["HII"] + p["HeII"] + 4 * p["HeIII"]
        kes = KES * ne / (0.85 * M)
        dev = max(np.max(np.abs(p["HII"] / (0.7 * M) - z["HII"])), np.max(np.abs(p["HeIII"] / (0.075 * M) - z["HeIII"])), np.max(np.abs(kes / z["kappa_es"] - 1)))
    if model == "D":
        print("  %-38s ion fractions and n_e against stored %.0e (He opacity not rebuilt here)" % (f.stem[8:], dev))
        return
    x = HP * nu[None] / (KB * T[:, None])
    k = (3.7e8 * T ** -0.5 * ne * z2)[:, None] * nu[None] ** -3.0
    if model == "C":
        k = k + ((p["HI"] / p["UH"])[:, None] * p["gH"]) @ sigma(nu)
    ka = k * (0.1 / (rho * 1e-3))[:, None] * -np.expm1(-x)
    bn = 2 * HP * nu ** 3 / C ** 2
    B = np.where(x < 690, bn / np.expm1(np.minimum(x, 700)), 0)
    y, n, ths, w = nu * HP / (KB * Teff), J / bn, KB * Teff / MC2, nu * h
    a, c = n[:, :-1], n[:, 1:]
    P = ths * (y[1:] * y[:-1]) ** 2 * (c * (1 + a) + (c - a) / np.expm1(np.minimum(np.diff(y)[None] * Teff / T[:, None], 700)))
    K = np.diff(np.pad(P, ((0, 0), (1, 1))), axis=1) / (y ** 3 * h)
    s = 4 * math.pi * w
    em, ab, cc = (ka * B * s).sum(1), (ka * J * s).sum(1), kes * (bn * K * s).sum(1)
    chi = ka + kes[:, None]
    S = (ka * B + kes[:, None] * (J + bn * K)) / chi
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
    print("  %-38s ions %.0e  emergent/F0-1 %+.1e  int|res|/F0 %.1e  C %+.5f |C| %.5f  photons %.0e  T %.4g-%.3g  min J %.0e" % (
        f.stem[8:], dev, flux / F0 - 1, I(np.abs(em - ab + cc - q)), I(cc), I(np.abs(cc)), num.max(), T.min(), T.max(), J.min()))


def row(R, fr, a, b):
    x, xr, o = np.log(fr), np.log(R), np.argsort(R)
    g = lambda v: np.interp(x, xr[o], v[o])
    f = g(a / b)
    return "%.4f %.4f %.4f %.4f %.4f %.4f" % (a[0] / b[0], f.mean(), g(a).mean() / g(b).mean(), f[HORIZON + 1:].mean(), f[HORIZON], a[-1] / b[-1])


def se(v):
    v = np.array(v)
    return "%+.3f +- %.3f" % (v.mean(), v.std(ddof=1) / math.sqrt(v.size))


def undo(p):
    v = p[0].astype(np.uint32) | (p[1].astype(np.uint32) << 8)
    return np.moveaxis((np.cumsum(v, axis=2) & 0xFFFF).astype(np.uint16), 0, -1)


def main(d):
    d = Path(d)
    print("1-2. gas and atmosphere")
    for f in sorted((d / "profiles").glob("profile-*.npz")):
        atmosphere(f, f.stem.split("-uniform-")[-1].split("-ramp-")[-1].split("-rho-")[-1][0])
    fr = np.loadtxt(d / "tables/frames.txt")
    dom = json.loads((d / "tables/coverage16.json").read_text(encoding="utf-8"))["domains"]
    print("3. film: opening, frame mean, integrated, strict interior, horizon frame, last")
    for f in sorted((d / "film").glob("*.npz")):
        z = np.load(f)
        c = np.sqrt(z["edges"][1:] * z["edges"][:-1])
        tags = [str(t) for t in z["tags"]]
        for nm, s in (("all radii", np.ones(c.size, bool)), ("credible", (c >= dom[f.stem]["credible"][0]) & (c <= dom[f.stem]["credible"][1]))):
            L = z["light"][..., s].sum(-1)                                     # state, (P, E), source
            for k, t in enumerate(tags):
                print("  %-12s %-9s %-11s E/P %s | E/E0 %s" % (f.stem, nm, t, row(z["R"], fr, L[:, 1, k], L[:, 0, k]), row(z["R"], fr, L[:, 1, k], L[:, 1, 0])))
    print("4. V/E - 1 (percent)")
    by = {}
    for f in sorted((d / "vsample").glob("*.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        e = {}
        for t in s["tags"]:
            v = 0.0
            for h, x in s["strata"].items():
                r = [q for q in s["rays"] if q["stratum"] == h]
                g = lambda k: np.array([q[k] for q in r])
                E, V = np.array([q["E"][t] for q in r]), np.array([q["V"][t] for q in r])
                c = np.clip(np.divide(E, g("E0"), out=np.zeros(E.size), where=g("E0") > 0), 0, 1.5)
                v += x["known"][t] + ((g("w") * V - g("w") * g("V0") * c) / g("p")).mean()
            e[t] = 100 * (v / s["E_total"][t] - 1)
        by.setdefault(s["case"] + " " + s["state"], []).append(e)
    for k, v in by.items():
        print("  %-20s" % k, " | ".join("%s %s" % (t, se([e[t] for e in v])) for t in v[0]))
        for a, b in (("uniform-B", "uniform-A"), ("uniform-C", "uniform-B"), ("uniform-C", "uniform-A")):
            print("  %-20s" % "", a, "minus", b, se([e[a] - e[b] for e in v]))
    print("5. display: sphere over 1 / 3 / 10 codes")
    H, W = 1024, 2048
    w = np.cos((0.5 - (np.arange(H) + 0.5) / H) * math.pi)
    w = np.repeat((w / (w.sum() * W))[:, None], W, axis=1)
    for p in sorted((d / "analysis").glob("compact-rgb16-*.npz")):
        with np.load(p) as z:
            b = undo(z["es"]).astype(np.int64)
            F = {k: b if k == "es" else (undo(z[k]).astype(np.int64) + b) & 0xFFFF for k in z.files}
        for a, c in (("es_skinC", "es_skin"), ("es_skinB", "es_skinA"), ("es_skinC", "es_skinB"), ("es_skinC", "es_skinA"), ("es_skinD", "es_skinC"), ("es_skinMC", "es_skinC"), ("es_skinX", "es_skinC")):
            q = np.max(np.abs(F[a] - F[c]), -1)
            print("  %-26s %-10s vs %-10s %s" % (p.name, a, c, " / ".join("%.5f" % float((w * (q > 257 * k)).sum()) for k in (1, 3, 10))))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
