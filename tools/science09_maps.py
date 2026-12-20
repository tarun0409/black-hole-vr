"""SCIENCE-01/09 matched display maps for the edge interventions (b = 2.06), in the /08 map format (tools/science08_maps.py).

  bake      python tools/science09_maps.py bake OUT_DIR VARIANT [state ...]
            One trace per variant and state (tools/science09/atmosphere09.cpp "map" mode, 4096 x 2048 rays, step 0.02, matched sub-pixel
            coverage), averaged 2 x 2 in float64 -> OUT_DIR/basis/VARIANT-STATE.npz (float32): P, E, V, hybrid XYZ and the four coverages.
  pack      python tools/science09_maps.py pack OUT_DIR -> OUT_DIR/data/STATE.npz and manifest.json for tools/science08/replay08.py (unchanged)
Variants: base (the /08 baseline), the taper tables of tools/science09_edges.py (MODELS_DIR), and the profile tails.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science08_maps as M8  # noqa: E402

EXE = ROOT / "tools" / "science09" / "build" / "atm09.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
MODELS_DIR = ROOT / "renders" / "refinements" / "SCIENCE-01" / "09" / "cpu" / "models"
STATES = ("opening-300rg", "5rg", "horizon", "1.25rg", "last")
# name -> (model table, p, rin, rout, srcin, srcout)
VARIANTS = {"base": (None, 2.0, 6.0, 200.0, 0.0, 0.0),
            "ti0.25": ("ti0.25.dat", 2.0, 6.0, 200.0, 0.0, 0.0), "ti1": ("ti1.dat", 2.0, 6.0, 200.0, 0.0, 0.0),
            "to1": ("to1.dat", 2.0, 6.0, 200.0, 0.0, 0.0), "to5": ("to5.dat", 2.0, 6.0, 200.0, 0.0, 0.0), "to20": ("to20.dat", 2.0, 6.0, 200.0, 0.0, 0.0),
            "tio1-20": ("tio1-20.dat", 2.0, 6.0, 200.0, 0.0, 0.0),
            "p15": (None, 1.5, 6.0, 200.0, 0.0, 0.0), "p15-tio1-20": ("tio1-20.dat", 1.5, 6.0, 200.0, 0.0, 0.0)}
MODELS = M8.MODELS
sha256 = M8.sha256
present = M8.present


def model_path(v):
    return MODEL if v[0] is None else MODELS_DIR / v[0]


def bake(out, variant, states=STATES, n=4096, substeps=1024, ds=0.02):
    out = Path(out)
    (out / "basis").mkdir(parents=True, exist_ok=True)
    v = VARIANTS[variant]
    mp = model_path(v)
    info_path = out / "basis.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {"N": n, "substeps": substeps, "ds": ds, "runs": {}}
    for label in states:
        st = present(label)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rays.bin"
            t = time.perf_counter()
            with path.open("wb") as stream:
                r = subprocess.run([str(EXE), str(mp), "map", str(n), str(substeps), repr(ds), "0", "0", "2.06", "0.5", repr(float(v[1])), "0", "1e-12",
                                    "0", "0", "0.0", "0", "rin=%r" % v[2], "rout=%r" % v[3], "srcin=%r" % v[4], "srcout=%r" % v[5]],
                                   input=(repr(st["R"]) + "\n").encode(), stdout=stream, stderr=subprocess.PIPE, check=True)
            trace = time.perf_counter() - t
            raw = np.memmap(path, dtype="<f4", mode="r", shape=(n // 2, n, 16))
            if not (np.isfinite(raw).all() and raw[:, :, 12:].min() >= 0 and raw[:, :, 12:].max() <= 1):
                raise RuntimeError("invalid rays " + label)
            avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(16)], -1)
            del raw
        dest = out / "basis" / ("%s-%s.npz" % (variant, label))
        np.savez_compressed(dest, fields=avg.astype(np.float32))
        info["runs"]["%s-%s" % (variant, label)] = {"variant": variant, "params": list(v), "model_sha256": sha256(mp), "R": st["R"], "frame": st["frame"],
                                                     "trace_seconds": trace, "sha256": sha256(dest), "tracer_log": r.stderr.decode().strip(),
                                                     "exe_sha256": sha256(EXE), "source_sha256": sha256(ROOT / "tools" / "science09" / "atmosphere09.cpp")}
        info_path.write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(variant, label, "trace %.1fs" % trace, flush=True)


def fields(out, variant, label):
    with np.load(Path(out) / "basis" / ("%s-%s.npz" % (variant, label)), allow_pickle=False) as z:
        return z["fields"].astype(np.float64)


# The display kinds: name -> (variant, model). "plane" first (the runner's sky transmission is relative to it).
KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"),
         "es_ti1": ("ti1", "es"), "volume_ti1": ("ti1", "volume"), "es_to20": ("to20", "es"), "volume_to20": ("to20", "volume"),
         "es_tio": ("tio1-20", "es"), "volume_tio": ("tio1-20", "volume"),
         "es_ti025": ("ti0.25", "es"), "volume_ti025": ("ti0.25", "volume"), "es_to5": ("to5", "es"), "volume_to5": ("to5", "volume"),
         "es_to1": ("to1", "es"), "volume_to1": ("to1", "volume")}
PAIRS = (("volume", "es"), ("volume", "plane"), ("es", "plane"), ("es_ti1", "es"), ("volume_ti1", "volume"), ("es_to20", "es"), ("volume_to20", "volume"), ("es_tio", "es"), ("volume_tio", "volume"),
         ("es_ti025", "es"), ("volume_ti025", "volume"), ("es_to5", "es"), ("volume_to5", "volume"),
         ("es_to1", "es"), ("volume_to1", "volume"), ("volume_ti1", "es_ti1"), ("volume_to20", "es_to20"), ("volume_tio", "es_tio"), ("volume_to1", "es_to1"))


def pack(out, kinds=KINDS, pairs=PAIRS):
    from cosmic_engine import spectral as S
    out = Path(out)
    dest = out / "data"
    dest.mkdir(parents=True, exist_ok=True)
    src = ROOT / "cosmic_engine"
    used = sorted({v for v, _ in kinds.values()})
    m = {"study": "SCIENCE-01/09", "width": 2048, "N": 4096, "substeps": 1024, "ds": 0.02, "slope": 2.06, "kinds": list(kinds), "pairs": [list(p) for p in pairs],
         "kind_sources": {k: list(v) for k, v in kinds.items()},
         "inputs": {"atmosphere09.cpp": sha256(ROOT / "tools/science09/atmosphere09.cpp"), "science09_maps.py": sha256(Path(__file__)),
                    **{"model:" + n: sha256(model_path(VARIANTS[n])) for n in used}},
         "sources": {p.relative_to(ROOT).as_posix(): sha256(p) for p in [src / k for k in ("cinema.py", "journey.py", "delivery.py", "spectral.py")]
                     + sorted((src / "shaders").glob("*")) if p.is_file()},
         "states": {}}
    w = np.sin((np.arange(1024) + 0.5) * np.pi / 1024)[:, None]
    w /= w.sum() * 2048
    for label in STATES:
        st = present(label)
        layer = "%s/STEADY-%s.npz" % (M8.LAYERS05, label)
        rec = {**st, "layer_file": layer, "layer": sha256(ROOT / layer), "models": {}}
        cache, packed = {}, {}
        base_y = base_c = None
        for kind, (variant, mod) in kinds.items():
            if variant not in cache:
                cache[variant] = fields(out, variant, label)
            xyz, cover = M8.model_of(cache[variant], mod)
            xyz = xyz * st["K"]
            rgb = S.to_srgb(xyz)
            if kind == "plane":
                base_y, base_c = xyz[..., 1], cover
            packed[kind], a = M8.pack_field(np.concatenate((rgb, cover[..., None]), -1))
            y = (w * xyz[..., 1]).sum()
            rec["models"][kind] = {"mean_Y": float(y), "gain": float(y / (w * base_y).sum() - 1), "coverage": float((w * cover).sum()),
                                   "newly_hidden": float((w * np.maximum(0, cover - base_c)).sum()),
                                   "max_cover_error": float(np.abs(a[..., 3].astype(float) - cover).max())}
        f = dest / (label + ".npz")
        np.savez_compressed(f, **packed)
        rec["sha256"] = sha256(f)
        m["states"][label] = rec
        print(label, {k: round(v["gain"], 5) for k, v in rec["models"].items()}, flush=True)
    (dest / "manifest.json").write_text(json.dumps(m, indent=2, allow_nan=False), encoding="utf-8")


def validate(out, maps08):
    """The /09 baseline maps against the /08 baseline maps (same arithmetic expected: identical float32 fields)."""
    res = {}
    for label in STATES:
        if not (Path(maps08) / "basis" / ("base-%s.npz" % label)).exists():
            continue
        a = fields(out, "base", label)
        b = M8.fields(maps08, "base", label)
        res[label] = {"identical": bool(np.array_equal(a, b)), "max_abs": float(np.abs(a - b).max())}
    (Path(out) / "validate-vs-08.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "bake":
        bake(sys.argv[2], sys.argv[3], sys.argv[4:] or STATES)
    elif c == "pack":
        pack(sys.argv[2])
    elif c == "validate":
        print(validate(sys.argv[2], sys.argv[3]))
