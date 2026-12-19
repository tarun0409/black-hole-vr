"""SCIENCE-01/07 whole-sphere surveys with the two-basis tracer (tools/science07/atmosphere07.cpp, "rays" mode).

For each observer radius the tracer writes one float64 record per ray (see FIELDS). This script reduces the records of one state at
a time to a compact JSON summary and, on request, keeps the per-ray arrays of chosen states as compressed NPZ.

  basis   per model M in (P plane, E depth-one surface, V distributed volume): the sums of w*A and w*B over the sphere, where w is
          the ray's quadrature weight (dOmega / 4 pi). Any slope b follows exactly: M_b = (sum wA + b sum wB) / (1 + 2b/3).
  spatial for each slope in SLOPES the integrated absolute differences sum w|V_b - E_b|, |V_b - P_b|, |E_b - P_b|, and for each pair of
          slopes the change of the signed volume-minus-surface residual, sum w|(V - E)_b1 - (V - E)_b2|.
  where   shares of the volume-minus-surface light (signed and absolute) by angular bin (the grid's t, which for R <= 3 runs from
          the escape boundary t -> 0 to the axis), by the surface's emission radius and cosine, and on rays without a surface.
  milne   the plane and the surface with the flux-normalised Thomson and isotropic Milne laws (tools/data/science07/milne.csv) in place
          of the linear law: sum w A f(mu). No volume counterpart: an emergent law does not define a volume source.
  samples the effective number of rays, (sum c)^2 / sum c^2 for c = w V_b, and the brightest one and two rays' shares.

Usage:
  python tools/science07_survey.py NAME RADII.txt N B DS [--ff F --ffmode M --offset O --keep STATE,...] --out DIR
The tracer runs once per radius with OMP_NUM_THREADS from the environment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "tools" / "science07" / "build" / "atm07.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
FIELDS = ("i", "j", "w", "alpha", "psi", "pA", "pB", "eA", "eB", "vA", "vB", "plane", "es", "volume",
          "cp", "ce", "occ", "muz", "mue", "rhop", "rhoe", "height", "wall", "dark")
SLOPES = (0.0, 1.0, 1.5, 2.06)
PAIRS = ((2.06, 1.5), (2.06, 0.0), (1.5, 0.0))
RHO_EDGES = (6.0, 6.05, 6.5, 8.0, 12.0, 20.0, 50.0, 200.0001)
MU_EDGES = (0.0, 0.03, 0.1, 0.25, 0.5, 0.75, 1.000001)
LABELS = {14.0: "14rg", 8.0: "8rg", 5.0: "5rg", 2.0: "horizon", 0.750363429512: "last"}


def label_of(R):
    """The display state a survey radius stands for (the survey lists 14, 8, 5, 2 and 0.750363429512; the display frames are within 1e-3)."""
    return next((v for k, v in LABELS.items() if abs(R / k - 1) < 1e-3), "")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def milne_laws():
    t = np.loadtxt(ROOT / "tools" / "data" / "science07" / "milne.csv", delimiter=",", skiprows=2)
    return {"thomson": (t[:, 0], t[:, 1]), "isotropic": (t[:, 0], t[:, 3])}


def run_rays(R, N, B, ds, ff=0.0, ffmode=0, offset=0.5, slope=2.06, exe=EXE, model=MODEL):
    """Trace one state; return a structured float64 array (one row per ray, rays skipped by the tracer have w = 0)."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rays.bin"
        with open(path, "wb") as out:
            subprocess.run([str(exe), str(model), "rays", str(N), str(B), repr(ds), repr(ff), str(ffmode), repr(slope), repr(offset)],
                           input=(repr(R) + "\n").encode(), stdout=out, check=True)
        raw = np.fromfile(path, dtype="<f8")
    if raw.size != N * N * len(FIELDS):
        raise RuntimeError("unexpected record count %d" % raw.size)
    return raw.reshape(N * N, len(FIELDS))


def col(x, name):
    return x[:, FIELDS.index(name)]


def light(x, model, b):
    A, Bv = col(x, model + "A"), col(x, model + "B")
    return (A + b * Bv) / (1 + 2 * b / 3)


def concentration(c):
    c = np.asarray(c, float)
    s, s2 = c.sum(), (c * c).sum()
    srt = np.sort(c)[::-1]
    return {"n_eff": float(s * s / s2) if s2 > 0 else 0.0, "top1": float(srt[0] / s) if s > 0 else 0.0,
            "top2": float(srt[:2].sum() / s) if s > 0 else 0.0, "nonzero": int((c > 0).sum())}


def binned(values, key, edges, extra_mask=None):
    idx = np.digitize(key, edges) - 1
    out = []
    for k in range(len(edges) - 1):
        m = idx == k
        if extra_mask is not None:
            m &= extra_mask
        out.append(float(values[m].sum()))
    return out


