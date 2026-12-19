"""SCIENCE-01/07 matched display maps for any limb slope, from one two-basis trace per state.

For each display state the tracer (tools/science07/atmosphere07.cpp, "map" mode) traces 4096 x 2048 rays once and writes, per ray, the
basis integrals A and B of the plane, the depth-one surface and the volume in XYZ, and the three coverages. Both basis fields are
2 x 2 averaged in float64 (averaging is linear, so it commutes with the reconstruction) and kept locally. A slope b then gives
XYZ_b = (A + b B) / (1 + 2b/3), calibrated by the /05 constant K, converted to linear sRGB and packed exactly as the /06 prepared maps
(binary16, left differences, byte planes), with a manifest in the /06 format, so the unchanged /06 runner (replay06.py) presents them.

  bake      python tools/science07_maps.py bake OUT_DIR [state ...]          -> OUT_DIR/basis/STATE.npz, basis.json
  slope     python tools/science07_maps.py slope OUT_DIR B                   -> OUT_DIR/slope-B/data/{STATE.npz, manifest.json}
  validate  python tools/science07_maps.py validate OUT_DIR PREPARED_06_DIR  -> compares slope 2.06 with the /06 prepared maps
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
EXE = ROOT / "tools" / "science07" / "build" / "atm07.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
MANIFEST06 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "06" / "maps" / "manifest.json"
STATES = ("last", "horizon", "5rg", "8rg", "14rg")
KINDS = ("plane", "es", "volume")
LUMA = np.array([0.2126, 0.7152, 0.0722])


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def bake(out, states=STATES, n=4096, substeps=1024, ds=0.02):
    out = Path(out)
    (out / "basis").mkdir(parents=True, exist_ok=True)
    m06 = json.loads(MANIFEST06.read_text(encoding="utf-8"))
    info = {"N": n, "substeps": substeps, "ds": ds, "exe_sha256": sha256(EXE), "model_sha256": sha256(MODEL),
            "source_sha256": sha256(ROOT / "tools" / "science07" / "atmosphere07.cpp"), "states": {}}
    if (out / "basis.json").exists():
        info["states"] = json.loads((out / "basis.json").read_text(encoding="utf-8"))["states"]
    for label in states:
        R = m06["states"][label]["R"]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rays.bin"
            t = time.perf_counter()
            with path.open("wb") as stream:
                subprocess.run([str(EXE), str(MODEL), "map", str(n), str(substeps), repr(ds), "0", "0", "2.06", "0.5"],
                               input=(repr(R) + "\n").encode(), stdout=stream, check=True)
            trace = time.perf_counter() - t
            raw = np.memmap(path, dtype="<f4", mode="r", shape=(n // 2, n, 21))
            if not (np.isfinite(raw).all() and raw[:, :, 18:].min() >= 0 and raw[:, :, 18:].max() <= 1):
                raise RuntimeError("invalid rays " + label)
            avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(21)], -1)
            del raw
        dest = out / "basis" / (label + ".npz")
        # float64 averages kept whole: the 2.06 reconstruction is then compared with /06 without an extra rounding
        np.savez_compressed(dest, basis=avg)
        info["states"][label] = {"R": R, "trace_seconds": trace, "sha256": sha256(dest), "bytes": dest.stat().st_size}
        (out / "basis.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
        print(label, "trace %.1fs" % trace, dest.stat().st_size, flush=True)


def load_basis(out, label):
    with np.load(Path(out) / "basis" / (label + ".npz"), allow_pickle=False) as z:
        return z["basis"]


def xyz_of(basis, kind, b):
    j = KINDS.index(kind)
    A, B = basis[..., 6 * j:6 * j + 3], basis[..., 6 * j + 3:6 * j + 6]
    return (A + b * B) / (1 + 2 * b / 3)


def pack(field):
    """(H, W, 4) float -> the /06 binary16 packing (2, 4, H, W) uint8, and the binary16 values."""
    a = field.astype("<f2")
    words = np.ascontiguousarray(a.transpose(2, 0, 1)).view("<u2").copy()
    words[:, :, 1:] = words[:, :, 1:] - words[:, :, :-1]
    h, w = a.shape[:2]
    return np.ascontiguousarray(words.view("u1").reshape(4, h, w, 2).transpose(3, 0, 1, 2)), a


def slope(out, b):
    from cosmic_engine import spectral as S
    out = Path(out)
    m06 = json.loads(MANIFEST06.read_text(encoding="utf-8"))
    dest = out / ("slope-%g" % b) / "data"
    dest.mkdir(parents=True, exist_ok=True)
    m = {k: v for k, v in m06.items() if k not in ("states", "inputs")}
    m.update(study="SCIENCE-01/07", slope=b, inputs={"model.dat": sha256(MODEL), "atmosphere07.cpp": sha256(ROOT / "tools" / "science07" / "atmosphere07.cpp"),
                                                       "science07_maps.py": sha256(Path(__file__))}, states={})
    w = np.sin((np.arange(1024) + 0.5) * np.pi / 1024)[:, None]
    w /= w.sum() * 2048
    for label in STATES:
        r06 = m06["states"][label]
        K = r06["K"]
        basis = load_basis(out, label)
        rec = {"frame": r06["frame"], "R": r06["R"], "K": K, "layer": r06["layer"], "models": {}}
        packed, full = {}, {}
        for j, kind in enumerate(KINDS):
            xyz = xyz_of(basis, kind, b) * K
            rgb = S.to_srgb(xyz)
            cover = basis[..., 18 + j]
            if j == 0:
                baseY, baseC = xyz[..., 1], cover
            field = np.concatenate((rgb, cover[..., None]), -1)
            full[kind] = field
            packed[kind], a = pack(field)
            q = a[:, :, :3].astype(float)
            rec["models"][kind] = dict(mean_Y=float((w * xyz[:, :, 1]).sum()), gain=float((w * xyz[:, :, 1]).sum() / (w * baseY).sum() - 1),
                                       coverage=float((w * cover).sum()), newly_hidden=float((w * np.maximum(0, cover - baseC)).sum()),
                                       newly_open=float((w * np.maximum(0, baseC - cover)).sum()),
                                       rel_quant_error=float((w * np.abs((rgb - q) @ LUMA)).sum() / (w * baseY).sum()),
                                       max_cover_error=float(np.abs(a[:, :, 3] - cover).max()))
        rec["delta_volume_vs_es_L1_over_plane"] = float((w * abs((full["volume"][:, :, :3] - full["es"][:, :, :3]) @ LUMA)).sum() / (w * baseY).sum())
        f = dest / (label + ".npz")
        np.savez_compressed(f, **packed)
        rec["sha256"] = sha256(f)
        m["states"][label] = rec
        print("slope %g %s gain V %.5f E %.5f" % (b, label, rec["models"]["volume"]["gain"], rec["models"]["es"]["gain"]), flush=True)
    (dest / "manifest.json").write_text(json.dumps(m, indent=2, allow_nan=False), encoding="utf-8")
    return m


def validate(out, prepared):
    from science06_analysis import unpack_map, _undo
    out, prepared = Path(out), Path(prepared)
    res = {}
    for label in STATES:
        mine, theirs = {}, {}
        with np.load(out / "slope-2.06" / "data" / (label + ".npz")) as z:
            mine = {k: _undo(z[k], 4) for k in z.files}
        with np.load(prepared / (label + ".npz")) as z:
            theirs = {k: _undo(z[k], 4) for k in z.files}
        row = {}
        for k in KINDS:
            a, c = mine[k], theirs[k]
            fa, fc = a.view(np.float16).astype(np.float64), c.view(np.float16).astype(np.float64)
            diff = a != c
            d = np.abs(fa - fc)
            ulp = np.abs(a.astype(np.int32) - c.astype(np.int32))
            row[k] = {"words_identical": float(1 - diff.mean()), "pixels_differing": int(diff.any(-1).sum()),
                      "max_ulp_rgb": int(ulp[..., :3].max()), "pixels_over_1ulp": int((ulp[..., :3] > 1).any(-1).sum()),
                      "max_abs_rgb": float(d[..., :3].max()), "max_abs_cover": float(d[..., 3].max())}
        res[label] = row
    (out / "validate-2.06.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "bake":
        bake(sys.argv[2], sys.argv[3:] or STATES)
    elif cmd == "slope":
        slope(sys.argv[2], float(sys.argv[3]))
    elif cmd == "validate":
        for k, v in validate(sys.argv[2], sys.argv[3]).items():
            print(k, v)
