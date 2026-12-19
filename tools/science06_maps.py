"""SCIENCE-01/06: rebuild the matched CPU ray maps with the tracer and compare them with the prepared maps.

Same recipe as the supplied tools/science06/maps.py (4096 x 2048 rays, 2 x 2 averaged to 2048 x 1024, XYZ x K -> linear sRGB, binary16,
coverage), without its dependency on the /05 review folder: R and K come from the prepared manifest. Requires the built tracer
(tools/science06/build.bat). Usage: python tools/science06_maps.py ATM_EXE MAP_DIR OUT_DIR [state ...]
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
from science06_analysis import unpack_map, pixel_weights  # noqa: E402

MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"


def bake(atm, R, K, n=4096, substeps=1024, ds=0.02):
    from cosmic_engine import spectral as S
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rays.bin"
        t = time.perf_counter()
        with path.open("wb") as stream:
            subprocess.run([str(atm), str(MODEL), "map", str(n), str(substeps), str(ds), "0"], input=(repr(R) + "\n").encode(), stdout=stream, check=True)
        elapsed = time.perf_counter() - t
        raw = np.fromfile(path, dtype="<f4").reshape(n // 2, n, 12)
    if not (np.isfinite(raw).all() and raw[:, :, 9:].min() >= 0 and raw[:, :, 9:].max() <= 1):
        raise RuntimeError("invalid rays")
    avg = lambda z: z.reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64)
    out = {}
    for j, key in enumerate(("plane", "es", "volume")):
        xyz = np.stack([avg(raw[:, :, 3 * j + k]) for k in range(3)], -1) * K
        out[key] = np.concatenate((S.to_srgb(xyz), avg(raw[:, :, 9 + j])[..., None]), -1)
    return out, elapsed


def main(atm, maps, out, states):
    maps, out = Path(maps), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    m = json.loads((maps / "manifest.json").read_text())
    w = pixel_weights()
    report = {}
    for label in states:
        rec = m["states"][label]
        fresh, secs = bake(atm, rec["R"], rec["K"])
        prepared = unpack_map(maps / (label + ".npz"))
        row = {"R": rec["R"], "tracer_seconds": secs}
        for k in fresh:
            a, b = fresh[k].astype(np.float16).astype(np.float32), prepared[k]
            y = lambda z: (z[..., :3] @ np.array([0.2126, 0.7152, 0.0722]))
            row[k] = {"identical_binary16": bool(np.array_equal(a.view(np.uint32), b.view(np.uint32))),
                      "max_abs_rgb": float(np.abs(a[..., :3] - b[..., :3]).max()), "max_abs_cover": float(np.abs(a[..., 3] - b[..., 3]).max()),
                      "mean_Y_rel": float((w * y(a)).sum() / (w * y(b)).sum() - 1), "manifest_mean_Y_rel": float((w * y(fresh[k])).sum() / rec["models"][k]["mean_Y"] - 1),
                      "differing_pixels": int(np.any(a != b, -1).sum())}
        report[label] = row
        print(label, json.dumps(row), flush=True)
        (out / "rebuild.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:] or ["14rg", "8rg", "5rg", "horizon", "last"])
