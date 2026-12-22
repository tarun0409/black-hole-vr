"""SCIENCE-01/15 spectral source tables from the Compton-coupled atmospheres, in the /13 table format.

  piece CASE R          the three heating laws at one radius: cached states (tools/science15_solve.state), checks, and I_nu(u), S_nu(mu), T, rho on the
                        /13 grids (110 wavelengths 10-12,000 nm, 16 angles, 240 column points) -> SRC/pieces/CASE-R.npz, .json
  assemble CASE         -> SRC/LAW/CASE.npz, CASE-bands.npz (33 radii + 6 withheld), CASE.json; a radius whose state was not accepted is refused
S_nu includes the exchange term, so the curved-ray integral with extinction kappa_ff + kappa_es is the formal solution of the coupled problem.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_source as SO  # noqa: E402
import science15_solve as S  # noqa: E402

SRC = S.BASE / "source"
KEYS = ("I", "lnS", "T", "rho", "Fbol_over_F0", "Teff", "tau0", "m0", "H", "F0", "residual")


def piece(case, r):
    st = S.structure(case, r)
    out, chk = {}, {}
    for law in S.LAWS:
        c = S.state(case, r, law, iters=20)
        k = S.check(c, bands=False)
        chi, Sv, _, _ = S.spectrum(c, SO.LAM_EM)
        I = S.emergent(c, SO.LAM_EM, np.maximum(SO.U, 1e-4))
        lm, x = np.log(c.m / c.m0), np.log(SO.MU_S)
        k["min_S"] = float(Sv.min())
        out |= {f"{law}_I": I, f"{law}_lnS": np.array([np.interp(x, lm, np.log(np.maximum(Sv[:, j], 1e-300))) for j in range(Sv.shape[1])]),
                f"{law}_T": np.exp(np.interp(x, lm, np.log(c.T))), f"{law}_rho": np.exp(np.interp(x, lm, np.log(c.rho)))}
        chk[law] = {"r": r, "Teff": c.Teff, "tau0": st["tau0"], **k}
        out |= {f"{law}_Fbol_over_F0": 1 + k["emergent_formal/F0-1"], f"{law}_Teff": c.Teff, f"{law}_tau0": st["tau0"], f"{law}_m0": c.m0, f"{law}_H": st["H"], f"{law}_F0": c.F0,
                f"{law}_residual": st["residual"]}
        print("%-12s %-7s r %-9.7g Teff %-6.0f conv %s it %d %.0fs emergent %+.1e depth %.1e |res| %.1e T %.3g-%.3g theta %.2g minS %.1e" % (
            case, law, r, c.Teff, c.converged, k["iterations"], c.seconds, k["emergent_formal/F0-1"], k["depth_flux_error/F0"], k["int_abs_residual/F0"], k["T"]["min"], k["T"]["max"],
            k["validity"]["theta_e_max"], k["min_S"]), flush=True)
    d = SRC / "pieces"
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / f"{case}-{r:.10g}.npz", **out)
    S.write(d / f"{case}-{r:.10g}.json", chk)
    print("PIECE DONE", case, r, flush=True)


def assemble(case):
    main, held = SO.radii()
    for law in S.LAWS:
        res, diag = {}, {}
        for tag, rs in (("main", main), ("held", held)):
            z = [np.load(SRC / "pieces" / f"{case}-{r:.10g}.npz") for r in rs]
            diag[tag] = [json.loads((SRC / "pieces" / f"{case}-{r:.10g}.json").read_text(encoding="utf-8"))[law] for r in rs]
            bad = [d["r"] for d in diag[tag] if not d["converged"]]
            if bad:
                print(case, law, tag, "NOT ACCEPTED at", bad)
            res |= {f"{tag}_{k}": np.array([q[f"{law}_{k}"] for q in z]) for k in KEYS} | {f"{tag}_r": rs}
        d = SRC / law
        d.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(d / f"{case}.npz", lam_em=SO.LAM_EM, u=SO.U, mu_s=SO.MU_S, **res)
        S.write(d / f"{case}.json", {"case": case, "law": law, "diagnostics": diag})
        SO.bands(str(d), case)


if __name__ == "__main__":
    if sys.argv[1] == "piece":
        piece(sys.argv[2], float(sys.argv[3]))
    else:
        assemble(sys.argv[2])
