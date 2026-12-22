"""SCIENCE-01/14 matched display maps: E and P with the prescribed source, the /13 fixed-temperature spectra and the two energy-balanced
controls, on identical geometry (one trace per state and structure).

  bake OUT_DIR VARIANT STATE ...   tools/science13_maps.trace's tracer run (atm13 map mode, mapx=1, 4096 x 2048 rays) once; then the band ratio of
                                   each source table set applied per subpixel (tools/science13_maps.spectral with tools/science13_film.SRC set to
                                   the set's folder) -> OUT_DIR/basis/VARIANT-STATE.npz (prescribed), VARIANT13-, VARIANTrho-, VARIANTramp-STATE.npz
  pack OUT_DIR STATE ...           tools/science13_maps.pack with the /14 kinds and pairs -> OUT_DIR/data (replay08.py format, unchanged)
Variants: skin (skin70-C0.1), skinmu (skinmu-C0.1); base copied from the /13 maps.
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
import science13_film as FI  # noqa: E402
import science13_maps as M13  # noqa: E402

S13 = ROOT / "renders/refinements/SCIENCE-01/13"
S14 = ROOT / "renders/refinements/SCIENCE-01/14"
SETS = {"13": S13 / "source", "rho": S14 / "source" / "rho", "ramp": S14 / "source" / "ramp"}
KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"),
         **{f"es_{x}{t}": (x + t, "es") for x in ("skin", "skinmu") for t in ("", "13", "rho", "ramp")},
         **{f"plane_{x}{t}": (x + t, "plane") for x in ("skin", "skinmu") for t in ("rho", "ramp")}}
PAIRS = (("volume", "es"), ("volume", "plane"),
         *[(f"es_{x}{t}", f"es_{x}") for x in ("skin", "skinmu") for t in ("13", "rho", "ramp")],
         *[(f"es_{x}rho", f"es_{x}ramp") for x in ("skin", "skinmu")],
         *[(f"plane_{x}{t}", "plane") for x in ("skin", "skinmu") for t in ("rho", "ramp")],
         ("es_skinmurho", "es_skinrho"), ("es_skinmuramp", "es_skinramp"), ("es_skinmu", "es_skin"))


def bake(out, variant, states, n=4096, substeps=1024, ds=0.02):
    out = Path(out)
    (out / "basis").mkdir(parents=True, exist_ok=True)
    info_path = out / "basis.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {"N": n, "substeps": substeps, "ds": ds, "runs": {}}
    for label in states:
        if variant == "base":
            src = S13 / "maps" / "basis" / f"base-{label}.npz"
            shutil.copyfile(src, out / "basis" / f"base-{label}.npz")
            info["runs"][f"base-{label}"] = {"copied_from": src.relative_to(ROOT).as_posix(), "sha256": M13.sha256(out / "basis" / f"base-{label}.npz")}
            print("base", label, "copied", flush=True)
            info_path.write_text(json.dumps(info, indent=1), encoding="utf-8")
            continue
        mp, vp, extra = M13.VARIANTS[variant]
        st = M13.present(label)
        opts = (["vprof=" + str(vp)] if vp else []) + list(extra)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rays.bin"
            t = time.perf_counter()
            with path.open("wb") as stream:
                r = subprocess.run([str(M13.EXE), str(mp), "map", str(n), str(substeps), repr(ds), "0", "0", "2.06", "0.5", "2.0", "0", "1e-12", "0", "0",
                                    "0.0", "0", *opts], input=(repr(st["R"]) + "\n").encode(), stdout=stream, stderr=subprocess.PIPE, check=True)
            sec = time.perf_counter() - t
            raw = np.memmap(path, dtype="<f4", mode="r", shape=(n // 2, n, 22))
            if not (np.isfinite(raw).all() and raw[:, :, 12:16].min() >= 0 and raw[:, :, 12:16].max() <= 1):
                raise RuntimeError("invalid rays " + label)
            avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(16)], -1)
            dest = out / "basis" / f"{variant}-{label}.npz"
            np.savez_compressed(dest, fields=avg.astype(np.float32))
            run = {"variant": variant, "R": st["R"], "frame": st["frame"], "trace_seconds": sec, "sha256": M13.sha256(dest), "tracer_log": r.stderr.decode().strip(),
                   "options": list(extra), "exe_sha256": M13.sha256(M13.EXE)}
            info["runs"][f"{variant}-{label}"] = run
            for tag, src in SETS.items():
                FI.SRC = src
                t1 = time.perf_counter()
                newf, check = M13.spectral(variant, raw, n)
                dn = out / "basis" / f"{variant}{tag}-{label}.npz"
                np.savez_compressed(dn, fields=newf.astype(np.float32))
                info["runs"][f"{variant}{tag}-{label}"] = {**run, "variant": variant + tag, "source_tables": src.relative_to(ROOT).as_posix(),
                                                           "sha256": M13.sha256(dn), "spectral_check": check, "spectral_seconds": time.perf_counter() - t1}
                print(variant, label, tag, "control", check, flush=True)
            del raw
        print(variant, label, "trace %.1fs" % sec, flush=True)
        info_path.write_text(json.dumps(info, indent=1), encoding="utf-8")


def pack(out, states):
    M13.KINDS, M13.PAIRS = KINDS, PAIRS
    M13.pack(out, states)
    f = Path(out) / "data" / "manifest.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    m["study"] = "SCIENCE-01/14"
    m["source_tables"] = {k: v.relative_to(ROOT).as_posix() for k, v in SETS.items()}
    f.write_text(json.dumps(m, indent=2, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "bake":
        bake(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == "pack":
        pack(sys.argv[2], sys.argv[3:])
