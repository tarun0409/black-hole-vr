"""SCIENCE-01/09 ray-level validation of the edge-control tracer against the independent reference (tools/science09_reference.py).

Ray sets, drawn from the baseline's per-ray files (tools/science09_survey.py --save) at the horizon, 1.25 r_g and the last frame (seed 909):
  both        the 12 brightest no-hit rays (w V) that cross both cylinders inside the slab (the /08 "inner" overlap)
  outer       the 8 brightest no-hit rays that cross only the outer cylinder (comparable controls)
  hit         the 8 brightest E-hit rays (controls)
  inner-cut   6 rays whose E hit lies at 6 <= rho < 6.3 (the inner radial cutoff); outer-cut: 6 with 190 <= rho <= 200
  tau1        the 6 no-hit rays reaching the greatest tau_v (closest to the depth-one surface without a hit)
  critical    6 rays within 0.3% of the critical angle
  uniform     60 rays per state uniform in solid angle (inside the escape cone for R <= 3), and 60 at 5 r_g
Every variant is traced in probe mode at the map step (0.02) and at 0.005 and compared with the reference at 65,536 samples per window.
Usage: python tools/science09_probes.py PAIRS_BASE_DIR OUT_DIR [variant ...]
"""
from __future__ import annotations

import io
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science06_reference as SR  # noqa: E402
import science08_probes as P8  # noqa: E402
import science09_reference as S9  # noqa: E402

EXE = ROOT / "tools" / "science09" / "build" / "atm09.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
MODELS = ROOT / "renders" / "refinements" / "SCIENCE-01" / "09" / "cpu" / "models"
STATES = {"5rg": 5.0, "horizon": 2.0, "1.25rg": 1.25, "last": 0.750363429512}
VARIANTS = {"base": (None, 2.0, 6.0, 200.0, 0.0, 0.0), "ti0.25": ("ti0.25.dat", 2.0, 6.0, 200.0, 0.0, 0.0), "ti1": ("ti1.dat", 2.0, 6.0, 200.0, 0.0, 0.0),
            "to5": ("to5.dat", 2.0, 6.0, 200.0, 0.0, 0.0), "to20": ("to20.dat", 2.0, 6.0, 200.0, 0.0, 0.0), "tio1-20": ("tio1-20.dat", 2.0, 6.0, 200.0, 0.0, 0.0),
            "di1": (None, 2.0, 6.4971, 200.0, 0.0, 0.0), "do20": (None, 2.0, 6.0, 190.0644, 0.0, 0.0), "si1": (None, 2.0, 6.0, 200.0, 1.0, 0.0),
            "so20": (None, 2.0, 6.0, 200.0, 0.0, 20.0), "p15": (None, 1.5, 6.0, 200.0, 0.0, 0.0), "p15-tio1-20": ("tio1-20.dat", 1.5, 6.0, 200.0, 0.0, 0.0)}


def rays(pairs):
    rng = np.random.default_rng(909)
    out, tag = [], []
    for lab, R in STATES.items():
        c = math.cos(P8.crit(R))
        for _ in range(60):
            out.append((R, math.acos(rng.uniform(c, 1)), rng.uniform(0, 2 * math.pi)))
            tag.append("uniform|" + lab)
        if lab == "5rg":
            continue
        z = np.load(Path(pairs) / ("rays-%s.npz" % lab))
        w, V, ce, g, rhoe = z["w"], z["V"], z["ce"] > 0, z["group"], z["rhoe"]
        lw = w * V
        nh = ~ce & (V > 0)
        both, outer = nh & (z["xsIn"] > 0) & (z["xsOut"] > 0), nh & (z["xsIn"] == 0) & (z["xsOut"] > 0)
        hit = ce & (g == 0)

        def top(m, n):
            idx = np.flatnonzero(m)
            return idx[np.argsort(-lw[idx])[:n]]

        def pick(m, n):
            idx = np.flatnonzero(m)
            return rng.choice(idx, min(n, idx.size), replace=False) if idx.size else idx

        sets = {"both": top(both, 12), "outer": top(outer, 8), "hit": top(hit, 8), "inner-cut": pick(hit & (rhoe < 6.3) & (V > 0), 6),
                "outer-cut": pick(hit & (rhoe >= 190) & (V > 0), 6), "tau1": np.flatnonzero(nh)[np.argsort(-z["maxTau"][nh])[:6]],
                "critical": pick((z["alpha"] > 0.997 * P8.crit(R)) & (V > 0), 6)}
        for k, idx in sets.items():
            for i in idx:
                out.append((R, float(z["alpha"][i]), float(z["psi"][i])))
                tag.append(k + "|" + lab)
    return np.array(out), tag


