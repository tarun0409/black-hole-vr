"""SCIENCE-01/08 matched display maps for the baseline, the hybrid and the vertical-structure variants (b = 2.06).

  bake      python tools/science08_maps.py bake OUT_DIR VARIANT [state ...]
            One trace per variant and state (tools/science08/atmosphere08.cpp "map" mode, 4096 x 2048 rays): per ray the plane, the surface,
            the volume and the hybrid in XYZ and their four coverages (hybrid: the surface's on E rays, the volume's elsewhere). Averaged
            2 x 2 in float64 -> OUT_DIR/basis/VARIANT-STATE.npz (float32), so every model keeps matched sub-pixel coverage.
  pack      python tools/science08_maps.py pack OUT_DIR
            The runner's input: OUT_DIR/data/STATE.npz with the kinds of KINDS (calibrated by the /05 K, linear sRGB, binary16 packed as the
            /06 maps) and manifest.json (sources, layers, per-kind mean Y and coverage for the runner's checks).
  frames    python tools/science08_maps.py bake OUT_DIR base f26997 f26998 ... bakes neighbouring playback frames (linear light only)
  validate  python tools/science08_maps.py validate OUT_DIR MAPS07_SLOPE206_DIR -> the baseline plane, surface and volume against /07
Variants: base (Gaussian, coordinate height, cylindrical rotation), p15, p3 (unmatched tails), p15m, p3m (matched), proper, shp, shm.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
EXE = ROOT / "tools" / "science08" / "build" / "atm08.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
PRESENT05 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "05" / "present" / "present.json"
LAYERS05 = "renders/refinements/SCIENCE-01/05/layers"
STATES = ("5rg", "horizon", "1.25rg", "last")
VARIANTS = {"base": (2, 0, 0, 0, 0.0), "p15": (1.5, 0, 0, 0, 0.0), "p3": (3, 0, 0, 0, 0.0), "p15m": (1.5, 1, 0, 0, 0.0), "p3m": (3, 1, 0, 0, 0.0),
            "proper": (2, 0, 1, 0, 0.0), "shp": (2, 0, 0, 3, 0.05), "shm": (2, 0, 0, 3, -0.05)}
MODELS = ("plane", "es", "volume", "hybrid")
LUMA = np.array([0.2126, 0.7152, 0.0722])


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def present(label):
    """A /05 display state, or "fNNNNN": playback frame NNNNN of the film timeline (R from science07_film.frames(); no layer, no K)."""
    if label.startswith("f") and label[1:].isdigit():
        from science07_film import frames
        f = int(label[1:])
        return {"frame": f, "R": float(frames()[f]), "K": None}
    p = json.loads(PRESENT05.read_text(encoding="utf-8"))[label]
    return {"frame": p["frame"], "R": p["observer_radius"], "K": p["calibration"]["K"]}


def bake(out, variant, states=STATES, n=4096, substeps=1024, ds=0.02):
    out = Path(out)
    (out / "basis").mkdir(parents=True, exist_ok=True)
    p, m, length, rot, eta = VARIANTS[variant]
    info_path = out / "basis.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {"N": n, "substeps": substeps, "ds": ds, "runs": {}}
    for label in states:
        st = present(label)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rays.bin"
            t = time.perf_counter()
            with path.open("wb") as stream:
                r = subprocess.run([str(EXE), str(MODEL), "map", str(n), str(substeps), repr(ds), "0", "0", "2.06", "0.5", repr(float(p)), str(m), "1e-12",
                                    str(length), str(rot), repr(eta), "0"], input=(repr(st["R"]) + "\n").encode(), stdout=stream, stderr=subprocess.PIPE, check=True)
            trace = time.perf_counter() - t
            raw = np.memmap(path, dtype="<f4", mode="r", shape=(n // 2, n, 16))
            if not (np.isfinite(raw).all() and raw[:, :, 12:].min() >= 0 and raw[:, :, 12:].max() <= 1):
                raise RuntimeError("invalid rays " + label)
            avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(16)], -1)
            del raw
        dest = out / "basis" / ("%s-%s.npz" % (variant, label))
        np.savez_compressed(dest, fields=avg.astype(np.float32))
        info["runs"]["%s-%s" % (variant, label)] = {"variant": variant, "params": VARIANTS[variant], "R": st["R"], "frame": st["frame"],
                                                     "trace_seconds": trace, "sha256": sha256(dest), "tracer_log": r.stderr.decode().strip(),
                                                     "exe_sha256": sha256(EXE), "source_sha256": sha256(ROOT / "tools" / "science08" / "atmosphere08.cpp")}
        info_path.write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(variant, label, "trace %.1fs" % trace, flush=True)


def fields(out, variant, label):
    with np.load(Path(out) / "basis" / ("%s-%s.npz" % (variant, label)), allow_pickle=False) as z:
        return z["fields"].astype(np.float64)


def model_of(f, kind):
    j = MODELS.index(kind)
    return f[..., 3 * j:3 * j + 3], f[..., 12 + j]


def pack_field(field):
    a = field.astype("<f2")
    words = np.ascontiguousarray(a.transpose(2, 0, 1)).view("<u2").copy()
    words[:, :, 1:] = words[:, :, 1:] - words[:, :, :-1]
    h, w = a.shape[:2]
    return np.ascontiguousarray(words.view("u1").reshape(4, h, w, 2).transpose(3, 0, 1, 2)), a


# The display kinds: name -> (variant, model). "plane" must be first (the runner's sky transmission is relative to it).
KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"), "hybrid": ("base", "hybrid"),
         "es_p15": ("p15", "es"), "volume_p15": ("p15", "volume"), "hybrid_p15": ("p15", "hybrid"),
         "es_p3": ("p3", "es"), "volume_p3": ("p3", "volume"),
         "es_p15m": ("p15m", "es"), "volume_p15m": ("p15m", "volume")}
PAIRS = (("volume", "es"), ("volume", "plane"), ("es", "plane"), ("hybrid", "volume"), ("hybrid", "es"),
         ("es_p15", "es"), ("volume_p15", "volume"), ("hybrid_p15", "volume_p15"), ("volume_p15", "es_p15"),
         ("es_p3", "es"), ("volume_p3", "volume"), ("volume_p3", "es_p3"),
         ("es_p15m", "es"), ("volume_p15m", "volume"), ("volume_p15m", "es_p15m"))


def pack(out, kinds=KINDS, pairs=PAIRS):
    from cosmic_engine import spectral as S
    out = Path(out)
    dest = out / "data"
    dest.mkdir(parents=True, exist_ok=True)
    src = ROOT / "cosmic_engine"
    m = {"study": "SCIENCE-01/08", "width": 2048, "N": 4096, "substeps": 1024, "ds": 0.02, "slope": 2.06, "kinds": list(kinds), "pairs": [list(p) for p in pairs],
         "kind_sources": {k: list(v) for k, v in kinds.items()},
         "inputs": {"model.dat": sha256(MODEL), "atmosphere08.cpp": sha256(ROOT / "tools/science08/atmosphere08.cpp"), "science08_maps.py": sha256(Path(__file__))},
         "sources": {p.relative_to(ROOT).as_posix(): sha256(p) for p in [src / k for k in ("cinema.py", "journey.py", "delivery.py", "spectral.py")]
                     + sorted((src / "shaders").glob("*")) if p.is_file()},
         "states": {}}
    w = np.sin((np.arange(1024) + 0.5) * np.pi / 1024)[:, None]
    w /= w.sum() * 2048
    for label in STATES:
        st = present(label)
        layer = "%s/STEADY-%s.npz" % (LAYERS05, label)
        rec = {**st, "layer_file": layer, "layer": sha256(ROOT / layer), "models": {}}
        cache, packed = {}, {}
        base_y = base_c = None
        for kind, (variant, mod) in kinds.items():
            if variant not in cache:
                cache[variant] = fields(out, variant, label)
            xyz, cover = model_of(cache[variant], mod)
            xyz = xyz * st["K"]
            rgb = S.to_srgb(xyz)
            if kind == "plane":
                base_y, base_c = xyz[..., 1], cover
            packed[kind], a = pack_field(np.concatenate((rgb, cover[..., None]), -1))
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


def validate(out, maps07):
    from science06_analysis import _undo
    out, maps07 = Path(out), Path(maps07)
    res = {}
    for label in ("5rg", "horizon", "last"):
        with np.load(out / "data" / (label + ".npz")) as z:
            mine = {k: _undo(z[k], 4) for k in ("plane", "es", "volume")}
        with np.load(maps07 / (label + ".npz")) as z:
            theirs = {k: _undo(z[k], 4) for k in z.files}
        row = {}
        for k in mine:
            a, c = mine[k], theirs[k]
            ulp = np.abs(a.astype(np.int32) - c.astype(np.int32))
            row[k] = {"pixels_differing": int((a != c).any(-1).sum()), "max_ulp_rgb": int(ulp[..., :3].max()), "pixels_over_1ulp": int((ulp[..., :3] > 1).any(-1).sum()),
                      "max_abs_cover": float(np.abs(a[..., 3].view(np.float16).astype(float) - c[..., 3].view(np.float16).astype(float)).max())}
        res[label] = row
    (out / "validate-vs-07.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "bake":
        bake(sys.argv[2], sys.argv[3], sys.argv[4:] or STATES)
    elif c == "pack":
        pack(sys.argv[2])
    elif c == "validate":
        for k, v in validate(sys.argv[2], sys.argv[3]).items():
            print(k, v)
