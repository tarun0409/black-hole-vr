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
                          boundary_tau=0.05, boundary_bright=10.0),
           # Exact disk field for every refinement sub-sample (boundary_field), after the hybrid darkened moving disk material.
           "refine-xf": dict(temporal_samples=4, strong_samples=4, field_reuse="exact", boundary_refine=8, boundary_flag="geometric", boundary_k=2.0,
                             boundary_field="exact"),
           "hybrid-xf": dict(temporal_samples=4, strong_samples=4, field_reuse="exact", boundary_refine=8, boundary_flag="hybrid", boundary_k=2.0,
                             boundary_tau=0.05, boundary_bright=10.0, boundary_field="exact"),
           # The production schedule's per-frame sample counts (4/8/16) with an exact field, alone and with the geometric refinement.
           "sched-exact": dict(field_reuse="exact"),
           "sched-refine": dict(field_reuse="exact", boundary_refine=8, boundary_flag="geometric", boundary_k=2.0),
           # The preferred candidate: production sample counts, exact field, 32 boundary samples whatever n (m = 32 // n).
           "sched-total32": dict(field_reuse="exact", boundary_total=32, boundary_flag="geometric", boundary_k=2.0),
           "sched-total64": dict(field_reuse="exact", boundary_total=64, boundary_flag="geometric", boundary_k=2.0),
           # Ring reference: 256 boundary instants (i + 1/2) / 256, which coincide with neither the 32- nor the 64-point grids (the
           # 64-sample reference's instants equal sched-total64's, so that pair agrees by construction). Used inside the band only.
           "ring256": dict(field_reuse="exact", boundary_total=256, boundary_flag="geometric", boundary_k=2.0)}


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
            if name == "ring256":                   # the geometric band (identical for every k = 2 configuration at this frame)
                np.save(OUT / f"band-{f}.npy", (np.frombuffer(r.flag_tex.read(), np.uint8).reshape(H, W) > 127)[::-1])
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


def analyse_ring():
    """Every configuration against a composite reference: ring256 inside the geometric band, the 64-sample reference outside.
    Reported inside the band (the photon-ring line) and over the whole sphere; also the 64-sample reference's own error in the
    band against ring256. The display (glare) of each frame is global, so a composite of two displays differs from one display
    of a composite scene by the glare of the band's change: negligible next to the residuals measured (band 0.03-0.08%)."""
    L = np.array([0.2126, 0.7152, 0.0722])
    res = {}
    for name in ["reference"] + [n for n in CONFIGS if n not in ("reference", "ring256")]:
        if not (OUT / f"{name}-10885.npy").exists():
            continue
        row = {}
        for f in FRAMES:
            band = np.load(OUT / f"band-{f}.npy")
            ring = np.load(OUT / f"ring256-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
            ref = np.load(OUT / f"reference-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
            comp = np.where(band[..., None], ring, ref)
            del ring, ref
            c = np.load(OUT / f"{name}-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
            a = np.abs((c - comp) @ L)
            del c, comp
            ab = a[band]
            row[f] = {"band_pixels": int(band.sum()), "band_p99": float(np.percentile(ab, 99)), "band_max": float(ab.max()),
                      "band_over_1": int((ab > 1).sum()), "band_over_4": int((ab > 4).sum()),
                      "all_p99": float(np.percentile(a, 99)), "all_max": float(a.max()), "all_over_1": int((a > 1).sum()), "all_over_4": int((a > 4).sum())}
        res[name] = row
        print(name, {f: {k: round(v, 2) for k, v in r.items()} for f, r in row.items()}, flush=True)
    (OUT / "fullsphere-ring.json").write_text(json.dumps(res, indent=1))


def outside_band(name="sched-total32", top=12):
    """Where the largest residuals outside the geometric band lie: for the top pixels of |candidate - reference| outside the
    band, their distance to the nearest band pixel and the reference's luminance (display codes)."""
    L = np.array([0.2126, 0.7152, 0.0722])

    def distance(points, band_yx):                         # pixels to the nearest band pixel (longitude wraps)
        out = []
        for y, x in points:
            dx = np.abs(band_yx[:, 1] - x)
            dx = np.minimum(dx, W - dx)
            out.append(float(np.sqrt(((band_yx[:, 0] - y) ** 2 + dx ** 2).min())))
        return np.array(out)

    res = {}
    for f in FRAMES:
        band = np.load(OUT / f"band-{f}.npy")
        band_yx = np.argwhere(band).astype(np.float64)
        ref = np.load(OUT / f"reference-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
        c = np.load(OUT / f"{name}-{f}.npy").astype(np.float64) * (1023.0 / 65535.0)
        a = np.abs((c - ref) @ L)
        a[band] = 0.0
        idx = np.argsort(a.ravel())[-top:][::-1]
        ys, xs = np.unravel_index(idx, a.shape)
        lum = ref @ L
        top_d = distance(zip(ys, xs), band_yx)
        res[f] = [{"y": int(y), "x": int(x), "codes": float(a[y, x]), "px_from_band": float(d), "ref_luma": float(lum[y, x])}
                  for y, x, d in zip(ys, xs, top_d)]
        over = np.argwhere(a > 4)
        d4 = distance(over, band_yx) if len(over) else np.array([])
        res[f"{f}_over_4_by_distance"] = {k: int(((d4 > lo) & (d4 <= hi)).sum()) for k, (lo, hi) in
                                          {"1-4px": (0, 4), "4-16px": (4, 16), "16-64px": (16, 64), ">64px": (64, 1e9)}.items()}
        print(f, res[f"{f}_over_4_by_distance"], [(r["codes"].__round__(1), r["px_from_band"].__round__(0), r["ref_luma"].__round__(0)) for r in res[f][:6]], flush=True)
        del ref, c, a, lum
    (OUT / f"outside-band-{name}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "outside-band":
        outside_band(*sys.argv[2:3])
    elif len(sys.argv) > 1 and sys.argv[1] == "analyse-ring":
        analyse_ring()
    elif len(sys.argv) > 2 and sys.argv[1] == "render":
        render(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "analyse":
        analyse()
    else:
        for name in CONFIGS:
            subprocess.run([sys.executable, __file__, "render", name], check=True)
        analyse()
