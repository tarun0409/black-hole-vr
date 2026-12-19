"""SCIENCE-01/07 ray-level checks of the two-basis reconstruction and the 120-ray subsets.

  basis     The tracer's basis integrals (A, B) reconstruct any slope b as (A + b B)/(1 + 2b/3). Checked against (i) the tracer's own
            direct evaluation at b on the same quadrature (atmosphere07 slopeD) and (ii) the independent NumPy reference
            (tools/science06_reference.py) evaluated directly at b, for b in 0, 0.8 (held out: used nowhere else), 1.5 and 2.06, on
            the /06 800-ray sample (per state 120 uniform in solid angle, then 40 targeted near the escape cone or the rim). Per-ray
            maxima skip rays fainter than 1e-9 of the state's brightest (the tracer truncates the column at s > 9; those rays are
            dark in one code and ~1e-12 of the light in the other).
  free-free The extinction-only free-free variant (ffmode 1) and the /06 coupled variant (ffmode 0), tracer against reference.
  subsets   For each state and slope, on the 120 uniform rays: V/E - 1 of the summed light, the nonzero counts, the brightest one and
            two rays' shares of V, the effective sample count (sum c)^2/sum c^2, and the dominant directions.
Usage: python tools/science07_probes.py OUT_DIR
"""
from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science06_reference as sr  # noqa: E402

EXE = ROOT / "tools" / "science07" / "build" / "atm07.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
P800 = ROOT / "tools" / "data" / "science06" / "probes" / "p800.txt"
SLOPES = (0.0, 0.8, 1.5, 2.06)
STATE_NAMES = {13.999398917638914: "14rg", 8.000724688505851: "8rg", 5.000304393592051: "5rg", 1.9999999999997964: "horizon",
               0.7503634295124912: "last"}


def tracer(list_path, ds=0.02, ff=0.0, ffmode=0, slope=2.06):
    out = subprocess.run([str(EXE), str(MODEL), "probe", "4", "1024", repr(ds), repr(ff), str(ffmode), repr(slope), "0.5"],
                         input=Path(list_path).read_bytes(), capture_output=True, check=True).stdout.decode()
    return np.genfromtxt(io.StringIO(out), delimiter=",", names=True)


def rec(t, m, b):
    return (t[m + "A"] + b * t[m + "B"]) / (1 + 2 * b / 3)


