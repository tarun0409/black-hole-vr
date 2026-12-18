"""SCIENCE-01/05: independent checks of the surface reference (tools/science05_surface.py) on the thin disk (CPU).

1. Another parameterisation: JOURNEY-01/02's tracer (tools/journey02_retarded.trace) integrates r, r', phi and PG time in an affine parameter with
   its own step rule and Newton-refined crossings. On the same random directions the thin disk's first and second crossings must give the same
   radius and the same emitter-to-observer delay (it returns T_em - T_obs < 0).
2. The analytic plane: the k-th crossing of a backward ray lies at phi_k = atan2(n.e1, -n.e2) + (k - 1) pi (z/r = cos phi n.e1 + sin phi n.e2);
   the solver finds it by bisection on z, from RK4 sub-steps.
Run: python tools/science05_checks.py -> renders/refinements/SCIENCE-01/05/checks.json"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science05_surface as SF  # noqa: E402


def main():
    import journey02_retarded as J
    from journey01_reach import NORMAL as N2
    rng = np.random.default_rng(11)
    out = {"normals_equal": bool(np.allclose(N2, SF.NORMAL, atol=0, rtol=0)), "radii": {}}
    for R in (150.0, 30.0, 8.0, 3.0, 1.25):
        d = rng.normal(size=(6000, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        tr = SF.trace(R, d, [("C200", 0.0)], h=math.pi / 1024)
        rho_j, dT_j, _, null = J.trace(R, d, r_out=200.0, kmax=2, step=0.005, n_max=200000)
        rec = {}
        for m in range(2):
            em = SF.emission(R, tr, 0, m)
            # the m-th thin-disk entry is some crossing; compare with J's crossing of the same index (J counts every crossing, on or off the disk)
            cr = tr["crossings"][0, m]
            have = em["face"] & (cr >= 1) & (cr <= 2)
            idx = np.nonzero(have)[0]
            jj = rho_j[idx, cr[idx] - 1]
            ok = np.isfinite(jj)
            a, b = em["rho"][idx][ok], jj[ok]
            ta, tb = em["delay"][idx][ok], -dT_j[idx, cr[idx] - 1][ok]
            phi_an = np.arctan2(SF.NORMAL[2], -(tr["nz2"][idx][ok])) % math.pi
            phi_an = np.where(phi_an < 1e-12, math.pi, phi_an) + (cr[idx][ok] - 1) * math.pi
            rec[f"entry {m}"] = {"compared": int(ok.sum()), "missing_in_other": int((~ok).sum()),
                                 "max_rel_rho": float(np.max(np.abs(a - b) / b)) if ok.any() else None,
                                 "max_abs_delay_M": float(np.max(np.abs(ta - tb))) if ok.any() else None,
                                 "max_rel_delay": float(np.max(np.abs(ta - tb) / np.abs(tb))) if ok.any() else None,
                                 "max_phi_vs_analytic": float(np.max(np.abs(tr["phi"][0, m][idx][ok] - phi_an))) if ok.any() else None}
        out["radii"][f"{R:g}"] = rec
        print(R, rec, flush=True)
    (SF.OUT / "checks.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
