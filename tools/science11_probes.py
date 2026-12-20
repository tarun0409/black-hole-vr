"""SCIENCE-01/11 key rays: the /11 tracer (atm11, vsplit=1 vblend=1) against the independent reference with aligned blending
(tools/science11_reference.py over tools/science10_reference.py). Adapted from tools/science10_probes.py (unchanged).

Ray sets at the horizon, 1.25 r_g and the last frame (seed 1111), from the per-ray files of the f70 and skm70 surveys (CPU/pairs) against the
zero-force control f0b (CPU/pairs/f0b), half from each:
  bright-miss   the brightest rays (w V) without an E hit
  affected-hit  the E-hit rays whose E changes most against the control (w |dE|), and rays that hit E in one but not the other
  tangency      no-hit rays that graze the atmosphere (1e-3 < maxTau < 3): segments whose endpoints carry little or no opacity
  critical      6 rays within 0.3% of the critical angle
  uniform       40 rays uniform in solid angle inside the escape cone, and 40 at 14 r_g
Each variant (a profile table) is traced in probe mode at the map step 0.02 and at 0.005 with the skin split (vsplit=1), and compared with the
reference at 65,536 samples per window. Relative errors count rays brighter than 1e-9 of the brightest ray of the same state (dimmer
rays, e.g. 1e-70 against an exact zero, are not errors); the line-of-sight depth is compared relatively on rays with 1e-3 < depth < 25.
Usage: python tools/science11_probes.py CPU_DIR OUT_DIR [variant ...]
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
import science10_reference as R10  # noqa: E402
import science11_reference as R11  # noqa: E402
import science10_structure as ST  # noqa: E402

EXE = ROOT / "tools" / "science11" / "build" / "atm11.exe"
STATES = {"horizon": 2.0, "1.25rg": 1.25, "last": 0.750363429512}
VARIANTS = ("f70", "skm70", "skin70-t3", "f80")
SOURCES = ("f70", "skm70")


def rays(cpu):
    rng = np.random.default_rng(1111)
    out, tag = [], []
    for lab, R in {**STATES, "14rg": 14.0}.items():
        c = math.cos(P8.crit(R))
        for _ in range(40):
            out.append((R, math.acos(rng.uniform(c, 1)), rng.uniform(0, 2 * math.pi)))
            tag.append("uniform|" + lab)
        if lab not in STATES:
            continue
        g = dict(np.load(Path(cpu) / "pairs" / "f0b" / ("rays-%s.npz" % lab)))
        for src in SOURCES:
            s = dict(np.load(Path(cpu) / "pairs" / src / ("rays-%s.npz" % lab)))
            w = s["w"]
            miss = (s["ce"] == 0) & (s["V"] > 0)
            hit = (s["ce"] > 0) & (g["ce"] > 0)
            flip = (s["ce"] > 0) != (g["ce"] > 0)
            graze = miss & (s["maxTau"] > 1e-3) & (s["maxTau"] < 3)

            def top(m, v, n):
                idx = np.flatnonzero(m)
                return idx[np.argsort(-v[idx])[:n]]

            def pick(m, n):
                idx = np.flatnonzero(m)
                return rng.choice(idx, min(n, idx.size), replace=False) if idx.size else idx
            sets = {"bright-miss": top(miss, w * s["V"], 5), "affected-hit": top(hit, w * np.abs(s["E"] - g["E"]), 5),
                    "hit-flip": pick(flip & (w > 0), 3), "tangency": pick(graze & (w > 0), 6),
                    "critical": pick((s["alpha"] > 0.997 * P8.crit(R)) & ((s["V"] > 0) | (s["E"] > 0)), 3)}
            for k, idx in sets.items():
                for i in idx:
                    out.append((R, float(s["alpha"][i]), float(s["psi"][i])))
                    tag.append(k + "|" + lab)
    return np.array(out), tag


def tracer(lst, model, vprof, ds):
    r = subprocess.run([str(EXE), str(model), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", "2.0", "0", "1e-12", "0", "0", "0.0", "1",
                        "vprof=" + str(vprof), "vsplit=1", "vblend=1"], input=Path(lst).read_bytes(), capture_output=True, check=True)
    return np.genfromtxt(io.StringIO(r.stdout.decode()), delimiter=",", names=True)


def main(cpu, out, names=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    P, tag = rays(cpu)
    R11.install()
    lst = out / "p11.txt"
    np.savetxt(lst, P, fmt="%.17g")
    (out / "p11-tags.txt").write_text("\n".join(tag) + "\n")
    tags = np.array(tag)
    light = SR.Light()
    rp = out / "probes11.json"
    report = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else {"rays": len(P), "sets": {t: int((tags == t).sum()) for t in sorted(set(tag))},
                                                                                "variants": {}}
    for name in names or VARIANTS:
        model, vprof = Path(cpu) / "models" / (name + ".dat"), Path(cpu) / "models" / (name + ".vprof")
        vt = R11.aligned(ST.read_table(vprof), model)
        m, var = R10.setup(model, 2.0)
        t0 = time.perf_counter()
        T = {ds: tracer(lst, model, vprof, ds) for ds in (0.02, 0.005)}
        ref = [R10.ray(m, light, var, *row, vt=vt) for row in P]
        cols = ["plane", "es", "volume", "volume_above", "coverES", "dark", "depth", "rhoW", "maxTau"]
        Rr = {c: np.array([r[c] for r in ref]) for c in cols}
        np.savez_compressed(out / ("ref-%s.npz" % name), **Rr)
        for ds, t in T.items():
            np.savez_compressed(out / ("cpp-%s-%g.npz" % (name, ds)), **{c: t[c] for c in t.dtype.names})
        rows = {}
        for ds, t in T.items():
            for setname in sorted(set(x.split("|")[0] for x in tag)):
                for lab in list(STATES) + ["14rg"]:
                    s = tags == setname + "|" + lab
                    if not s.any():
                        continue
                    row = {}
                    st_ = np.array([x.endswith("|" + lab) for x in tag])
                    for c in ("plane", "es", "volume"):
                        a, b = t[c][s], Rr[c][s]
                        lit = b > 1e-9 * max(Rr[c][st_].max(), 1e-300)
                        row[c + "_sum"] = float(abs(a[lit].sum() / b[lit].sum() - 1)) if lit.any() else 0.0
                        row[c + "_max"] = float(np.max(np.abs(a[lit] / b[lit] - 1))) if lit.any() else 0.0
                    row["hit_mismatch"] = int(((t["ce"][s] > 0) != (Rr["coverES"][s] > 0)).sum())
                    dep = (Rr["depth"][s] < 25) & (Rr["depth"][s] > 1e-3)
                    row["depth_max_rel"] = float(np.max(np.abs(t["depth"][s][dep] / Rr["depth"][s][dep] - 1))) if dep.any() else 0.0
                    rows["%g|%s|%s" % (ds, setname, lab)] = row
        report["variants"][name] = rows
        worst = {k: max(r[k] for kk, r in rows.items() if kk.startswith("0.005")) for k in rows[next(iter(rows))]}
        report.setdefault("seconds", {})[name] = time.perf_counter() - t0
        print(name, "%.0fs" % (time.perf_counter() - t0), {k: ("%.1e" % v if isinstance(v, float) else v) for k, v in worst.items()}, flush=True)
        rp.write_text(json.dumps(report, indent=1, allow_nan=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:] or None)