def rel(a, b):
    d = np.abs(a - b) / np.maximum(np.abs(b), 1e-300)
    d[(a == 0) & (b == 0)] = 0
    return d


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    P = np.loadtxt(P800)
    model, light = sr.read_model(), sr.Light()
    kind = np.array(["uniform" if k % 160 < 120 else "targeted" for k in range(len(P))])
    report = {"rays": len(P), "slopes": SLOPES}
    # tracer: basis once, direct at each slope; map step 0.02 and fine 0.005
    T = {ds: {b: tracer(P800, ds, slope=b) for b in SLOPES} for ds in (0.02, 0.005)}
    within = {}
    for ds, tt in T.items():
        for b, t in tt.items():
            for m, name in (("p", "plane"), ("e", "es"), ("v", "volume")):
                within["%g %g %s" % (ds, b, m)] = float(rel(rec(tt[2.06], m, b), t[name]).max())
    report["basis_vs_tracer_direct_max_rel"] = within
    # reference, direct at each slope
    rows = []
    for k, (R, a, p) in enumerate(P):
        r = sr.ray(model, light, R, a, p, samples=65536, slopes=SLOPES)
        rows.append([R, a, p] + [r["%s@%g" % (m, b)] for b in SLOPES for m in ("plane", "es", "volume")])
    hdr = ["R", "alpha", "psi"] + ["%s@%g" % (m, b) for b in SLOPES for m in ("plane", "es", "volume")]
    with open(out / "ref800-slopes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(hdr)
        w.writerows(rows)
    ref = np.array(rows)
    col = {h: i for i, h in enumerate(hdr)}
    cmp = {}
    for ds in (0.02, 0.005):
        t = T[ds][2.06]
        for b in SLOPES:
            for m, name in (("p", "plane"), ("e", "es"), ("v", "volume")):
                r_ = ref[:, col["%s@%g" % (name, b)]]
                c_ = rec(t, m, b)
                for R, lab in STATE_NAMES.items():
                    for kd in ("uniform", "targeted"):
                        s = (np.abs(P[:, 0] - R) < 1e-9) & (kind == kd)
                        lit = s & (r_ > 1e-9 * r_[s].max()) if r_[s].max() > 0 else s & False
                        cmp["%g|%g|%s|%s|%s" % (ds, b, name, lab, kd)] = {
                            "sum_rel": float(abs(c_[s].sum() / r_[s].sum() - 1)) if r_[s].sum() else 0.0,
                            "max_rel_lit": float(rel(c_[lit], r_[lit]).max()) if lit.any() else 0.0,
                            "coverage_mismatch": int(((c_[s] > 0) != (r_[s] > 0)).sum())}
    report["basis_vs_reference"] = cmp
    # free-free: last state, both couplings, tracer vs reference
    last = np.abs(P[:, 0] - 0.7503634295124912) < 1e-9
    sub = out / "p160-last.txt"
    np.savetxt(sub, P[last], fmt="%.17g")
    ffr = {}
    for mode in (0, 1):
        t = tracer(sub, 0.005, 1.0, mode)
        t0 = tracer(sub, 0.005, 0.0, 0)
        refv = np.array([sr.ray(model, light, R, a, p, samples=65536, ff=1.0, ffmode=mode)["volume"] for R, a, p in P[last]])
        ffr["ffmode%d" % mode] = {"tracer_sum_change_vs_no_ff": float(t["volume"].sum() / t0["volume"].sum() - 1),
                                  "tracer_vs_reference_sum_rel": float(abs(t["volume"].sum() / refv.sum() - 1)),
                                  "tracer_vs_reference_max_rel_lit": float(rel(t["volume"][refv > 1e-9 * refv.max()], refv[refv > 1e-9 * refv.max()]).max())}
    report["free_free_last160"] = ffr
    # 120-ray subsets
    subsets = {}
    for R, lab in STATE_NAMES.items():
        s = (np.abs(P[:, 0] - R) < 1e-9) & (kind == "uniform")
        rr = ref[s]
        for b in (2.06, 1.5, 0.0, 0.8):
            V, E, Pl = rr[:, col["volume@%g" % b]], rr[:, col["es@%g" % b]], rr[:, col["plane@%g" % b]]
            order = np.argsort(-V)
            neff = float(V.sum() ** 2 / (V ** 2).sum()) if V.sum() else 0.0
            subsets["%s|%g" % (lab, b)] = {
                "V/E-1": float(V.sum() / E.sum() - 1), "V/P-1": float(V.sum() / Pl.sum() - 1), "E/P-1": float(E.sum() / Pl.sum() - 1),
                "nonzero_V": int((V > 0).sum()), "nonzero_E": int((E > 0).sum()), "nonzero_P": int((Pl > 0).sum()),
                "top1_V": float(V[order[0]] / V.sum()), "top2_V": float(V[order[:2]].sum() / V.sum()), "n_eff_V": neff,
                "n_eff_E": float(E.sum() ** 2 / (E ** 2).sum()) if E.sum() else 0.0,
                "brightest": [{"alpha": float(P[s][i, 1]), "psi": float(P[s][i, 2]), "V": float(V[i]), "E": float(E[i]), "P": float(Pl[i]),
                               "V/E": float(V[i] / E[i]) if E[i] else None} for i in order[:3]]}
    report["subsets120"] = subsets
    (out / "probes07.json").write_text(json.dumps(report, indent=1, allow_nan=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    r = main(sys.argv[1])
    print("basis vs tracer direct, max rel:", max(r["basis_vs_tracer_direct_max_rel"].values()))
    worst = {}
    for k, v in r["basis_vs_reference"].items():
        ds, b, m, lab, kd = k.split("|")
        key = (ds, m, kd)
        worst[key] = max(worst.get(key, 0), v["sum_rel"])
    for k, v in sorted(worst.items()):
        print("basis vs reference worst state sum rel", k, "%.2e" % v)
    print(json.dumps(r["free_free_last160"], indent=1))
    for k, v in r["subsets120"].items():
        print(k, "V/E %+.3f%% n_eff %.2f top1 %.3f top2 %.3f nonzero V %d" % (100 * v["V/E-1"], v["n_eff_V"], v["top1_V"], v["top2_V"], v["nonzero_V"]))