def summarise(x, R, N):
    w = col(x, "w")
    s = {"R": R, "N": N, "rays": int((w > 0).sum()), "weight_sum": float(w.sum())}
    for m in "pev":
        for k in "AB":
            s["sum_" + m + k] = float((w * col(x, m + k)).sum())
    for k in ("plane", "es", "volume", "cp", "ce", "occ", "wall", "dark", "height"):
        s["sum_" + k] = float((w * col(x, k)).sum())
    s["less_cover"] = float((w * np.maximum(0, col(x, "cp") - col(x, "occ"))).sum())
    s["more_cover"] = float((w * np.maximum(0, col(x, "occ") - col(x, "cp"))).sum())
    s["milne"] = {}
    for name, (mu, f) in milne_laws().items():
        s["milne"][name] = {"plane": float((w * col(x, "pA") * np.interp(np.clip(col(x, "muz"), 0, 1), mu, f)).sum()),
                            "es": float((w * col(x, "eA") * np.interp(np.clip(col(x, "mue"), 0, 1), mu, f)).sum())}
    s["volume_no_surface"] = {str(b): float((w * light(x, "v", b) * (col(x, "ce") == 0)).sum()) for b in SLOPES}
    L = {b: {m: light(x, m, b) for m in "pev"} for b in SLOPES}
    s["abs"] = {str(b): {"VE": float((w * np.abs(L[b]["v"] - L[b]["e"])).sum()), "VP": float((w * np.abs(L[b]["v"] - L[b]["p"])).sum()),
                         "EP": float((w * np.abs(L[b]["e"] - L[b]["p"])).sum())} for b in SLOPES}
    s["residual_change"] = {"%g-%g" % p: float((w * np.abs((L[p[0]]["v"] - L[p[0]]["e"]) - (L[p[1]]["v"] - L[p[1]]["e"]))).sum()) for p in PAIRS}
    s["samples"] = {str(b): {m: concentration(w * L[b][m]) for m in "pev"} for b in SLOPES}
    # where the volume-minus-surface light lies
    t = (col(x, "i") + 0.5) / N
    tb = np.minimum((t * 16).astype(int), 15)
    ce = col(x, "ce") > 0
    where = {}
    for b in (2.06, 1.5, 0.0):
        d = w * (L[b]["v"] - L[b]["e"])
        where[str(b)] = {"t16_signed": [float(d[tb == k].sum()) for k in range(16)], "t16_abs": [float(np.abs(d[tb == k]).sum()) for k in range(16)],
                         "rho_e_signed": binned(d, col(x, "rhoe"), RHO_EDGES, ce), "rho_e_abs": binned(np.abs(d), col(x, "rhoe"), RHO_EDGES, ce),
                         "mu_e_signed": binned(d, col(x, "mue"), MU_EDGES, ce), "mu_e_abs": binned(np.abs(d), col(x, "mue"), MU_EDGES, ce),
                         "no_surface_signed": float(d[~ce].sum()), "no_surface_abs": float(np.abs(d[~ce]).sum()),
                         "dark_surface_signed": float(d[col(x, "dark") > 0].sum())}
    where["t16_volume_light_2.06"] = [float((w * L[2.06]["v"])[tb == k].sum()) for k in range(16)]
    s["where"] = where
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("radii")
    ap.add_argument("N", type=int)
    ap.add_argument("B", type=int)
    ap.add_argument("ds", type=float)
    ap.add_argument("--ff", type=float, default=0.0)
    ap.add_argument("--ffmode", type=int, default=0)
    ap.add_argument("--offset", type=float, default=0.5)
    ap.add_argument("--keep", default="")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    radii = [float(v) for v in Path(a.radii).read_text().split()]
    keep = set(filter(None, a.keep.split(",")))
    a.out.mkdir(parents=True, exist_ok=True)
    meta = {"name": a.name, "N": a.N, "B": a.B, "ds": a.ds, "ff": a.ff, "ffmode": a.ffmode, "offset": a.offset,
            "threads": os.environ.get("OMP_NUM_THREADS"), "exe_sha256": sha256(EXE), "model_sha256": sha256(MODEL),
            "source_sha256": sha256(ROOT / "tools" / "science07" / "atmosphere07.cpp"), "states": []}
    t_all = time.perf_counter()
    for R in radii:
        t0 = time.perf_counter()
        x = run_rays(R, a.N, a.B, a.ds, a.ff, a.ffmode, a.offset)
        trace_s = time.perf_counter() - t0
        s = summarise(x, R, a.N)
        s["trace_seconds"] = trace_s
        meta["states"].append(s)
        label = label_of(R)
        if label and label in keep:
            np.savez_compressed(a.out / ("%s-%s-rays.npz" % (a.name, label)), **{k: x[:, i] for i, k in enumerate(FIELDS)})
        print("%s R=%.6g %.1fs V/E-1(2.06)=%+.5f%%" % (a.name, R, trace_s, 100 * ((s["sum_vA"] + 2.06 * s["sum_vB"]) / (s["sum_eA"] + 2.06 * s["sum_eB"]) - 1)),
              flush=True)
        del x
    meta["total_seconds"] = time.perf_counter() - t_all
    (a.out / (a.name + ".json")).write_text(json.dumps(meta, indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
