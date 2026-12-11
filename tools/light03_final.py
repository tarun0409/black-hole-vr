"""LIGHT-01/03 sections 13, 14, 17: the final I5 configurations, measured with LIGHT-01/02's code.
  views    native crops and overviews, against D0, LIGHT-01/01's D2 and LIGHT-01/02's D5; local contrast on disk pixels
  stress   8K HDR stress at six film states (float32, I5-B; C and half float at the film's end)
  motion   four matched clips: LIGHT-01/02's D5 against I5-B
  bench    warm 8K frames: accepted, LIGHT-01/02's D5, I5-B, accepted again; the quality reference once
Run from the project venv: python tools/light03_final.py views|stress|motion|bench"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light02_render as R  # noqa: E402

BASE = ROOT / "renders/refinements/LIGHT-01/03"
NEW = dict(disk_radiance_version=2, disk_flux_limit=10.0)
R.CONFIGS.update({"I5-B": dict(R.CONFIGS["D5-29k"], **NEW), "I5-C": dict(R.CONFIGS["D5-16k"], **NEW)})
NAMES = ("D0-legacy", "01-D2-29k", "D5-29k", "I5-B", "I5-C")
LABELS = ("D0 golden (artistic)", "LIGHT-01/01: D2", "LIGHT-01/02: D5, B", "I5-B (final)", "I5-C (alternative)")
VIEWS = R.MAT_VIEWS + [("cut-14rg", 0, 0, "overview"), ("horizon", 0, 0, "overview"), ("end", 0, 0, "overview"), ("distant", 0, 0, "crop")]


def spawn(*args):
    q = subprocess.run([sys.executable, __file__, "job", *map(str, args)], capture_output=True, text=True)
    if q.returncode:
        print("FAILED", args, q.stderr[-2000:], flush=True)
    return q


def job(kind, *a):
    if kind == "views":
        R.OUT = BASE / "views"
        R.SETS["final"] = (list(NAMES), VIEWS)
        R.job(a[0], "final")
    elif kind == "stress":
        import light02_hdr as H
        H.one(*a)
    elif kind == "motion":
        import light02_motion as M
        M.OUT = BASE / "motion"
        M.CONFIGS = {"02": "D5-29k", "final": "I5-B"}
        M.job(*a)
    elif kind == "bench":
        bench_one(*a)


def views():
    from PIL import Image
    from light01_sheets import grid
    from light02_analyse import box, disk_mask
    from cosmic_engine import spectral as S
    (BASE / "views").mkdir(parents=True, exist_ok=True)
    for n in NAMES + ("D2-29k",):
        spawn("views", n)
    res = {}
    for v in VIEWS:
        stem = lambda n: BASE / "views" / R.stem(n, v)
        size = (640, 640) if v[3] != "overview" else (960, 480)
        grid([Image.open(f"{stem(n)}.png").resize(size) for n in NAMES], list(LABELS), 5 if v[3] != "overview" else 2, "_".join(map(str, v)) + ": matched exposure, accepted display").save(BASE / f"sheet-{'_'.join(map(str, v))}.png")
        if v[3] == "overview":
            continue
        x = {n: np.load(f"{stem(n)}.npy").astype(float) for n in NAMES[2:] + ("D2-29k",)}
        on = disk_mask(x["D5-29k"], x["D2-29k"])
        k = 33 if v[0] != "distant" else 9
        m = box(on.astype(float), k) > 0.999
        row = {}
        for n, im in x.items():
            ly = np.log(np.maximum(im @ S.SRGB_TO_XYZ[1], 1e-9))
            tot = im[m].sum(0) @ S.SRGB_TO_XYZ.T if m.any() else np.ones(3)
            row[n] = dict(local_contrast=float((ly - box(ly, k))[m].std()) if m.any() else None, light=float(tot[1]), xy=S.chromaticity(tot).tolist(), pixels=int(m.sum()))
        res["_".join(map(str, v))] = row
        print(v, {n: (None if q["local_contrast"] is None else round(q["local_contrast"], 3), round(q["light"] / row["D5-29k"]["light"], 2), np.round(q["xy"], 3).tolist()) for n, q in row.items()}, flush=True)
    meta = [json.loads(p.read_text()) for p in (BASE / "views").glob("*.json")]
    res["frames"] = dict(count=len(meta), nonfinite=sum(not q["finite"] for q in meta), out_of_domain=sum(q["out_of_domain"] for q in meta))
    print(res["frames"])
    (BASE / "views.json").write_text(json.dumps(res, indent=1))


def stress():
    import light02_hdr as H
    out = BASE / "hdr"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, state, target in [("I5-B", s, "f32") for s in H.STATES] + [("I5-C", "end", "f32"), ("I5-B", "end", "f16")]:
        p = out / f"{name}-{state}-{target}.json"
        if not p.exists():
            spawn("stress", state, name, target, p)
        if p.exists():
            d = json.loads(p.read_text()); rows.append(d)
            print(name, state, target, {k: d[k] for k in ("max_component", "headroom", "clipped", "out_of_domain", "nonfinite", "negative_pixels", "negative_max", "gpu_increase_mib")}, flush=True)
    (out / "stress.json").write_text(json.dumps(rows, indent=1))


def motion():
    import light02_motion as M
    out, res = BASE / "motion", {}
    for clip in ("close", "photon-sphere", "horizon", "end"):
        for cfg in ("02", "final"):
            p = out / clip / cfg / "stats.json"
            if not p.exists():
                spawn("motion", clip, cfg)
            res[f"{clip} {cfg}"] = d = json.loads(p.read_text())
            q = d["reference"]
            print(clip, cfg, "finite", d["finite"], "step %.4f d2p95 %.4f uvp99 %.5f ref %.4f errchg p50 %.4f p95 %.4f" % (d["frame_step_max"], d["second_difference"]["p95"], d["chroma_second_difference"]["p99"], q["reference_second_difference_p95"], q["error_change_p50"], q["error_change_p95"]), flush=True)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "60", "-i", str(out / clip / "02/%03d.png"), "-framerate", "60", "-i", str(out / clip / "final/%03d.png"),
                        "-filter_complex", "hstack=inputs=2", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out / f"{clip}.mp4")], check=True)
    (out / "motion.json").write_text(json.dumps(res, indent=1))


BENCH = {"accepted": dict(sky_model="sky02g", lens_footprint="point-strip", lens_disk="line-emission-exact"), "02-D5": dict(R.CONFIGS["D5-29k"], lens_footprint="point-strip", lens_disk="line-emission-exact"),
         "I5-B": None, "I5-B-quality": dict(lens_disk="line-emission-xgt-qq-exact")}


def bench_one(state, name, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_hdr import Sampler, gpu_memory_mib
    import light01_frequency as F
    base = gpu_memory_mib()
    s = Sampler(); s.start()
    key = name.replace("-again", "")
    b = time.perf_counter()
    r = OfflineRenderer(replace(PRESETS["I5-B" if key.startswith("I5") else "D09-S1-R3"], width=7680, height=3840, **(BENCH[key] or {})), "RTX 3050", profile=True)
    start = time.perf_counter() - b
    t = F.film_states()[state][0]
    shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot)
    w = []
    for _ in range(1 if "quality" in name else 2):
        b = time.perf_counter(); _, m = r.render(t, shot); w.append(time.perf_counter() - b)
    d = dict(state=state, config=name, warm_s=min(w), warm_all=w, startup_s=start, samples=m["temporal_samples"], gpu_increase_mib=s.peak - base, renderer=r.renderer)
    s.running = False
    r.close()
    Path(out).write_text(json.dumps(d))


def bench():
    out, rows = BASE / "bench", []
    out.mkdir(parents=True, exist_ok=True)
    for st in ("cut-14rg", "photon-sphere", "end"):
        for n in ("accepted", "02-D5", "I5-B", "accepted-again") + (("I5-B-quality",) if st != "end" else ()):
            p = out / f"{st}-{n}.json"
            if not p.exists():
                spawn("bench", st, n, p)
            if p.exists():
                d = json.loads(p.read_text()); rows.append(d)
                print(st, n, f"{d['warm_s']:.2f} s, +{d['gpu_increase_mib']:.0f} MiB, start-up {d['startup_s']:.1f} s", flush=True)
    (out / "bench.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    job(*sys.argv[2:]) if sys.argv[1] == "job" else {"views": views, "stress": stress, "motion": motion, "bench": bench}[sys.argv[1]]()
