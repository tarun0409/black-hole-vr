"""SCIENCE-01/08 whole-sphere surveys with the variant tracer (tools/science08/atmosphere08.cpp, "rays" mode, diagnostics on).

The limb slope is fixed at b = 2.06 (no slope sweep in /08); the tracer's direct values are used: P plane, E depth-one surface, V volume,
Hy the diagnostic hybrid (E on rays that hit E, V on rays that miss it).

Per state the summary holds
  totals      sum w X for X in P, E, V, Hy and the coverages, w the ray's dOmega/4pi weight.
  accounting  mutually exclusive ray classes whose V, E, signed V - E and |V - E| add up to the state totals:
                hit       E hit a lit face; V split into V emitted before the segment holding the hit ("above") and the rest ("below")
                dark      E stopped on an unlit cylinder wall (radial entry inside |z| <= face)
                missed    no E hit, but a dip below the face was found between nodes (a missed root)
                thin      no E hit; the ray crossed rows with tau0 < 1 (no depth-one solution)
                inner     no E hit; the ray entered or left the annulus through its inner cylinder (rho = 6, the ISCO edge of the support)
                outer     no E hit; otherwise entered or left through the outer cylinder (rho = 200)
                shallow   no E hit otherwise: never at tau_v >= 1 on supported nodes and no dip found: a genuinely shallow crossing
                deep      no E hit although tau_v >= 1 at a node (should be empty)
  no-hit      for no-hit rays, light-weighted distributions of the minimum height (h/H), greatest vertical depth, cumulative comoving
              line-of-sight depth, emission-weighted radius and height, light by crossing window, termination and depth cap.
  where       V - E by grid angle t (16 bins; for R <= 3, t -> 0 is the escape-cone edge) and by azimuth psi (8 bins), for all rays and
              for no-hit rays.
  shear       light-weighted |Omega/Omega_cyl - 1| in V (rotation variants).
Usage: python tools/science08_survey.py NAME RADII.txt N B DS [--p 2 --matched 0 --eps 1e-12 --length 0 --rot 0 --eta 0 --offset 0.5 --keep ...] --out DIR
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "tools" / "science08" / "build" / "atm08.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
FIELDS = ("i", "j", "w", "alpha", "psi", "pA", "pB", "eA", "eB", "vA", "vB", "plane", "es", "volume", "cp", "ce", "occ", "muz", "mue", "rhop",
          "rhoe", "height", "wall", "dark", "vbefore", "minS", "maxTau", "minDist", "rhoW", "win1", "win2", "win3", "entIn", "entOut", "thinRow",
          "missed", "term", "capped", "shearW", "depth", "moment", "hyb", "exIn", "exOut")
LABELS = {14.0: "14rg", 8.0: "8rg", 5.0: "5rg", 3.0: "3rg", 2.0: "horizon", 1.6: "1.6rg", 1.25: "1.25rg", 1.0: "1rg", 0.750363429512: "last"}
CLASSES = ("hit", "dark", "missed", "thin", "inner", "outer", "shallow", "deep")


def label_of(R):
    return next((v for k, v in LABELS.items() if abs(R / k - 1) < 1e-3), "")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def args_of(v):
    return [repr(v["p"]), str(int(v["matched"])), repr(v["eps"]), str(v["length"]), str(v["rot"]), repr(v["eta"]), "1"]


def run_rays(R, N, B, ds, v, offset=0.5, exe=EXE, model=MODEL):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rays.bin"
        with open(path, "wb") as out:
            r = subprocess.run([str(exe), str(model), "rays", str(N), str(B), repr(ds), "0", "0", "2.06", repr(offset), *args_of(v)],
                               input=(repr(R) + "\n").encode(), stdout=out, stderr=subprocess.PIPE, check=True)
        raw = np.fromfile(path, dtype="<f8")
    if raw.size != N * N * len(FIELDS):
        raise RuntimeError("unexpected record count %d" % raw.size)
    return raw.reshape(N * N, len(FIELDS)), r.stderr.decode().strip()


def col(x, name):
    return x[:, FIELDS.index(name)]


def classes(x):
    ce, dark = col(x, "ce") > 0, col(x, "dark") > 0
    nh = ~ce
    missed = nh & (col(x, "missed") > 0)
    thin = nh & ~missed & (col(x, "thinRow") > 0)
    inner = nh & ~missed & ~thin & ((col(x, "entIn") > 0) | (col(x, "exIn") > 0))
    outer = nh & ~missed & ~thin & ~inner & ((col(x, "entOut") > 0) | (col(x, "exOut") > 0))
    rest = nh & ~missed & ~thin & ~inner & ~outer
    deep = rest & (col(x, "maxTau") >= 1)
    return {"hit": ce & ~dark, "dark": ce & dark, "missed": missed, "thin": thin, "inner": inner, "outer": outer, "shallow": rest & ~deep, "deep": deep}


def hist(values, weights, edges):
    idx = np.clip(np.digitize(values, edges) - 1, 0, len(edges) - 2)
    out = np.zeros(len(edges) - 1)
    np.add.at(out, idx, weights)
    tot = weights.sum()
    return (out / tot).tolist() if tot > 0 else out.tolist()


def summarise(x, R, N):
    w = col(x, "w")
    P, E, V, Hy = (col(x, k) for k in ("plane", "es", "volume", "hyb"))
    s = {"R": R, "N": N, "rays": int((w > 0).sum()), "weight_sum": float(w.sum())}
    for k, a in (("P", P), ("E", E), ("V", V), ("Hy", Hy)):
        s["sum_" + k] = float((w * a).sum())
    for m in "pev":
        for k in "AB":
            s["sum_" + m + k] = float((w * col(x, m + k)).sum())
    for k in ("cp", "ce", "occ", "wall", "dark"):
        s["sum_" + k] = float((w * col(x, k)).sum())
    s["sum_cover_Hy"] = float((w * np.where(col(x, "ce") > 0, 1.0, col(x, "occ"))).sum())
    d = V - E
    s["abs_VE"], s["abs_HyV"], s["abs_VP"], s["abs_EP"] = (float((w * np.abs(a)).sum()) for a in (d, Hy - V, V - P, E - P))
    C = classes(x)
    acc = {}
    for name, m in C.items():
        acc[name] = {"weight": float(w[m].sum()), "rays": int(m.sum()), "V": float((w * V)[m].sum()), "E": float((w * E)[m].sum()),
                     "signed_VE": float((w * d)[m].sum()), "abs_VE": float((w * np.abs(d))[m].sum())}
    vb = col(x, "vbefore")
    hit = C["hit"]
    acc["hit"]["V_above"] = float((w * vb)[hit].sum())
    acc["hit"]["V_below"] = float((w * (V - vb))[hit].sum())
    acc["hit"]["below_minus_E"] = float((w * (V - vb - E))[hit].sum())
    acc["hit"]["abs_below_minus_E"] = float((w * np.abs(V - vb - E))[hit].sum())
    s["accounting"] = acc
    s["accounting_closure"] = {k: float(sum(acc[c][k] for c in CLASSES) / s[t] - 1) if s[t] else 0.0
                               for k, t in (("V", "sum_V"), ("E", "sum_E"), ("abs_VE", "abs_VE"))}
    nh = ~(col(x, "ce") > 0) & (V > 0)
    lw = w * V
    s["nohit"] = {
        "V": float(lw[nh].sum()),
        "minS_hist": hist(col(x, "minS")[nh], lw[nh], [0, 1, 2, 3, 3.5, 4, 4.5, 5, 6, 7, 9, 1e9]),
        "maxTau_hist": hist(col(x, "maxTau")[nh], lw[nh], [0, 1e-3, 1e-2, 0.05, 0.1, 0.2, 0.5, 1, 1e12]),
        "depth_hist": hist(col(x, "depth")[nh], lw[nh], [0, 0.01, 0.1, 0.3, 1, 3, 10, 22, 1e9]),
        "rho_hist": hist(np.where(V > 0, col(x, "rhoW") / np.where(V > 0, V, 1), 0)[nh], lw[nh], [6, 6.05, 6.5, 8, 12, 20, 50, 200.1]),
        "height_hist": hist(np.where(V > 0, col(x, "height") / np.where(V > 0, V, 1), 0)[nh], lw[nh], [0, 2, 3, 3.5, 4, 4.5, 5, 6, 9, 1e9]),
        "windows": [float((w * col(x, k))[nh].sum()) for k in ("win1", "win2", "win3")],
        "term": [float(lw[nh & (col(x, "term") == t)].sum()) for t in range(4)],
        "capped": float(lw[nh & (col(x, "capped") > 0)].sum()),
        "los_thick": float(lw[nh & (col(x, "depth") > 1)].sum()),
        "signed_by_los": [float((w * (V - E))[nh & (col(x, "depth") <= 1)].sum()), float((w * (V - E))[nh & (col(x, "depth") > 1)].sum())],
        "mean_minS": float((lw * col(x, "minS"))[nh].sum() / lw[nh].sum()) if lw[nh].sum() else 0.0,
        "mean_maxTau": float((lw * col(x, "maxTau"))[nh].sum() / lw[nh].sum()) if lw[nh].sum() else 0.0,
        "mean_depth": float((lw * col(x, "depth"))[nh].sum() / lw[nh].sum()) if lw[nh].sum() else 0.0,
        "min_minDist": float(col(x, "minDist")[nh].min()) if nh.any() else 0.0,
    }
    s["shear_weighted"] = float((w * col(x, "shearW")).sum() / s["sum_V"]) if s["sum_V"] else 0.0
    t = (col(x, "i") + 0.5) / N
    tb = np.minimum((t * 16).astype(int), 15)
    pb = np.minimum((col(x, "psi") / (2 * np.pi) * 8).astype(int), 7)
    nhm = ~(col(x, "ce") > 0)
    s["where"] = {"t16_signed": [float((w * d)[tb == k].sum()) for k in range(16)], "t16_abs": [float((w * np.abs(d))[tb == k].sum()) for k in range(16)],
                  "t16_nohit_signed": [float((w * d)[(tb == k) & nhm].sum()) for k in range(16)],
                  "t16_V": [float((w * V)[tb == k].sum()) for k in range(16)],
                  "psi8_signed": [float((w * d)[pb == k].sum()) for k in range(8)], "psi8_nohit_signed": [float((w * d)[(pb == k) & nhm].sum()) for k in range(8)]}
    c = w * V
    srt = np.sort(c)[::-1]
    s["samples_V"] = {"n_eff": float(c.sum() ** 2 / (c * c).sum()) if c.sum() else 0.0, "top2": float(srt[:2].sum() / c.sum()) if c.sum() else 0.0}
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("radii")
    ap.add_argument("N", type=int)
    ap.add_argument("B", type=int)
    ap.add_argument("ds", type=float)
    ap.add_argument("--p", type=float, default=2.0)
    ap.add_argument("--matched", type=int, default=0)
    ap.add_argument("--eps", type=float, default=1e-12)
    ap.add_argument("--length", type=int, default=0)
    ap.add_argument("--rot", type=int, default=0)
    ap.add_argument("--eta", type=float, default=0.0)
    ap.add_argument("--offset", type=float, default=0.5)
    ap.add_argument("--keep", default="")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    v = {"p": a.p, "matched": a.matched, "eps": a.eps, "length": a.length, "rot": a.rot, "eta": a.eta}
    radii = [float(t) for t in Path(a.radii).read_text().split()]
    keep = set(filter(None, a.keep.split(",")))
    a.out.mkdir(parents=True, exist_ok=True)
    meta = {"name": a.name, "N": a.N, "B": a.B, "ds": a.ds, "offset": a.offset, "variant": v, "slope": 2.06, "threads": os.environ.get("OMP_NUM_THREADS"),
            "exe_sha256": sha256(EXE), "model_sha256": sha256(MODEL), "source_sha256": sha256(ROOT / "tools" / "science08" / "atmosphere08.cpp"), "states": []}
    t_all = time.perf_counter()
    for R in radii:
        t0 = time.perf_counter()
        x, log = run_rays(R, a.N, a.B, a.ds, v, a.offset)
        tr = time.perf_counter() - t0
        s = summarise(x, R, a.N)
        s["trace_seconds"], s["tracer_log"] = tr, log
        meta["states"].append(s)
        lab = label_of(R)
        if lab and lab in keep:
            np.savez_compressed(a.out / ("%s-%s-rays.npz" % (a.name, lab)), **{k: x[:, i] for i, k in enumerate(FIELDS)})
        nh = sum(s["accounting"][c]["signed_VE"] for c in CLASSES if c not in ("hit", "dark"))
        print("%s R=%.6g %.1fs V/E-1 %+.4f%% no-hit share of net %.3f, of V %.4f, closure %s" % (
            a.name, R, tr, 100 * (s["sum_V"] / s["sum_E"] - 1), nh / (s["sum_V"] - s["sum_E"]),
            sum(s["accounting"][c]["V"] for c in CLASSES if c not in ("hit", "dark")) / s["sum_V"],
            {k: "%.1e" % v_ for k, v_ in s["accounting_closure"].items()}), flush=True)
        del x
    meta["total_seconds"] = time.perf_counter() - t_all
    (a.out / (a.name + ".json")).write_text(json.dumps(meta, indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
