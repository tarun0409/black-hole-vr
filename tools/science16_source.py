"""SCIENCE-01/16 spectral source and opacity tables of the matched controls, read by the film (tools/science13_film.Tables) and by the curved-ray V (tools/science16_vray).

  piece CASE R TAG[,TAG...]     TAG = LAW-MODEL: cached state (tools/science16_solve.state) -> SRC/pieces/CASE-TAG-R.npz
  assemble CASE TAG             -> SRC/TAG/CASE.npz and CASE-bands.npz (44 main radii, the 6 withheld radii of /13-/15)
  fine CASE TAG R[,R...]        the same table with more radii (their pieces are made here) -> SRC/TAGfine: the film error of the radial interpolation
Emitted wavelengths: 160 log-spaced points over 10-12,000 nm and both sides (1 +- 1e-7) of every continuum edge aligned in the solver, so the log-linear band integral of
tools/science13_source.band_table never interpolates across an edge. The prescribed control is tabulated on the same wavelengths. Besides S_nu(m) and the emergent intensity
the tables hold kappa_a(nu, m) (net of stimulated emission) and kappa_es(m) relative to 0.034 m^2/kg.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_source as SO  # noqa: E402
import science16_solve as S  # noqa: E402

SRC = S.BASE / "source"
LAM_EM = np.unique(np.concatenate([np.geomspace(10.0, 12000.0, 160), S.edge_pairs(10.0, 12000.0)]))
KEYS = ("I", "lnS", "lnk", "es", "T", "rho", "hii", "Teff", "F0", "m0", "tau0", "H", "Fbol_over_F0")
CORE = (7.05, 31.0)                                                          # model N was solved outside this range; inside it the model D state stands in (H- < 1e-3 there)


def piece(case, r, tags):
    st = S.structure(case, r)
    for tag in tags:
        law, model = tag.split("-")
        c = S.state(case, r, "D" if model == "N" and CORE[0] < r < CORE[1] else model, law)
        sp = S.spectrum(c, LAM_EM, parts=True)
        chi, Sv, ka, _, _, p, ks = sp
        I = S.emergent(c, LAM_EM, SO.U, sp)
        lm, x = np.log(c.m / c.m0), np.log(SO.MU_S)
        f = lambda v: np.interp(x, lm, v)
        out = {"I": I, "lnS": np.array([f(np.log(np.maximum(Sv[:, j], 1e-300))) for j in range(LAM_EM.size)]).astype(np.float32),
               "lnk": np.array([f(np.log(np.maximum(ka[:, j] / S.KES, 1e-300))) for j in range(LAM_EM.size)]).astype(np.float32), "es": f(ks[:, 0] / S.KES), "T": np.exp(f(np.log(c.T))), "rho": np.exp(f(np.log(c.rho))),
               "hii": f(p["HII"] / (S.I.X_H * p["N"])), "Teff": c.Teff, "F0": c.F0, "m0": c.m0, "tau0": st["tau0"], "H": st["H"], "Fbol_over_F0": 1 + S.formal_flux(c), "converged": c.converged}
        d = SRC / "pieces"
        d.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(d / f"{case}-{tag}-{r:.10g}.npz", **out)
    print("PIECE", case, r, tags, flush=True)


def assemble(case, tag, more=()):
    main, held = S.main_radii()
    main = np.sort(np.concatenate([main, S.EXTRA, np.array(more, float)]))
    res = {}
    for k_, rs in (("main", main), ("held", held)):
        z = [np.load(SRC / "pieces" / f"{case}-{tag}-{r:.10g}.npz") for r in rs]
        bad = [float(r) for r, q in zip(rs, z) if not q["converged"]]
        if bad:
            print(case, tag, k_, "NOT ACCEPTED at", bad)
        res |= {f"{k_}_{k}": np.array([q[k] for q in z]) for k in KEYS + ("converged",)} | {f"{k_}_r": rs}
    d = SRC / (tag + ("fine" if len(more) else ""))
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / f"{case}.npz", lam_em=LAM_EM, u=SO.U, mu_s=SO.MU_S, **res)
    b = {}
    for k_ in ("main", "held"):
        T = res[f"{k_}_Teff"]
        nu = S.C_L / (LAM_EM * 1e-9)
        pre = np.array([[S.A.planck_nu(nu, t) * (1 + SO.B_LIMB * u) / (1 + 2 * SO.B_LIMB / 3) for u in SO.U] for t in T]).transpose(0, 2, 1)
        b |= {f"{k_}_xyz": SO.band_table(res[f"{k_}_I"], LAM_EM), f"{k_}_xyz_control": SO.band_table(pre, LAM_EM), f"{k_}_r": res[f"{k_}_r"], f"{k_}_Teff": T, f"{k_}_Fbol": res[f"{k_}_Fbol_over_F0"]}
    np.savez_compressed(d / f"{case}-bands.npz", lng=SO.LNG, u=SO.U, **b)
    print("TABLE", case, tag, flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "piece":
        piece(a[2], float(a[3]), a[4].split(","))
    elif a[1] == "fine":
        R = [float(x) for x in a[4].split(",")]
        for r in R:
            piece(a[2], r, [a[3]])
        assemble(a[2], a[3], R)
    else:
        assemble(a[2], a[3])
