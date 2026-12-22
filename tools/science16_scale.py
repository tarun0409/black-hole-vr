"""SCIENCE-01/16 section 2: the scale of recombination before solving. The /15 uniform states (uncompressed T, rho) are read at the median depth of the normal
emergent light, and LTE populations are evaluated there at fixed T and rho -> OUT/scale.json. Ratios are to the fully ionised /15 values at the same T and rho.
Two level models: ground states only (the reviewer's screen) and the full one.   python tools/science16_scale.py OUT CASE ..."""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science15_solve as S  # noqa: E402
import science16_ion as I  # noqa: E402

LAMS = (550.0, 2000.0)


def median_depth(case, r, law="uniform"):
    """tau_es (old) at 10, 50, 90% of the normal emergent light at LAMS, from the /15 compact table (T, rho at 240 points, the /15 source and extinction)."""
    f = S.BASE / "source/pieces" / f"{case}-{r:.10g}.npz"
    with np.load(f) as z:
        T, rho, lnS, m0 = z[f"{law}_T"], z[f"{law}_rho"], z[f"{law}_lnS"], float(z[f"{law}_m0"])
    import science13_source as SO
    m = SO.MU_S * m0
    out = {}
    for lam in LAMS:
        k = int(np.clip(np.searchsorted(SO.LAM_EM, lam) - 1, 0, SO.LAM_EM.size - 2))
        w = (math.log(lam) - math.log(SO.LAM_EM[k])) / (math.log(SO.LAM_EM[k + 1]) - math.log(SO.LAM_EM[k]))
        Snu = np.exp((1 - w) * lnS[k] + w * lnS[k + 1])
        chi = I.KES + I.A.kappa_ff(I.C_L / (lam * 1e-9), rho, T)
        tau = I.A.cumulative(chi, m)
        cf = I.A.cumulative(Snu * np.exp(-tau), tau)
        t = [float(np.exp(np.interp(p, cf / cf[-1], np.log(I.KES * m)))) for p in (0.1, 0.5, 0.9)]
        lt = np.log(I.KES * m)
        out[lam] = (t, float(np.exp(np.interp(math.log(t[1]), lt, np.log(T)))), float(np.exp(np.interp(math.log(t[1]), lt, np.log(rho)))))
    return out


def main(out, cases):
    main_, held = __import__("science13_source").radii()
    rs = [min(np.concatenate([main_, held]), key=lambda x: abs(x - v)) for v in (6.05, 6.3, S.BL.R14, 50.3, 68.4, 79.7, 108.3, 150.0, 199.9)]
    res = {}
    for case in cases:
        for r in rs:
            for lam, (t, T, rho) in median_depth(case, float(r)).items():
                e = {"tau_es_10_50_90": t, "T": T, "rho": rho}
                for nm, lv in (("ground", I.Levels(60, "ground")), ("full", I.LEVELS)):
                    a = (np.array([rho]), np.array([T]))
                    p, q = I.populations(*a, lv), I.full(*a)
                    c = I.Continuum(np.array([I.C_L / (lam * 1e-9)]), lv)
                    k, kes, _ = c.parts(*a, "N", p)
                    ff, _, _ = c.parts(*a, "A", q)
                    x = float(p["HII"][0] / (I.X_H * p["N"][0]))
                    n = float(p["ne"][0] / q["ne"][0])
                    hff = float(k["ff"][0, 0]) * float(p["HII"][0] / (p["HII"] + p["HeII"] + 4 * p["HeIII"])[0])
                    e[nm] = {"H_ionised": x, "n_e_ratio": n, "ff_ratio": float(k["ff"][0, 0] / ff["ff"][0, 0]), "particles_ratio": float(I.particles(p)[0]),
                             "H_bf/H_ff": float(k["H bf"][0, 0]) / hff, "H_bf/total_ff": float(k["H bf"][0, 0] / k["ff"][0, 0]), "HeI_bf/total_ff": float(k["He I bf"][0, 0] / k["ff"][0, 0]),
                             "HeII_bf/total_ff": float(k["He II bf"][0, 0] / k["ff"][0, 0]), "Hminus/total_ff": float((k["H- bf"] + k["H- ff"])[0, 0] / k["ff"][0, 0]),
                             "all/ /15 ff": float(sum(v[0, 0] for v in k.values()) / ff["ff"][0, 0]), "kappa_a/kappa_es": float(sum(v[0, 0] for v in k.values()) / kes[0])}
                res[f"{case} r={r:.6g} {lam:g}nm"] = e
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "scale.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    for k, e in res.items():
        g, f = e["ground"], e["full"]
        print("%-32s tau %.3f T %6.0f | ground H+ %.3f ne %.3f ff %.3f | full H+ %.3f ne %.3f ff %.3f Hbf/Hff %.2f Hbf/ff %.2f HeI %.2f HeII %.2f H- %.2f all/15ff %.2f ka/kes %.3g" % (
            k, e["tau_es_10_50_90"][1], e["T"], g["H_ionised"], g["n_e_ratio"], g["ff_ratio"], f["H_ionised"], f["n_e_ratio"], f["ff_ratio"], f["H_bf/H_ff"], f["H_bf/total_ff"], f["HeI_bf/total_ff"],
            f["HeII_bf/total_ff"], f["Hminus/total_ff"], f["all/ /15 ff"], f["kappa_a/kappa_es"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
