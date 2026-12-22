"""SCIENCE-01/16 estimate of what the hydrogen lines would do to the observed continuum bands (no line enters any solved state).

Fixed solved structure (T, rho, populations, continuum source) of one state; the Balmer to n = 7 series (lower levels 2-7, upper to 40) are added as pure LTE absorption with
the quasi-static Holtsmark wing of a hydrogen line, protons and electrons counted (Hubeny, Hummer & Lanz 1994 form; X_ij = 5.5e-5 (i j)^4/(j^2 - i^2) Angstrom per field unit,
F0 = 1.25e-9 n_e^(2/3)):  S(beta) = min[plateau, 1.5 (2) beta^-5/2], normalised to unit area, plus a Doppler core; oscillator strengths from Kramers' formula with the Menzel-Pekeris
bound-bound factor, times the occupation probability of the upper level. Orbital and turbulent motion are not included (they redistribute, they do not remove, equivalent width).
  bands OUT CASE LAW MODEL R[,R...]     band ratio with lines over without, at g = 1, 4.4, 7 and u = 0.5; 'thermal' lines radiate B(T) of their layer"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science16_solve as S  # noqa: E402

I, A, C_L = S.I, S.A, S.C_L


def f_osc(i, j):
    """Absorption oscillator strength i -> j: Kramers times 1 - 0.1728 (1 + x)/(1 - x)^(2/3)/i^(2/3)..., x = (i/j)^2 (Menzel & Pekeris). Exact H-alpha 0.6407, H-beta 0.1193, Brackett-alpha 1.038."""
    x = (i / j) ** 2
    kr = 32 / (3 * math.pi * math.sqrt(3)) * i / j ** 3 / (1 - x) ** 3
    g = 1 - 0.1728 * (1 + x) / ((1 - x) * i) ** (2 / 3) - 0.0496 * (1 - 4 / 3 * x + x * x) / ((1 - x) * i) ** (4 / 3)
    return kr * g


def line_opacity(col, p, lam_nm, lower=range(2, 8), top=40):
    """Line absorption per mass without the stimulated factor (D, L), m^2/kg."""
    lam = np.asarray(lam_nm) * 10.0                                           # Angstrom
    F0 = 1.25e-9 * p["ne"] ** (2 / 3)
    out = np.zeros((col.T.size, lam.size))
    w = I.occupation(np.arange(1, top + 1), p["ne"], col.T, 1.0, p["HI"])
    b = np.sqrt(2 * I.KB * col.T / I.MP) / C_L
    for i in lower:
        ni = p["HI"] / p["UH"] * p["gH"][:, i - 1]
        for j in range(i + 1, top + 1):
            l0 = C_L / (I.NU_H * (1 / i ** 2 - 1 / j ** 2)) * 1e10
            if l0 < 0.8 * lam.min() or l0 > 1.25 * lam.max():
                continue
            X = 5.5e-5 * (i * j) ** 4 / (j * j - i * i)
            sc = (F0 * X)[:, None]                                            # Angstrom per unit beta
            be = np.abs(lam - l0) / sc
            bc = 2.5                                                          # plateau to beta = 2.5, then 3 beta^-5/2: area 2 (h bc + 2 h bc/3 ...) normalised below
            prof = np.where(be < bc, bc ** -2.5, np.maximum(be, bc) ** -2.5) / (2 * (bc ** -1.5 + bc ** -1.5 / 1.5))
            dop = (b * l0)[:, None]
            core = np.exp(-np.minimum((lam - l0) ** 2 / dop ** 2, 700)) / (math.sqrt(math.pi) * dop)
            phi = np.where(sc * bc > dop, prof / sc, np.maximum(core, prof / sc))
            # cross-section per lower atom: pi e^2/(m c) f phi_nu = 0.02654 cm^2 Hz f, phi_nu = phi_lambda lambda^2/c
            out += (ni * w[:, j - 1] * 0.1 / (col.rho * 1e-3))[:, None] * 0.02654 * f_osc(i, j) * phi * lam ** 2 / (C_L * 1e10)
    return out


def bands(out, case, law, model, rs):
    import science13_source as SO
    l_, c_, _ = SO.cmf()
    for r in rs:
        col = S.state(case, r, model, law)
        e = {"case": case, "law": law, "model": model, "r": r, "bands": {}}
        for g in (1.0, 4.4, 7.0):
            lam = np.arange(360.0, 830.0, 0.25) * g
            chi, Sv, ka, _, _, p, ks = S.spectrum(col, lam, parts=True)
            nu = C_L / (lam * 1e-9)
            kl = line_opacity(col, p, lam) * -np.expm1(-I.H_PL * nu[None, :] / (I.KB * col.T[:, None]))
            B = A.planck_nu(nu[None, :], col.T[:, None])
            y = np.interp(lam / g, l_, c_[:, 1]) / (lam * 1e-9) ** 2
            f = lambda ch, sr: A.formal({"tau": S.cum_tau(col, ch).T, "S": sr.T}, np.array([0.5]))[:, 0]
            a, b = f(chi, Sv), f(chi + kl, (chi * Sv + kl * B) / (chi + kl))
            e["bands"][f"{g:g}"] = {"with_over_without": float((b * y).sum() / (a * y).sum()), "deepest": float((b / a).min()), "highest": float((b / a).max())}
        S.write(Path(out) / f"lines-{case}-{law}-{model}-{r:.6g}.json", e)
        print("LINES", case, law, model, "r %.5g" % r, {k: round(v["with_over_without"], 4) for k, v in e["bands"].items()}, {k: (round(v["deepest"], 3), round(v["highest"], 3)) for k, v in e["bands"].items()}, flush=True)


if __name__ == "__main__":
    print({f"{i}-{j}": round(f_osc(i, j), 4) for i, j in ((2, 3), (2, 4), (2, 5), (3, 4), (4, 5), (5, 6))})
    bands(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], [float(x) for x in sys.argv[6].split(",")])
