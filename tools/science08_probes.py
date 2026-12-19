"""SCIENCE-01/08 ray-level validation of the variant tracer against the independent reference (tools/science08_reference.py).

Ray sets (one list, used for every variant):
  uniform    120 rays per state uniform in solid angle (within the escape cone for R <= 3) at 5 r_g, the horizon, 1.25 r_g and the last
             frame; seed 808 (independent of the /06 sample)
  power      from the base survey's per-ray records at 1.25 r_g and the last frame: the 15 brightest no-hit rays (w V), the 15 largest
             |V - E| hit rays, 10 inner-edge no-hit rays, 10 rays within 0.3% of the critical angle; per state
For each variant the tracer runs in probe mode at the map step (0.02) and at 0.005; the reference at 65,536 samples per window.
Usage: python tools/science08_probes.py SURVEY_DIR OUT_DIR
"""
from __future__ import annotations

import io
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science06_reference as SR  # noqa: E402
import science08_reference as S8  # noqa: E402

EXE = ROOT / "tools" / "science08" / "build" / "atm08.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
STATES = {"5rg": 5.000304393592051, "horizon": 1.9999999999997964, "1.25rg": 1.249730261401307, "last": 0.7503634295124912}
VARIANTS = {"base": (2, 0, 0, 0, 0.0), "p15": (1.5, 0, 0, 0, 0.0), "p3": (3, 0, 0, 0, 0.0), "p15m": (1.5, 1, 0, 0, 0.0), "proper": (2, 0, 1, 0, 0.0),
            "shp": (2, 0, 0, 3, 0.05)}


def crit(R):
    v = math.sqrt(2 / R)
    sq = 27 / R ** 2
    return math.acos(np.clip(((3 - R) * math.sqrt((R + 6) / R ** 3) - sq * v) / (1 + sq * v * v), -1, 1)) if R <= 3 else math.pi


def rays(survey):
    rng = np.random.default_rng(808)
    out, tag = [], []
    for lab, R in STATES.items():
        c = math.cos(crit(R))
        for _ in range(120):
            out.append((R, math.acos(rng.uniform(c, 1)), rng.uniform(0, 2 * math.pi)))
            tag.append("uniform|" + lab)
    for lab, R in (("1.25rg", 1.249730261401307), ("last", 0.7503634295124912)):
        z = np.load(Path(survey) / ("base-%s-rays.npz" % lab))
        w, V, E, ce = z["w"], z["volume"], z["es"], z["ce"] > 0
        inner = (~ce) & ((z["entIn"] > 0) | (z["exIn"] > 0)) & (V > 0)
        pick = {"nohit-bright": np.argsort(-(w * V) * (~ce))[:15], "hit-diff": np.argsort(-(w * np.abs(V - E)) * ce)[:15],
                "inner": rng.choice(np.flatnonzero(inner), 10, replace=False) if inner.sum() >= 10 else np.flatnonzero(inner),
                "critical": rng.choice(np.flatnonzero((z["alpha"] > 0.997 * crit(R)) & (V > 0)), 10, replace=False)}
        for k, idx in pick.items():
            for i in idx:
                out.append((R, float(z["alpha"][i]), float(z["psi"][i])))
                tag.append(k + "|" + lab)
    return np.array(out), tag


def tracer(lst, ds, v):
    p, m, length, rot, eta = v
    r = subprocess.run([str(EXE), str(MODEL), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", repr(float(p)), str(m), "1e-12", str(length), str(rot),
                        repr(eta), "1"], input=Path(lst).read_bytes(), capture_output=True, check=True)
    return np.genfromtxt(io.StringIO(r.stdout.decode()), delimiter=",", names=True)


def main(survey, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    P, tag = rays(survey)
    lst = out / "p08.txt"
    np.savetxt(lst, P, fmt="%.17g")
    (out / "p08-tags.txt").write_text("\n".join(tag) + "\n")
    model, light = SR.read_model(), SR.Light()
    tags = np.array(tag)
    report = {"rays": len(P), "sets": {t: int((tags == t).sum()) for t in sorted(set(tag))}, "variants": {}}
    for name, v in VARIANTS.items():
        var = S8.Variant(model, v[0], bool(v[1]), v[2], v[3], v[4])
        T = {ds: tracer(lst, ds, v) for ds in (0.02, 0.005)}
        ref = [S8.ray(model, light, var, *row) for row in P]
        cols = ["plane", "es", "volume", "volume_above", "depth", "maxTau", "coverES"]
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
                    for c, rc in (("plane", "plane"), ("es", "es"), ("volume", "volume")):
                        a, b = t[c][s], R_[rc][s]
                        lit = b > 1e-9 * max(b.max(), 1e-300)
                        row[c + "_sum"] = float(abs(a.sum() / b.sum() - 1)) if b.sum() > 0 else 0.0
                        row[c + "_max"] = float(np.max(np.abs(a[lit] / b[lit] - 1))) if lit.any() else 0.0
                    hit = (t["ce"][s] > 0) & (R_["coverES"][s] > 0)
                    vb = R_["volume"][s]
                    row["above_max_over_V"] = float(np.max(np.abs(t["vbefore"][s][hit] - R_["volume_above"][s][hit]) / np.maximum(vb[hit], 1e-300))) if hit.any() else 0.0
                    row["hit_mismatch"] = int(((t["ce"][s] > 0) != (R_["coverES"][s] > 0)).sum())
                    row["los_depth_max_rel"] = float(np.max(np.abs(np.minimum(t["depth"][s], 30) / np.maximum(np.minimum(R_["depth"][s], 30), 1e-300) - 1) * (R_["volume"][s] > 0)))
                    rows["%g|%s|%s" % (ds, setname, lab)] = row
        report["variants"][name] = rows
        worst = {k: max(r[k] for kk, r in rows.items() if kk.startswith("0.005")) for k in ("plane_sum", "es_sum", "volume_sum", "volume_max", "above_max_over_V", "hit_mismatch")}
        print(name, {k: ("%.1e" % v_ if isinstance(v_, float) else v_) for k, v_ in worst.items()}, flush=True)
    (out / "probes08.json").write_text(json.dumps(report, indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
