"""SCIENCE-01/13 selected-ray V with the spectral source (tools/science13_vray) against E with the solved spectra (tools/science13_film).

From the per-ray files of the film runs (CPU/film/rays-CASE-STATE.npz) at the horizon, 1.25 r_g and the last frame, per case:
  bright-E      the 12 rays with the largest w E_new
  bright-miss   the 12 brightest no-hit rays (w V0, no E hit)
  changed       the 8 rays with the largest |E_new - E0| w
  uniform       24 lit rays drawn uniformly (seed 1313) among rays with E0 > 0 or V0 > 0
For each ray: V_old (the prescribed source, integrated by the same code; checked against the tracer's V0), V_new (spectral source and
extinction). Set sums give V/E with the prescribed source (V0/E0) and with the solved spectra (V_new/E_new) on identical rays, with a bootstrap
error for the uniform set. These are representative rays, not a film-wide estimate.
Usage: python tools/science13_vrays.py CPU_DIR OUT_DIR [CASE ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_film as FI  # noqa: E402
import science13_vray as VR  # noqa: E402

STATES = {"horizon": 2.0, "1.25rg": 1.25, "last": 0.750363429512}


def select(z, rng):
    w, E0, V0 = z["w"], z["E0"], z["V0"]
    En = z["E_new"]
    ce = z["ce"]
    lit = np.flatnonzero((w > 0) & ((E0 > 0) | (V0 > 0)))
    sets = {"bright-E": lit[np.argsort(-(w * En)[lit])[:12]],
            "bright-miss": (lambda m: m[np.argsort(-(w * V0)[m])[:12]])(lit[ce[lit] == 0]),
            "changed": lit[np.argsort(-(w * np.abs(En - E0))[lit])[:8]],
            "uniform": rng.choice(lit, min(24, lit.size), replace=False)}
    return sets


def main(cpu, out, cases):
    cpu, out = Path(cpu), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1313)
    res = {}
    for case in cases:
        src = VR.Source(case)
        tab = FI.TABLE[case]
        res[case] = {}
        for lab, R in STATES.items():
            z = dict(np.load(cpu / "film" / f"rays-{case}-{lab}.npz"))
            sets = select(z, rng)
            rows = []
            for name, idx in sets.items():
                for i in idx:
                    o = VR.ray(src, str(tab) + ".dat", str(tab) + ".vprof", R, float(z["alpha"][i]), float(z["psi"][i]), samples=16384)
                    rows.append({"set": name, "i": int(i), "w": float(z["w"][i]), "E0": float(z["E0"][i]), "E_new": float(z["E_new"][i]), "V0": float(z["V0"][i]),
                                 "V_old": o["V_old"], "V_new": o["V_new"], "depth_es": o["depth_es"]})
            summ = {}
            for name in sets:
                rr = [r for r in rows if r["set"] == name]
                w = np.array([r["w"] for r in rr])
                E0, En, V0, Vo, Vn = (np.array([r[k] for r in rr]) for k in ("E0", "E_new", "V0", "V_old", "V_new"))
                ok = V0 > 1e-9 * max(V0.max(), 1e-300)
                ent = {"rays": len(rr), "V_old_vs_V0_max_rel": float(np.max(np.abs(Vo[ok] / V0[ok] - 1))) if ok.any() else None,
                       "V_old_vs_V0_sum_rel": float((w * Vo).sum() / max((w * V0).sum(), 1e-300) - 1),
                       "V0/E0-1": float(100 * ((w * V0).sum() / max((w * E0).sum(), 1e-300) - 1)) if (w * E0).sum() > 0 else None,
                       "Vnew/Enew-1": float(100 * ((w * Vn).sum() / max((w * En).sum(), 1e-300) - 1)) if (w * En).sum() > 0 else None,
                       "Vnew/V0": float((w * Vn).sum() / max((w * V0).sum(), 1e-300)), "Enew/E0": float((w * En).sum() / max((w * E0).sum(), 1e-300)) if (w * E0).sum() > 0 else None}
                if name == "uniform" and (w * En).sum() > 0:
                    bs = []
                    for _ in range(500):
                        k = rng.integers(0, len(rr), len(rr))
                        bs.append(100 * ((w[k] * Vn[k]).sum() / max((w[k] * En[k]).sum(), 1e-300) - 1))
                    ent["Vnew/Enew-1_bootstrap_16_84"] = [float(np.percentile(bs, 16)), float(np.percentile(bs, 84))]
                summ[name] = ent
            res[case][lab] = {"summary": summ, "rays": rows}
            print(case, lab, {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in ("V0/E0-1", "Vnew/Enew-1", "V_old_vs_V0_sum_rel", "Vnew/V0", "Enew/E0")} for k, v in summ.items()}, flush=True)
        (out / "vrays13.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
