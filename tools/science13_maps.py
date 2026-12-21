"""SCIENCE-01/13 matched display maps (the /08-/12 map format): E and P with the prescribed source and with the solved spectra.

  bake      python tools/science13_maps.py bake OUT_DIR VARIANT [state ...]
            the /13 tracer (atm13, vsplit=1 vblend=2, mapx=1) in map mode, 4096 x 2048 rays, step 0.02, matched sub-pixel coverage. Per subpixel the
            plane and E-hit radius, angle (B/A) and redshift (g = Y^-1(A)/T_film(r)) select the ratio of the observer-frame CIE X, Y, Z of the
            solved angular spectrum to the prescribed source's (tools/science13_source bands); each channel is the tracer's own prescribed value
            times that ratio (as tools/science13_film). The absolute interpolation of the prescribed control is reported as a diagnostic. Two bases per variant, averaged 2 x 2 in float64: VARIANT (the tracer's own, prescribed source) and
            VARIANTn (plane and E replaced by the solved spectra; V and coverage unchanged) -> OUT_DIR/basis/. Variants: base (the /09 Gaussian,
            copied from earlier bases); f70 (f70-C1), skin (skin70-C0.1), skinmu (skinmu-C0.1).
  pack      python tools/science13_maps.py pack OUT_DIR STATE [STATE ...] -> OUT_DIR/data/STATE.npz and manifest.json for replay08.py (unchanged)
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

EXE = ROOT / "tools" / "science13" / "build" / "atm13.exe"
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
MODELS11 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "11" / "cpu" / "models"
MODELS = ROOT / "renders" / "refinements" / "SCIENCE-01" / "12" / "cpu" / "models"
MAPS_PRIOR = [ROOT / "renders" / "refinements" / "SCIENCE-01" / n / "maps" for n in ("12", "11", "10", "09")]
REDUCED_C = "0.1"
MODELS10 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "10" / "cpu" / "models"
CASE = {"f70": "f70-C1", "skin": "skin70-C0.1", "skinmu": "skinmu-C0.1"}
# name -> (model table, profile table or None, extra options)
VARIANTS = {"base": (MODEL, None, ()),
            "f70": (MODELS11 / "f70.dat", MODELS11 / "f70.vprof", ("vsplit=1", "vblend=2", "mapx=1")),
            "skin": (MODELS / "skin70-C0.1.dat", MODELS / "skin70-C0.1.vprof", ("vsplit=1", "vblend=2", "mapx=1")),
            "skinmu": (MODELS / "skinmu-C0.1.dat", MODELS / "skinmu-C0.1.vprof", ("vsplit=1", "vblend=2", "mapx=1"))}
KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"),
         **{f"{m}_{x}{t}": (x + t, m) for x in ("f70", "skin", "skinmu") for t, m in (("", "es"), ("n", "es"), ("n", "plane"))}}
PAIRS = (("volume", "es"), ("volume", "plane"),
         *[(f"es_{x}n", f"es_{x}") for x in ("f70", "skin", "skinmu")], *[(f"plane_{x}n", "plane") for x in ("f70", "skin", "skinmu")],
         ("es_skinmun", "es_skinn"), ("es_skinmu", "es_skin"), ("es_skinn", "es_f70n"), ("es_skin", "es_f70"))
sha256 = M8.sha256
present = M8.present


def trace(variant, label, n=4096, substeps=1024, ds=0.02):
    mp, vp, extra = VARIANTS[variant]
    st = present(label)
    opts = (["vprof=" + str(vp)] if vp else []) + list(extra)
    nf = 22 if "mapx=1" in extra else 16
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rays.bin"
        t = time.perf_counter()
        with path.open("wb") as stream:
            r = subprocess.run([str(EXE), str(mp), "map", str(n), str(substeps), repr(ds), "0", "0", "2.06", "0.5", "2.0", "0", "1e-12", "0", "0", "0.0", "0",
                                *opts], input=(repr(st["R"]) + "\n").encode(), stdout=stream, stderr=subprocess.PIPE, check=True)
        sec = time.perf_counter() - t
        raw = np.memmap(path, dtype="<f4", mode="r", shape=(n // 2, n, nf))
        if not (np.isfinite(raw).all() and raw[:, :, 12:16].min() >= 0 and raw[:, :, 12:16].max() <= 1):
            raise RuntimeError("invalid rays " + label)
        if nf == 16:
            avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(16)], -1)
            del raw
            return (avg, None, None), sec, r.stderr.decode().strip(), st
        newf, check = spectral(variant, raw, n)
        avg = np.stack([raw[:, :, c].reshape(n // 4, 2, n // 2, 2).mean(axis=(1, 3), dtype=np.float64) for c in range(16)], -1)
        del raw
    return (avg, newf, check), sec, r.stderr.decode().strip(), st


def spectral(variant, raw, n, chunk=128):
    """The new plane and E channels per subpixel from the solved spectra, averaged 2 x 2; and the prescribed-source control's agreement with
    the tracer's own channels."""
    import science13_film as FI
    z = np.load(FI.SRC / f"{CASE[variant]}-bands.npz")
    tab = FI.Tables(CASE[variant])
    L, T_film, Tobs = FI.light()
    XYZ = z["main_xyz"]
    CTL = z["main_xyz_control"]
    newf = np.zeros((n // 4, n // 2, 16))
    worst, sums = 0.0, np.zeros(2)
    for r0 in range(0, n // 2, chunk):
        blk = np.array(raw[r0:r0 + chunk], dtype=np.float64)                # (rows, n, 22)
        f = blk[..., :16].copy()
        for off, A_, B_, rr in ((0, 16, 17, 18), (3, 19, 20, 21)):         # plane channels 0-2, E channels 3-5
            A = blk[..., A_]
            lit = A > 0
            g = np.zeros_like(A)
            u = np.zeros_like(A)
            g[lit] = Tobs(A[lit]) / T_film(blk[..., rr][lit])
            u[lit] = blk[..., B_][lit] / A[lit]
            for c in range(3):
                vals = np.zeros_like(A)
                vals[lit] = blk[..., off + c][lit] * tab.lookup(tab.ratio_xyz[..., c], blk[..., rr][lit], u[lit], g[lit])
                ctl = np.zeros_like(A)
                ctl[lit] = tab.lookup(CTL[..., c], blk[..., rr][lit], u[lit], g[lit])
                old = blk[..., off + c]
                if c == 1:
                    sel = lit & (old > 1e-6 * max(old.max(), 1e-300))
                    if sel.any():
                        worst = max(worst, float(np.max(np.abs(ctl[sel] / old[sel] - 1))))
                    sums += [float(ctl[lit].sum()), float(old[lit].sum())]
                f[..., off + c] = np.where(lit, vals, 0.0)
        h = f.shape[0]
        newf[r0 // 2:(r0 + h) // 2] = f.reshape(h // 2, 2, n // 2, 2, 16).mean(axis=(1, 3))
    return newf, {"control_max_rel_Y": worst, "control_sum_rel_Y": float(sums[0] / max(sums[1], 1e-300) - 1)}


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
            (avg, newf, check), sec, log, st = trace(variant, label)
            np.savez_compressed(dest, fields=avg.astype(np.float32))
            run = {"variant": variant, "model_sha256": sha256(mp), "vprof_sha256": sha256(vp) if vp else None, "options": list(extra), "R": st["R"],
                   "frame": st["frame"], "trace_seconds": sec, "sha256": sha256(dest), "tracer_log": log, "exe_sha256": sha256(EXE),
                   "source_sha256": sha256(ROOT / "tools" / "science13" / "atmosphere13.cpp")}
            info["runs"]["%s-%s" % (variant, label)] = run
            if newf is not None:
                dn = out / "basis" / ("%sn-%s.npz" % (variant, label))
                np.savez_compressed(dn, fields=newf.astype(np.float32))
                info["runs"]["%sn-%s" % (variant, label)] = {**run, "variant": variant + "n", "sha256": sha256(dn), "spectral_check": check}
                print(variant, label, "control", check, flush=True)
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
    m = {"study": "SCIENCE-01/13", "width": 2048, "N": 4096, "substeps": 1024, "ds": 0.02, "slope": 2.06, "kinds": list(KINDS), "pairs": [list(p) for p in PAIRS],
         "kind_sources": {k: list(v) for k, v in KINDS.items()},
         "inputs": {"atmosphere13.cpp": sha256(ROOT / "tools/science13/atmosphere13.cpp"), "science13_maps.py": sha256(Path(__file__)),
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


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "bake":
        bake(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == "pack":
        pack(sys.argv[2], sys.argv[3:])
