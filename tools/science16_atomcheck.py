"""SCIENCE-01/16 independent checks of the atomic physics in tools/science16_ion.py -> OUT/atomic.json.
  exact hydrogenic cross-sections by the Burgess (1965) recurrence against the Gaunt factors used; the occupation probability against a direct integral of the
  Holtsmark distribution; He I: hydrogenic n = 2 and n = 3 against the Opacity Project fits; the LTE inverse of bound-free absorption by the Milne relation against
  kappa B; charge balance by an independent bisection; the level cut-off of the /15 hydrogen estimate; truncation and suppression of high levels.
  python tools/science16_atomcheck.py OUT"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science16_ion as I  # noqa: E402

# Opacity Project fits of the He I n = 3 terms (SYNSPEC HEPHOT): g, FL0, XFITM, A, B, COEF 1-4
HE1_N3 = {"3 1S": (1, (-9.139e-01, 9.233e-01, 1.36313, -2.13263, 1.174, -1.638, -2.831e-01, -3.281e-02)), "3 3S": (3, (-8.622e-01, 1.076, 1.25389, -2.04057, 9.031e-01, -1.157, -7.151e-01, 1.832e-01)),
          "3 1D": (5, (-9.538e-01, 9.586e-01, 1.83599, -4.58608, 1.258, -3.442, -4.731e-01, -9.522e-02)), "3 3D": (15, (-9.537e-01, 9.585e-01, 1.74181, -4.41218, 1.267, -3.417, -5.038e-01, -1.797e-02)),
          "3 1P": (3, (-9.578e-01, 1.041, 2.23543, -3.87960, 1.431, -2.511, -3.710e-01, -1.933e-01)), "3 3P": (9, (-9.352e-01, 1.144, 1.86467, -3.07110, 1.455, -2.254, -4.795e-01, 6.872e-02))}


def burgess(n, u):
    """Exact nonrelativistic cross-section of hydrogen level n (statistical average over l), cm^2, at u = nu/nu_n - 1 > 0: bound-free radial integrals by the
    recurrence of Burgess (1965, Mem. RAS 69, 1). kappa^2 = u/n^2 is the electron energy in Rydberg."""
    k = math.sqrt(u) / n
    k2 = k * k
    q = 1 + n * n * k2
    lg = 0.5 * math.log(math.pi / 2) + math.log(8 * n) - math.lgamma(2 * n) + n * math.log(4 * n) - 0.5 * math.log(-math.expm1(-2 * math.pi / k)) + (2 * n - 2 / k * math.atan(n * k)) - (n + 2) * math.log(q) - 2 * n
    # G[(l, l')] relative to exp(lg)
    G = {(n - 1, n): 1.0}
    if n >= 2:
        G[(n - 2, n - 1)] = (2 * n - 1) * q * n
        G[(n - 1, n - 2)] = q / (2 * n)
    if n >= 3:
        G[(n - 2, n - 3)] = (2 * n - 1) * (4 + (n - 1) * q) * G[(n - 1, n - 2)]      # the general relation below at l = n - 1
    for l in range(n - 1, 1, -1):                                               # l' = l - 1 above
        G[(l - 2, l - 1)] = (4 * n * n - 4 * l * l + l * (2 * l - 1) * q) * G[(l - 1, l)] - 4 * n * n * (n * n - l * l) * (1 + (l + 1) ** 2 * k2) * G[(l, l + 1)]
    for l in range(n - 2, 1, -1):                                               # l' = l - 1 below
        G[(l - 1, l - 2)] = (4 * n * n - 4 * l * l + l * (2 * l + 1) * q) * G[(l, l - 1)] - 4 * n * n * (n * n - (l + 1) ** 2) * (1 + l * l * k2) * G[(l + 1, l)]
    s = 0.0
    for (l, m), g in G.items():
        if l < 0 or m < 0:
            continue
        lp = math.lgamma(n + l + 1) - math.lgamma(n - l) + sum(math.log(1 + j * j * k2) for j in range(m + 1)) + 2 * (l - n) * math.log(2 * n) + 2 * lg
        s += max(l, m) * q * g * g * math.exp(lp)                               # (2l + 1) weight cancels the 1/(2l + 1)
    return 4 * math.pi / 3 / 137.035999084 * I.A0 ** 2 * n * n * s / n ** 2      # average over n^2 orbital states


def holtsmark_q(beta):
    """Q(beta) = int_0^beta H: Holtsmark's distribution by direct integration."""
    x = np.linspace(0, 12, 12001)[1:]
    f = np.exp(-x ** 1.5)
    b = np.linspace(0, beta, 401)
    H = np.array([2 * v / math.pi * np.trapezoid(f * x * np.sin(v * x), x) if v > 0 else 0.0 for v in b])
    return float(np.trapezoid(H, b))


