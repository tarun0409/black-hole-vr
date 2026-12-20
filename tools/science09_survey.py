"""SCIENCE-01/09 whole-sphere surveys with the edge-control tracer (tools/science09/atmosphere09.cpp, rays mode, diagnostics and radial bins).

b = 2.06 throughout. P plane (original 6..200 support, the common denominator), E depth-one surface, V volume, Hy hybrid.
Per state, in addition to the /08 summary (tools/science08_survey.summarise on the first 44 fields: totals, legacy classes, no-hit
histograms):
  crosstab     ray status (hit, dark, missed, thin, other no-hit) x edge-crossing combination (inner only, outer only, both, neither) at three
               levels: legacy (the /08 window flags), slab (ordered crossings anywhere on the orbit with |z|/r <= 0.103) and gas (crossings
               with z/H below the profile cutoff at the edge); weight, luminous rays, V, E, signed and absolute V - E
  crossings    light-weighted first slab crossing heights, directions, image orders, foreground transmission and tau_v at each edge
  radial       sum w V per radial bin (attenuated contributions split at bin edges) for all rays, hit rays before and after the E hit, no-hit
               rays by slab group; E by the radius of its first physical hit; P by its plane radius; the closure of the bins against sum V
  sky          surviving sky: sum w exp(-depth) over escaping rays (term 0); weight stopped on the outer wall; capped (depth > 22) light
  paired       with --pair DIR holding the baseline's per-ray file for this state (same N, offset and ray grid): signed and absolute per-ray
               changes of V, E, V - E and Hy; the same on the fixed baseline ray groups; rays that gain or lose an E hit
With --save DIR, the per-ray file (w, P, E, V, Hy, ce and the baseline group code) is written for the key states.
Usage: python tools/science09_survey.py NAME RADII.txt N B DS [--model M.dat --p 2 --matched 0 --rin 6 --rout 200 --pad 1 --srcin 0 --srcout 0 --iwall 0
       --offset 0.5 --save DIR --pair DIR] --out DIR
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
import sys  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
import science08_survey as S8  # noqa: E402

EXE = ROOT / "tools" / "science09" / "build" / "atm09.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
FIELDS = S8.FIELDS + ("xgIn", "xsIn", "xmIn", "xzIn", "xdirIn", "xordIn", "xfgIn", "xtauIn", "xgOut", "xsOut", "xmOut", "xzOut", "xdirOut", "xordOut",
                      "xfgOut", "xtauOut", "nmid", "fgmid", "binsum", "binBsum")
EDGES = np.array([6, 6.0003, 6.001, 6.003, 6.01, 6.03, 6.05, 6.1, 6.15, 6.2, 6.25, 6.3, 6.4, 6.5, 6.75, 7, 7.5, 8, 8.5, 9, 10, 11, 12, 13.5, 15, 17, 20, 23, 27,
                  32, 40, 50, 65, 80, 100, 120, 140, 160, 170, 180, 185, 190, 193, 195, 197, 198, 199, 199.5, 199.8, 200], float)
NB = len(EDGES) - 1
KEYLAB = ("14rg", "5rg", "3rg", "horizon", "1.6rg", "1.25rg", "1rg", "last", "300rg")
STATUS = ("hit", "dark", "missed", "thin", "other")
COMBOS = ("inner_only", "outer_only", "both", "neither")
GROUPS = ("hit", "dark", "missed", "thin", "inner_only", "outer_only", "both", "neither")   # baseline ray groups (no-hit split by slab crossings)


def label_of(R):
    if abs(R / 300 - 1) < 1e-9:
        return "300rg"
    return S8.label_of(R)


def sha256(path):
    return S8.sha256(path)


def run_rays(R, N, B, ds, v, offset=0.5, exe=EXE):
    opts = ["rin=%r" % v["rin"], "rout=%r" % v["rout"], "pad=%r" % v["pad"], "srcin=%r" % v["srcin"], "srcout=%r" % v["srcout"]] + (["iwall=%d" % v["iwall"]] if v.get("iwall") else [])
    with tempfile.TemporaryDirectory() as folder:
        path, bpath = Path(folder) / "rays.bin", Path(folder) / "bins.bin"
        with open(path, "wb") as out:
            r = subprocess.run([str(exe), str(v["model"]), "rays", str(N), str(B), repr(ds), "0", "0", "2.06", repr(offset), repr(v["p"]), str(int(v["matched"])),
                                repr(v["eps"]), "0", "0", "0.0", "1", *opts, "bins=" + str(bpath)],
                               input=(repr(R) + "\n").encode(), stdout=out, stderr=subprocess.PIPE, check=True)
        raw = np.fromfile(path, dtype="<f8")
        bins = np.fromfile(bpath, dtype="<f4")
    if raw.size != N * N * len(FIELDS) or bins.size != N * N * 2 * NB:
        raise RuntimeError("unexpected record count %d / %d" % (raw.size, bins.size))
    return raw.reshape(N * N, len(FIELDS)), bins.reshape(N * N, 2, NB), r.stderr.decode().strip()


def col(x, name):
    return x[:, FIELDS.index(name)]


def status(x):
    ce, dk = col(x, "ce") > 0, col(x, "dark") > 0
    nh = ~ce
    missed = nh & (col(x, "missed") > 0)
    thin = nh & ~missed & (col(x, "thinRow") > 0)
    return {"hit": ce & ~dk, "dark": ce & dk, "missed": missed, "thin": thin, "other": nh & ~missed & ~thin}


def combos(fi, fo):
    return {"inner_only": fi & ~fo, "outer_only": ~fi & fo, "both": fi & fo, "neither": ~fi & ~fo}


def levels(x):
    return {"legacy": ((col(x, "entIn") > 0) | (col(x, "exIn") > 0), (col(x, "entOut") > 0) | (col(x, "exOut") > 0)),
            "slab": (col(x, "xsIn") > 0, col(x, "xsOut") > 0),
            "gas": (col(x, "xmIn") > 0, col(x, "xmOut") > 0)}


def groups(x):
    st = status(x)
    fi, fo = levels(x)["slab"]
    c = combos(fi, fo)
    code = np.full(x.shape[0], 255, np.uint8)
    for k, name in enumerate(GROUPS):
        m = st[name] if name in st else (st["other"] & c[name])
        code[m] = k
    assert (code < 255).all()
    return code


def sums(w, m, V, E):
    d = V - E
    return {"weight": float(w[m].sum()), "rays_lit": int((m & (V > 0)).sum()), "V": float((w * V)[m].sum()), "E": float((w * E)[m].sum()),
            "signed_VE": float((w * d)[m].sum()), "abs_VE": float((w * np.abs(d))[m].sum())}


def reduce(x, bins, R, N, pair=None):
    s = S8.summarise(x[:, :len(S8.FIELDS)], R, N)
    w, P, E, V, Hy = (col(x, k) for k in ("w", "plane", "es", "volume", "hyb"))
    st = status(x)
    lv = levels(x)
    s["crosstab"] = {lev: {a: {b: sums(w, st[a] & m, V, E) for b, m in combos(fi, fo).items()} for a in STATUS} for lev, (fi, fo) in lv.items()}
    lw = w * V
    cr = {}
    for e, tag in ((0, "In"), (1, "Out")):
        sl = col(x, "xs" + tag) > 0
        m = sl & (V > 0)
        tot = lw[m].sum()
        cr[tag] = {"slab_crossing_weight": float(w[sl].sum()), "slab_crossing_V": float(tot),
                   "geometric_crossing_weight": float(w[col(x, "xg" + tag) > 0].sum()), "gas_crossing_weight": float(w[col(x, "xm" + tag) > 0].sum()),
                   "gas_crossing_V": float(lw[col(x, "xm" + tag) > 0].sum()),
                   "z_hist": S8.hist(col(x, "xz" + tag)[m], lw[m], [0, 0.002, 0.01, 0.05, 0.1, 0.3, 1, 3, 10, 30, 1e9]) if tot else [],
                   "outward_share": float(lw[m & (col(x, "xdir" + tag) > 0)].sum() / tot) if tot else 0.0,
                   "order_hist": S8.hist(col(x, "xord" + tag)[m], lw[m], [0, 1, 2, 3, 4, 1e9]) if tot else [],
                   "fg_hist": S8.hist(col(x, "xfg" + tag)[m], lw[m], [0, 1e-6, 1e-3, 0.1, 0.5, 0.9, 0.99, 1.0000001]) if tot else [],
                   "tau_hist": S8.hist(col(x, "xtau" + tag)[m], lw[m], [-1.5, 0, 1e-9, 1e-3, 0.1, 1, 10, 1e12]) if tot else []}
    nm = col(x, "nmid")
    cr["midplane"] = {"weight_by_count": [float(w[nm == k].sum()) for k in range(4)] + [float(w[nm >= 4].sum())],
                      "V_by_count": [float(lw[nm == k].sum()) for k in range(4)] + [float(lw[nm >= 4].sum())]}
    s["crossings"] = cr
    # radial bins
    bt, bb = bins[:, 0].astype(np.float64), bins[:, 1].astype(np.float64)
    wv = w[:, None]
    nh = ~(col(x, "ce") > 0)
    hit = st["hit"]
    fi, fo = lv["slab"]
    cb = combos(fi, fo)
    rad = {"edges": EDGES.tolist(), "V_all": (wv * bt).sum(0).tolist(), "V_hit_before": (wv * bb)[hit].sum(0).tolist(),
           "V_hit_after": (wv * (bt - bb))[hit].sum(0).tolist(), "V_nohit": (wv * bt)[nh].sum(0).tolist(),
           "V_nohit_by_slab": {k: (wv * bt)[nh & m].sum(0).tolist() for k, m in cb.items()},
           "V_dark": (wv * bt)[st["dark"]].sum(0).tolist()}
    he = np.clip(np.digitize(col(x, "rhoe"), EDGES) - 1, 0, NB - 1)
    hp = np.clip(np.digitize(col(x, "rhop"), EDGES) - 1, 0, NB - 1)
    rad["E_by_hit_radius"] = np.bincount(he[hit], weights=(w * E)[hit], minlength=NB).tolist()
    rad["E_hits_by_radius"] = np.bincount(he[hit], weights=w[hit], minlength=NB).tolist()
    cp = col(x, "cp") > 0
    rad["P_by_radius"] = np.bincount(hp[cp], weights=(w * P)[cp], minlength=NB).tolist()
    rad["closure_V"] = float((wv * bt).sum() / s["sum_V"] - 1) if s["sum_V"] else 0.0
    rad["closure_V_field"] = float((w * col(x, "binsum")).sum() / s["sum_V"] - 1) if s["sum_V"] else 0.0
    rad["closure_before"] = float((w * col(x, "binBsum"))[hit].sum() / (w * col(x, "vbefore"))[hit].sum() - 1) if hit.any() else 0.0
    s["radial"] = rad
    dep = np.minimum(col(x, "depth"), 40.0)
    term = col(x, "term")
    s["sky"] = {"escaping_weight": float(w[term == 0].sum()), "surviving_sky": float((w * np.exp(-dep))[term == 0].sum()),
                "surviving_sky_hit": float((w * np.exp(-dep))[(term == 0) & (col(x, "ce") > 0)].sum()),
                "wall_weight": float(w[col(x, "wall") > 0].sum()), "wall_transmitted": float((w * col(x, "wall")).sum()),
                "capped_V": float(lw[col(x, "capped") > 0].sum()), "capped_weight": float(w[col(x, "capped") > 0].sum())}
    s["group_sums"] = {g: sums(w, groups(x) == k, V, E) for k, g in enumerate(GROUPS)}
    s["group_P"] = {g: float((w * P)[groups(x) == k].sum()) for k, g in enumerate(GROUPS)}
    if pair is not None:
        z = pair
        if not (np.array_equal(z["w"], w)):
            raise RuntimeError("paired file has a different ray grid")
        g0 = z["group"]
        dV, dE, dHy = V - z["V"], E - z["E"], Hy - z["Hy"]
        dD = dV - dE
        ce0, ce1 = z["ce"] > 0, col(x, "ce") > 0
        pr = {"abs_dV": float((w * np.abs(dV)).sum()), "abs_dE": float((w * np.abs(dE)).sum()), "abs_dD": float((w * np.abs(dD)).sum()),
              "abs_dHy": float((w * np.abs(dHy)).sum()), "signed_dV": float((w * dV).sum()), "signed_dE": float((w * dE).sum()),
              "signed_dD": float((w * dD).sum()), "max_abs_dV_ray": float(np.abs(dV).max()), "rays_changed_V": int((dV != 0).sum()),
              "by_group": {g: {"weight": float(w[g0 == k].sum()), "signed_dV": float((w * dV)[g0 == k].sum()), "signed_dE": float((w * dE)[g0 == k].sum()),
                               "signed_dD": float((w * dD)[g0 == k].sum()), "abs_dV": float((w * np.abs(dV))[g0 == k].sum()),
                               "abs_dE": float((w * np.abs(dE))[g0 == k].sum()), "abs_dD": float((w * np.abs(dD))[g0 == k].sum())} for k, g in enumerate(GROUPS)},
              "hit_change": {}}
        for name, m in (("gain", ce1 & ~ce0), ("lose", ~ce1 & ce0), ("keep_hit", ce1 & ce0), ("keep_nohit", ~ce1 & ~ce0)):
            pr["hit_change"][name] = {"rays": int(m.sum()), "weight": float(w[m].sum()), "signed_dV": float((w * dV)[m].sum()), "signed_dE": float((w * dE)[m].sum()),
                                      "signed_dD": float((w * dD)[m].sum()), "abs_dD": float((w * np.abs(dD))[m].sum())}
        s["paired"] = pr
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("radii")
    ap.add_argument("N", type=int)
    ap.add_argument("B", type=int)
    ap.add_argument("ds", type=float)
    ap.add_argument("--model", type=Path, default=MODEL)
    ap.add_argument("--p", type=float, default=2.0)
    ap.add_argument("--matched", type=int, default=0)
    ap.add_argument("--eps", type=float, default=1e-12)
    ap.add_argument("--rin", type=float, default=6.0)
    ap.add_argument("--rout", type=float, default=200.0)
    ap.add_argument("--pad", type=float, default=1.0)
    ap.add_argument("--srcin", type=float, default=0.0)
    ap.add_argument("--srcout", type=float, default=0.0)
    ap.add_argument("--iwall", type=int, default=0)
    ap.add_argument("--offset", type=float, default=0.5)
    ap.add_argument("--save", type=Path, help="directory for the per-ray files of the key states (baselines)")
    ap.add_argument("--pair", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    v = {"model": str(Path(a.model).resolve()), "p": a.p, "matched": a.matched, "eps": a.eps, "rin": a.rin, "rout": a.rout, "pad": a.pad, "srcin": a.srcin,
         "srcout": a.srcout, "iwall": a.iwall}
    radii = [float(t) for t in Path(a.radii).read_text().split()]
    a.out.mkdir(parents=True, exist_ok=True)
    meta = {"name": a.name, "N": a.N, "B": a.B, "ds": a.ds, "offset": a.offset, "variant": {**v, "model": Path(a.model).name}, "slope": 2.06,
            "threads": os.environ.get("OMP_NUM_THREADS"), "exe_sha256": sha256(EXE), "model_sha256": sha256(a.model),
            "source_sha256": sha256(ROOT / "tools" / "science09" / "atmosphere09.cpp"), "pair": str(a.pair.name) if a.pair else None, "states": []}
    t_all = time.perf_counter()
    for R in radii:
        t0 = time.perf_counter()
        x, bins, log = run_rays(R, a.N, a.B, a.ds, v, a.offset)
        tr = time.perf_counter() - t0
        lab = label_of(R)
        pz = None
        pf = (a.pair / ("rays-%s.npz" % lab)) if (a.pair and lab) else None
        if pf is not None and pf.exists():
            pz = dict(np.load(pf))
        s = reduce(x, bins, R, a.N, pz)
        s["trace_seconds"], s["tracer_log"], s["label"] = tr, log, lab
        meta["states"].append(s)
        if a.save and lab:
            a.save.mkdir(parents=True, exist_ok=True)
            f = a.save / ("rays-%s.npz" % lab)
            np.savez_compressed(f, w=col(x, "w"), P=col(x, "plane"), E=col(x, "es"), V=col(x, "volume"), Hy=col(x, "hyb"), ce=col(x, "ce"), group=groups(x),
                                rhoe=col(x, "rhoe"), alpha=col(x, "alpha"), psi=col(x, "psi"), xsIn=col(x, "xsIn"), xsOut=col(x, "xsOut"), thinRow=col(x, "thinRow"),
                                maxTau=col(x, "maxTau"), depth=col(x, "depth"))
            s["saved"] = {"file": f.name, "sha256": sha256(f)}
        extra = ""
        if "paired" in s:
            p = s["paired"]
            extra = " | paired dV %.3e dD %.3e |dD| %.3e" % (p["signed_dV"] / s["sum_P"], p["signed_dD"] / s["sum_P"], p["abs_dD"] / s["sum_P"])
        print("%s R=%.6g %.1fs V/E-1 %+.4f%% (V-E)/P %+.5f%% closure %.1e%s" % (a.name, R, tr, 100 * (s["sum_V"] / s["sum_E"] - 1),
                                                                         100 * (s["sum_V"] - s["sum_E"]) / s["sum_P"], s["radial"]["closure_V"], extra), flush=True)
        del x, bins
    meta["total_seconds"] = time.perf_counter() - t_all
    (a.out / (a.name + ".json")).write_text(json.dumps(meta, indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
