"""TEMPORAL-01/02 section 9: selected candidates on complete 7680 x 3840 panoramas through the actual I6-REF display pipeline
(compact spherical glare, look, 10-bit output, dither), against a 64-sample exact-field reference rendered the same way.
Configurations (one renderer process each): reference (64 samples, exact field), production (frozen control), exact4,
refine (4 exact-field samples + boundary_refine 8, tau 0.05), r3-4 (4 samples, R3). Frames: 14 r_g (two consecutive),
the photon sphere, the horizon. Output: 10-bit code differences over the whole sphere (p95, p99, p99.9, max, pixels and
square degrees above 1 and 4 codes, their latitude-weighted extent), frame-to-frame change of the residual, render timing.
Run from the project venv: python tools/temporal02_fullsphere.py [render CONFIG]"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/fullsphere"
FRAMES = (10885, 10886, 13682, 14400)
W, H = 7680, 3840
CONFIGS = {"reference": dict(temporal_samples=64, strong_samples=64, field_reuse="exact"),
           "production": dict(),
           "exact4": dict(temporal_samples=4, strong_samples=4, field_reuse="exact"),
           "refine": dict(temporal_samples=4, strong_samples=4, field_reuse="exact", boundary_refine=8, boundary_flag="geometric", boundary_k=2.0),
           "r3-4": dict(temporal_samples=4, strong_samples=4),
           "hybrid": dict(temporal_samples=4, strong_samples=4, field_reuse="exact", boundary_refine=8, boundary_flag="hybrid", boundary_k=2.0,
                          boundary_tau=0.05, boundary_bright=10.0)}


def render(name):
    from cosmic_engine import offline as O
    cfg = replace(O.PRESETS["I6-REF"], **CONFIGS[name])
    import threading
    sys.path.insert(0, str(ROOT / "tools"))
    import temporal01_encode as E1
    stop, vram = threading.Event(), []
    threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    timing = {}
    try:
        for f in FRAMES:
            import time
            t0 = time.perf_counter()
            rgb, meta = r.render(f / 60.0, O.Shot("film", 0.0, O.FILM_SECONDS))
            meta["timing"]["frame_s"] = time.perf_counter() - t0
            np.save(OUT / f"{name}-{f}.npy", rgb)
            timing[f] = meta["timing"]
            print(name, f, round(meta["timing"]["frame_s"], 1), flush=True)
    finally:
        r.close()
        stop.set()
    timing["process"] = {"vram_mib_peak": max(vram) if vram else None, **E1.own_memory()}
    (OUT / f"{name}-timing.json").write_text(json.dumps(timing, indent=1))


def analyse():
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    px_deg2 = ((360.0 / W) * (180.0 / H) * np.cos(lat))[:, None]
    L = np.array([0.2126, 0.7152, 0.0722])
    res = {}
    for name in CONFIGS:
        if name == "reference" or not (OUT / f"{name}-timing.json").exists():
            continue
        row, prev = {}, None
        for f in FRAMES:
            ref = np.load(OUT / f"reference-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
            c = np.load(OUT / f"{name}-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
            d = (c - ref) @ L
            a = np.abs(d)
            row[f] = {"code10_p95": float(np.percentile(a, 95)), "code10_p99": float(np.percentile(a, 99)), "code10_p999": float(np.percentile(a, 99.9)),
                      "code10_max": float(a.max()), "pixels_over_1": int((a > 1).sum()), "pixels_over_4": int((a > 4).sum()),
                      "deg2_over_1": float(np.broadcast_to(px_deg2, a.shape)[a > 1].sum()), "deg2_over_4": float(np.broadcast_to(px_deg2, a.shape)[a > 4].sum()),
                      "mean_bias": float(d.mean())}
            if f == 10886 and prev is not None:
                row["d1_10885_10886"] = {"p99": float(np.percentile(np.abs(d - prev), 99)), "max": float(np.abs(d - prev).max())}
            prev = d
        timing = json.loads((OUT / f"{name}-timing.json").read_text())
        row["frame_s"] = {f: timing[str(f)]["frame_s"] for f in FRAMES}
        row["process"] = timing.get("process")
        res[name] = row
        print(name, json.dumps({k: (v if not isinstance(v, dict) else {kk: round(vv, 3) if isinstance(vv, float) else vv for kk, vv in v.items()}) for k, v in row.items()}), flush=True)
    res["reference_frame_s"] = {f: json.loads((OUT / "reference-timing.json").read_text())[str(f)]["frame_s"] for f in FRAMES}
    (OUT / "fullsphere.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[1] == "render":
        render(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "analyse":
        analyse()
    else:
        for name in CONFIGS:
            subprocess.run([sys.executable, __file__, "render", name], check=True)
        analyse()