def bisect_ne(rho, T, lv):
    """The charge root found again with the occupation probabilities re-evaluated at every trial electron density."""
    N = rho * 1e-6 / I.MP

    def f(ne):
        nn = 0.0
        for _ in range(60):
            gH, g1, g2 = lv.weights(np.array([ne]), np.array([T]), np.array([nn]))
            SH, S1, S2 = (float(I.saha(np.array([T]), a, b, c)[0]) for a, b, c in ((gH.sum(-1), 1.0, I.CHI_H), (g1.sum(-1), g2.sum(-1), I.CHI_HE1), (g2.sum(-1), 1.0, I.CHI_HE2)))
            new = I.X_H * N * ne / (ne + SH)
            if abs(new - nn) < 1e-14 * N:
                break
            nn = new
        den = ne * ne + S1 * ne + S1 * S2
        return I.X_H * N * SH / (ne + SH) + I.N_HE * N * (S1 * ne + 2 * S1 * S2) / den - ne
    a, b = math.log(1e-60), math.log(2 * N)
    for _ in range(120):
        m = 0.5 * (a + b)
        a, b = (m, b) if f(math.exp(m)) > 0 else (a, m)
    return math.exp(0.5 * (a + b))


def milne(T, n, nus):
    """Free-bound emissivity into level n of hydrogen per n_e n_p (cm^5 W m^-2 Hz^-1 sr^-1) from the Milne relation and a Maxwellian, against kappa B from Saha."""
    s = np.array([float(I.sigma_h(n, v)[0, 0]) for v in nus])
    E = I.H_PL * (nus - I.NU_H / n ** 2)
    v = np.sqrt(2 * E / I.ME)
    gn = 2 * n * n
    sfb = gn / 1.0 * (I.H_PL * nus) ** 2 / (I.ME * I.C_L * v) ** 2 * s                    # sigma_fb = (g_n/g_+)(h nu)^2/(m_e c v)^2 sigma_bf   (g_e = 2: per free state)
    f = 4 * math.pi * (I.ME / (2 * math.pi * I.KB * T)) ** 1.5 * v ** 2 * np.exp(-E / (I.KB * T))
    j = 1e4 / (4 * math.pi) * sfb * v * 100 * f * I.H_PL * nus * I.H_PL / (I.ME * v)
    pop = gn / 2 * (I.H_PL ** 2 / (2 * math.pi * I.ME * I.KB * T)) ** 1.5 * 1e6 * np.exp(I.CHI_H / n ** 2 / T)      # n_n/(n_e n_p), cm^3
    x = I.H_PL * nus / (I.KB * T)
    kB = pop * s * -np.expm1(-x) * I.A.planck_nu(nus, T)
    return j / kB