def tracer(lst, ds, v):
    mp = MODEL if v[0] is None else MODELS / v[0]
    r = subprocess.run([str(EXE), str(mp), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", repr(float(v[1])), "0", "1e-12", "0", "0", "0.0", "1",
                        "rin=%r" % v[2], "rout=%r" % v[3], "srcin=%r" % v[4], "srcout=%r" % v[5]], input=Path(lst).read_bytes(), capture_output=True, check=True)
    return np.genfromtxt(io.StringIO(r.stdout.decode()), delimiter=",", names=True)


def main(pairs, out, names=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    P, tag = rays(pairs)
    lst = out / "p09.txt"
    np.savetxt(lst, P, fmt="%.17g")
    (out / "p09-tags.txt").write_text("\n".join(tag) + "\n")
    light = SR.Light()
    tags = np.array(tag)
    rp = out / "probes09.json"
    report = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {"rays": len(P), "sets": {t: int((tags == t).sum()) for t in sorted(set(tag))}, "variants": {}}
    for name in names or VARIANTS:
        v = VARIANTS[name]
        model, var = S9.setup(None if v[0] is None else MODELS / v[0], v[1])
        t0 = time.perf_counter()
        T = {ds: tracer(lst, ds, v) for ds in (0.02, 0.005)}
        ref = [S9.ray(model, light, var, *row, rin=v[2], rout=v[3], srcin=v[4], srcout=v[5]) for row in P]
        cols = ["plane", "es", "volume", "volume_above", "coverES", "dark", "depth", "rhoW"]
        R_ = {c: np.array([r[c] for r in ref]) for c in cols}
        np.savez_compressed(out / ("ref-%s.npz" % name), **R_)
        for ds, t in T.items():
            np.savez_compressed(out / ("cpp-%s-%g.npz" % (name, ds)), **{c: t[c] for c in t.dtype.names})
        rows = {}
        for ds, t in T.items():
            for setname in sorted(set(t_.split("|")[0] for t_ in tag)):
                for lab in STATES:
                    s = tags == setname + "|" + lab
                    if not s.any():
                        continue
                    row = {}
                    for c in ("plane", "es", "volume"):
                        a, b = t[c][s], R_[c][s]
                        lit = b > 1e-9 * max(b.max(), 1e-300)
                        row[c + "_sum"] = float(abs(a.sum() / b.sum() - 1)) if b.sum() > 0 else float(abs(a.sum()))
                        row[c + "_max"] = float(np.max(np.abs(a[lit] / b[lit] - 1))) if lit.any() else 0.0
                    hit = (t["ce"][s] > 0) & (R_["coverES"][s] > 0)
                    vb = R_["volume"][s]
                    row["above_max_over_V"] = float(np.max(np.abs(t["vbefore"][s][hit] - R_["volume_above"][s][hit]) / np.maximum(vb[hit], 1e-300))) if hit.any() else 0.0
                    row["hit_mismatch"] = int(((t["ce"][s] > 0) != (R_["coverES"][s] > 0)).sum())
                    row["dark_mismatch"] = int(((t["dark"][s] > 0) != (R_["dark"][s] > 0)).sum())
                    lv = vb > 1e-9 * max(vb.max(), 1e-300)
                    row["rhoW_max_abs"] = float(np.max(np.abs(t["rhoW"][s][lv] / np.maximum(t["volume"][s][lv], 1e-300) - R_["rhoW"][s][lv]))) if lv.any() else 0.0
                    rows["%g|%s|%s" % (ds, setname, lab)] = row
        report["variants"][name] = rows
        worst = {k: max(r[k] for kk, r in rows.items() if kk.startswith("0.005")) for k in ("plane_sum", "es_sum", "volume_sum", "volume_max", "above_max_over_V", "hit_mismatch", "dark_mismatch", "rhoW_max_abs")}
        report.setdefault("seconds", {})[name] = time.perf_counter() - t0
        print(name, "%.0fs" % (time.perf_counter() - t0), {k: ("%.1e" % v_ if isinstance(v_, float) else v_) for k, v_ in worst.items()}, flush=True)
        rp.write_text(json.dumps(report, indent=1, allow_nan=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:] or None)
