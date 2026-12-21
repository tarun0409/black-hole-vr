"""SCIENCE-01/13 attribution of the E/P change with the solved spectra at the key states, from the per-ray files of the film
(cpu/film/rays-CASE-LABEL.npz; identical geometry). The band ratio rho(r, u, g) of solved to prescribed intensity is evaluated with one dependence
removed at a time, for P and E alike:
  full       rho(r, u, g)                    the film's new values
  no-angle   rho(r, 1/2, g)                  the limb shape of the solved spectra relative to the 2.06 law removed
  no-doppler rho(r, u, g_ref(r))             g replaced by the light-weighted mean g of P and E together at that state (per 1-r_g bins)
  no-radius  rho(r_ref, u, g)                one radius (14.149 r_g) for every hit
The change in E/P - 1 from the prescribed value under each variant shows which dependence moves it.
Usage: python tools/science13_attrib.py CPU_DIR OUT_JSON CASE ...
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_film as FI  # noqa: E402

LABELS = ("300rg", "14rg", "5rg", "horizon", "1.25rg", "last")


def main(cpu, out, cases):
    res = {}
    for case in cases:
        T = FI.Tables(case)
        res[case] = {}
        for lab in LABELS:
            z = np.load(Path(cpu) / "film" / f"rays-{case}-{lab}.npz")
            w = z["w"]
            d = {t: {k: z[f"{t}_{k}"] for k in ("old", "g", "u", "rho")} for t in ("P", "E")}
            for t in d:
                d[t]["m"] = (d[t]["old"] > 0) & (w > 0)
            rr = np.concatenate([d[t]["rho"][d[t]["m"]] for t in d])
            gg = np.concatenate([d[t]["g"][d[t]["m"]] for t in d])
            ww = np.concatenate([(w * d[t]["old"])[d[t]["m"]] for t in d])
            edges = np.arange(6.0, 201.0, 1.0)
            b = np.clip(np.digitize(rr, edges) - 1, 0, edges.size - 2)
            gref = np.bincount(b, ww * gg, edges.size - 1) / np.maximum(np.bincount(b, ww, edges.size - 1), 1e-300)
            S = {}
            for var in ("full", "no-angle", "no-doppler", "no-radius"):
                tot = {}
                for t, x in d.items():
                    m = x["m"]
                    r, u, g = x["rho"][m], x["u"][m], x["g"][m]
                    if var == "no-angle":
                        u = np.full_like(u, 0.5)
                    elif var == "no-doppler":
                        g = gref[np.clip(np.digitize(r, edges) - 1, 0, edges.size - 2)]
                    elif var == "no-radius":
                        r = np.full_like(r, 14.149450944479696)
                    tot[t] = float((w[m] * x["old"][m] * T.lookup(T.ratio, r, u, g)).sum())
                S[var] = 100 * (tot["E"] / tot["P"] - 1)
            old = 100 * ((w * d["E"]["old"]).sum() / (w * d["P"]["old"]).sum() - 1)
            res[case][lab] = {"old": float(old), **S}
            print(case, lab, "old %+.3f | " % old + " ".join("%s %+.3f" % kv for kv in S.items()), flush=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
