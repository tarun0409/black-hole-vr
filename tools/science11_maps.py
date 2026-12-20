"""SCIENCE-01/11 matched display maps (the /08-/10 map format) for forward solutions with added vertical support.

  bake      python tools/science11_maps.py bake OUT_DIR VARIANT [state ...]
            the /11 tracer (atm11) in map mode, 4096 x 2048 rays, step 0.02, matched sub-pixel coverage, averaged 2 x 2 in float64
            -> OUT_DIR/basis/VARIANT-STATE.npz. Variants: base (the /09 Gaussian: copied from the /10 or /09 bases where they exist, otherwise
            traced without a profile table, the /09 arithmetic); f0b (the /10 zero-force table), f70 (constant f = 0.7), skm70 (the skin law
            matched to the f70 depth-one heights), all with vsplit=1 vblend=1; hg70 (the Gaussian at the f70 depth-one heights, analytic path).
  pack      python tools/science11_maps.py pack OUT_DIR STATE [STATE ...] -> OUT_DIR/data/STATE.npz and manifest.json for
            tools/science08/replay08.py (unchanged)
  validate  python tools/science11_maps.py validate OUT_DIR -> a copied base against a fresh atm11 trace of one state
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science08_maps as M8  # noqa: E402

EXE = ROOT / "tools" / "science11" / "build" / "atm11.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
MODELS10 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "10" / "cpu" / "models"
MODELS = ROOT / "renders" / "refinements" / "SCIENCE-01" / "11" / "cpu" / "models"
MAPS_PRIOR = [ROOT / "renders" / "refinements" / "SCIENCE-01" / n / "maps" for n in ("10", "09")]
# name -> (model table, profile table or None, extra options)
VARIANTS = {"base": (MODEL, None, ()),
            "f0b": (MODELS10 / "solved.dat", MODELS10 / "solved.vprof", ("vsplit=1", "vblend=1")),
            "f70": (MODELS / "f70.dat", MODELS / "f70.vprof", ("vsplit=1", "vblend=1")),
            "skm70": (MODELS / "skm70.dat", MODELS / "skm70.vprof", ("vsplit=1", "vblend=1")),
            "hg70": (MODELS / "hg70.dat", None, ())}
KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"),
         **{f"{m}_{x}": (x, m) for x in ("f0b", "f70", "skm70", "hg70") for m in ("es", "volume")}}
PAIRS = (("volume", "es"), ("volume_f0b", "es_f0b"), ("volume_f70", "es_f70"), ("volume_skm70", "es_skm70"), ("volume_hg70", "es_hg70"),
         ("es_f70", "es_f0b"), ("volume_f70", "volume_f0b"), ("es_skm70", "es_f0b"), ("volume_skm70", "volume_f0b"),
         ("es_skm70", "es_f70"), ("volume_skm70", "volume_f70"), ("es_hg70", "es_f70"), ("volume_hg70", "volume_f70"),
         ("es_f70", "es"), ("volume_f70", "volume"), ("es_f0b", "plane"), ("volume", "plane"))   # volume vs plane: printed by replay08
sha256 = M8.sha256
present = M8.present


def trace(variant, label, n=4096, substeps=1024, ds=0.02):
    mp, vp, extra = VARIANTS[variant]
    st = present(label)
    opts = (["vprof=" + str(vp)] if vp else []) + list(extra)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rays.bin"
        t = time.perf_counter()
        with path.open("wb") as stream:
            r = subprocess.run([str(EXE), str(mp), "map", str(n), str(substeps), repr(ds), "0", "0", "2.06", "0.5", "2.0", "0", "1e-12", "0", "0", "0.0", "0",
                                *opts], input=(repr(st["R"]) + "\n").encode(), stdout=stream, stderr=subprocess.PIPE, check=True)
        sec = time.perf_counter() - t
        raw = np.memmap(path, dtype="<f4", mode="r", shape=(n // 2, n, 16))
        if not (np.isfinite(raw).all() and raw[:, :, 12:].min() >= 0 and raw[:, :, 12:].max() <= 1):
            raise RuntimeError("invalid rays " + label)
        avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(16)], -1)
        del raw
    return avg, sec, r.stderr.decode().strip(), st


def bake(out, variant, states):
    out = Path(out)
    (out / "basis").mkdir(parents=True, exist_ok=True)
    info_path = out / "basis.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {"N": 4096, "substeps": 1024, "ds": 0.02, "runs": {}}
    mp, vp, extra = VARIANTS[variant]
    for label in states:
        dest = out / "basis" / ("%s-%s.npz" % (variant, label))
        src = [m / "basis" / ("base-%s.npz" % label) for m in MAPS_PRIOR]
        src = [q for q in src if q.exists()]
        if variant == "base" and src:
            shutil.copyfile(src[0], dest)
            info["runs"]["%s-%s" % (variant, label)] = {"variant": variant, "copied_from": src[0].relative_to(ROOT).as_posix(), "sha256": sha256(dest),
                                                         "R": present(label)["R"]}
            print(variant, label, "copied from", src[0].relative_to(ROOT).as_posix(), flush=True)
        else:
            avg, sec, log, st = trace(variant, label)
            np.savez_compressed(dest, fields=avg.astype(np.float32))
            info["runs"]["%s-%s" % (variant, label)] = {"variant": variant, "model_sha256": sha256(mp), "vprof_sha256": sha256(vp) if vp else None,
                                                         "options": list(extra), "R": st["R"], "frame": st["frame"], "trace_seconds": sec, "sha256": sha256(dest),
                                                         "tracer_log": log, "exe_sha256": sha256(EXE),
                                                         "source_sha256": sha256(ROOT / "tools" / "science11" / "atmosphere11.cpp")}
            print(variant, label, "trace %.1fs" % sec, flush=True)
        info_path.write_text(json.dumps(info, indent=1), encoding="utf-8")


def fields(out, variant, label):
    with np.load(Path(out) / "basis" / ("%s-%s.npz" % (variant, label)), allow_pickle=False) as z:
        return z["fields"].astype(np.float64)


def pack(out, states):
    from cosmic_engine import spectral as S
    out = Path(out)
    dest = out / "data"
    dest.mkdir(parents=True, exist_ok=True)
    src = ROOT / "cosmic_engine"
    m = {"study": "SCIENCE-01/11", "width": 2048, "N": 4096, "substeps": 1024, "ds": 0.02, "slope": 2.06, "kinds": list(KINDS), "pairs": [list(p) for p in PAIRS],
         "kind_sources": {k: list(v) for k, v in KINDS.items()},
         "inputs": {"atmosphere11.cpp": sha256(ROOT / "tools/science11/atmosphere11.cpp"), "science11_maps.py": sha256(Path(__file__)),
                    **{"model:" + n: sha256(v[0]) for n, v in VARIANTS.items()}, **{"vprof:" + n: sha256(v[1]) for n, v in VARIANTS.items() if v[1]}},
         "sources": {p.relative_to(ROOT).as_posix(): sha256(p) for p in [src / k for k in ("cinema.py", "journey.py", "delivery.py", "spectral.py")]
                     + sorted((src / "shaders").glob("*")) if p.is_file()},
         "states": {}}
    w = np.sin((np.arange(1024) + 0.5) * np.pi / 1024)[:, None]
    w /= w.sum() * 2048
    for label in states:
        st = present(label)
        layer = "%s/STEADY-%s.npz" % (M8.LAYERS05, label)
        rec = {**st, "layer_file": layer, "layer": sha256(ROOT / layer), "models": {}}
        cache, packed = {}, {}
        base_y = base_c = None
        for kind, (variant, mod) in KINDS.items():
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


def validate(out, label="last"):
    """A copied base against a fresh trace by atm11 without a profile table (the /09 arithmetic): identical fields expected."""
    a = fields(out, "base", label)
    b, _, _, _ = trace("base", label)
    res = {"state": label, "identical": bool(np.array_equal(a, b.astype(np.float32).astype(np.float64))), "max_abs": float(np.abs(a - b.astype(np.float32)).max())}
    (Path(out) / "validate-vs-prior.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "bake":
        bake(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == "pack":
        pack(sys.argv[2], sys.argv[3:])
    elif c == "validate":
        print(validate(*sys.argv[2:4]))