def main(out):
    res = {"constants": {"nu_H_Hz": I.NU_H, "chi_H_eV": I.CHI_H * I.KB / I.EV, "chi_HeI_eV": I.CHI_HE1 * I.KB / I.EV, "chi_HeII_eV": I.CHI_HE2 * I.KB / I.EV, "kappa_es_ref": I.KES, "kappa_es_CODATA": I.KES_CODATA,
                          "ratio": I.KES / I.KES_CODATA, "kappa_ff_ratio_to_/13": float(np.max(np.abs(I.Continuum(np.geomspace(1e13, 1e17, 9)).parts(1e-7, 2e4, "A")[0]["ff"][0]
                                                                                                    * -np.expm1(-I.H_PL * np.geomspace(1e13, 1e17, 9) / I.KB / 2e4) / I.A.kappa_ff(np.geomspace(1e13, 1e17, 9), 1e-7, 2e4) - 1)))}}
    g = {}
    for n in (1, 2, 3, 4, 5, 6, 8, 10):
        for u in (1e-4, 0.1, 0.5, 1, 3, 10, 30, 100):
            ex = burgess(n, u)
            g.setdefault(str(n), {})[f"{u:g}"] = {"exact_cm2": ex, "used/exact-1": float(I.sigma_h(n, I.NU_H / n ** 2 * (1 + u))[0, 0] / ex - 1)}
    res["hydrogen_cross_sections"] = g
    res["holtsmark"] = {f"{b:g}": {"integral": holtsmark_q(b), "fit_w": float((lambda f: f / (1 + f))(0.1402 * b ** 3 / (1 + 0.1285 * b ** 1.5)))} for b in (0.3, 1, 2, 3, 5, 8, 15, 30)}
    he = {}
    for nm, lev, thr in (("n=2", [(x[1], x[3], x[4]) for x in I.HE1[1:]], I.NU_H / 4), ("n=3", [(gg, 3.28805e15 * 10 ** f[0], f) for gg, f in HE1_N3.values()], I.NU_H / 9)):
        n = int(nm[-1])
        for f in (1.12, 1.3, 1.8, 3.0):                                          # multiples of the hydrogen threshold, above every term's own threshold
            nu = thr * f * (1.05 if n == 2 else 1.0) * (1.35 if n == 2 else 1.2)
            op = sum(gg * float(I.fit_he1(ft, np.log10(nu / th))) for gg, th, ft in lev if nu >= th)
            he.setdefault(nm, {})[f"{I.C_L / nu * 1e9:.0f} nm"] = {"OP_g_sigma_Mb": op * 1e18, "hydrogenic_4n2_sigma_Mb": float(4 * n * n * I.sigma_h(n, nu)[0, 0] * 1e18), "ratio": float(4 * n * n * I.sigma_h(n, nu)[0, 0] / op)}
    res["helium_I_hydrogenic_over_OP"] = he
    res["milne_over_kappaB-1"] = {f"n={n} T={T:g}": float(np.max(np.abs(milne(T, n, I.NU_H / n ** 2 * np.array([1.0001, 1.1, 2.0, 5.0])) - 1))) for n in (1, 2, 3) for T in (8e3, 2e4, 1e5)}
    lv, ch = I.LEVELS, {}
    for rho in (1e-14, 1e-10, 4e-8, 1e-6, 3e-5):
        for T in (1500.0, 4000.0, 6895.0, 7457.0, 1e4, 2e4, 5e4, 1e6):
            a, b = float(I.populations(np.array([rho]), np.array([T]))["ne"][0]), bisect_ne(rho, T, lv)
            ch[f"{rho:g},{T:g}"] = {"n_e": a, "relative_difference": a / b - 1}
    res["charge_root"] = {"max_relative_difference": max(abs(x["relative_difference"]) for x in ch.values()), "rows": ch}
    # truncation and suppression
    t = {}
    for rho in (1e-10, 4e-8, 1e-6):
        for T in (7000.0, 1e4, 2e4, 4e4):
            r = {}
            for nm, l in (("hhl 60", I.LEVELS), ("hhl 40", I.Levels(40)), ("hhl 120", I.Levels(120)), ("ground", I.Levels(60, "ground")), ("cut 8", I.Levels(8, "cut")), ("cut 16", I.Levels(16, "cut")), ("cut 60", I.Levels(60, "cut"))):
                p = I.populations(np.array([rho]), np.array([T]), l)
                c = I.Continuum(I.C_L / np.array([360e-9, 550e-9, 2e-6, 5e-6]), l)
                q = c.opacity(np.array([rho]), np.array([T]), "C", p)[0][0]
                r[nm] = {"HI/H": float(p["HI"][0] / (I.X_H * p["N"][0])), "U_H": float(p["UH"][0]), "n_e/full": float(p["ne"][0] / (I.NE_FULL * p["N"][0])), "kappa_a 360,550 nm, 2,5 um": q.tolist()}
            t[f"rho {rho:g} T {T:g}"] = r
    res["level_model"] = t
    # the /15 estimate: hydrogenic, Gaunt factor 1, free-free of hydrogen and of the mixture
    chi = I.CHI_H
    e15 = {}
    for T in (23000.0, 34000.0, 49000.0):
        f = lambda N, lo: float(sum(2 * chi / T / n ** 3 * math.exp(chi / T / n ** 2) for n in range(lo, N + 1)))
        e15[f"{T:g}"] = {f"N={N}": {"550nm/H ff": f(N, 3), "2um/H ff": f(N, 5), "550nm/total ff": 0.7 * f(N, 3), "2um/total ff": 0.7 * f(N, 5)} for N in (10, 20, 30, 33, 34, 40, 60)}
    res["bf_over_ff_/15_estimate"] = e15
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "atomic.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1])
    print(json.dumps(r["constants"], indent=1))
    for n, e in r["hydrogen_cross_sections"].items():
        print("H n", n, "threshold %.3f Mb" % (e["0.0001"]["exact_cm2"] * 1e18), {u: "%+.4f" % x["used/exact-1"] for u, x in e.items()})
    print("Holtsmark", {b: (round(x["integral"], 4), round(x["fit_w"], 4)) for b, x in r["holtsmark"].items()})
    print("He I", {k: {w: round(x["ratio"], 3) for w, x in e.items()} for k, e in r["helium_I_hydrogenic_over_OP"].items()})
    print("Milne", {k: "%.1e" % v for k, v in r["milne_over_kappaB-1"].items()})
    print("charge root", r["charge_root"]["max_relative_difference"])
    for k, e in r["level_model"].items():
        print(k, {m: ("%.4g" % x["HI/H"], "%.4g" % x["U_H"], ["%.4g" % v for v in x["kappa_a 360,550 nm, 2,5 um"]]) for m, x in e.items()})
    print(json.dumps(r["bf_over_ff_/15_estimate"]["23000"]))
