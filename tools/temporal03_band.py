"""TEMPORAL-01/03 sections 8-9: boundary-band width (k = 2, 4, 8) and sample count on native 7680 x 3840 panoramas.

Frames (the difficult states of TEMPORAL-01/02): 10885 (14 r_g), 13682 (photon sphere), 14400 (horizon). Each configuration
is I7-DEV with overrides, through the full I6-REF display pipeline, one renderer process per configuration:
  k2-32 (= I7-DEV), k4-32, k8-32       band half-width k pixels, 32 boundary samples
  k4-64                                 the quality alternative at the wider band
  ring256-k8                            256 boundary instants (i + 1/2) / 256 in the k = 8 band (the reference inside it)
  ring512-k8                            512 instants (i + 1/2) / 512 (disjoint from the 256 set; denser): checks the 256
                                        reference's uncertainty with independently positioned samples
Saved: <config>-<frame>.npy (16-bit display codes as rendered), band-k{2,4,8}-<frame>.npy (the flagged masks), timing.
analyse: composite reference = ring256-k8 inside the k = 8 band, the TEMPORAL-01/02 64-sample exact-field reference outside.
Reported per configuration and frame, in 10-bit codes, inside the k = 2 band, in the annulus between the k = 2 and k = 8 bands
(immediately outside the current band), and over the whole sphere: p99, p99.9, max, pixels and square degrees above 1 and 4
codes; ring512 against ring256 in the band; and the glare-coupling bound (sched-exact against sched-total32 of TEMPORAL-01/02
outside the k = 2 band, where their scenes are identical).
visuals: per frame, 384 x 384 native crops around the largest k2-32 residual inside the k = 2 band and the largest in the
annulus just outside it: the composite reference, then each candidate with |candidate - reference| (codes x 16, clipped
at 16 codes), to band/visuals/.
Run from the project venv: python tools/temporal03_band.py render CONFIG | analyse | visuals"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/TEMPORAL-01/03/band"
OLD = ROOT / "renders/refinements/TEMPORAL-01/02/fullsphere"
FRAMES = (10885, 13682, 14400)
W, H = 7680, 3840
CONFIGS = {"k2-32": dict(), "k4-32": dict(boundary_k=4.0), "k8-32": dict(boundary_k=8.0), "k4-64": dict(boundary_k=4.0, boundary_total=64),
           "ring256-k8": dict(boundary_k=8.0, boundary_total=256), "ring512-k8": dict(boundary_k=8.0, boundary_total=512)}
SCALE = 1023.0 / 65535.0


def render(name):
    from cosmic_engine import offline as O
    import temporal01_encode as E1
    import threading
    OUT.mkdir(parents=True, exist_ok=True)
    stop, vram = threading.Event(), []
    threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
    r = O.OfflineRenderer(replace(O.PRESETS["I7-DEV"], **CONFIGS[name]), require_renderer="RTX 3050")
    timing = {"renderer": r.renderer}
    try:
        for f in FRAMES:
            t0 = time.perf_counter()
            rgb, meta = r.render(f / 60.0, O.Shot("film", 0.0, O.FILM_SECONDS))
            meta["timing"]["frame_s"] = time.perf_counter() - t0
            np.save(OUT / f"{name}-{f}.npy", rgb)
            if name.endswith("-32"):
                k = name.split("-")[0]
                band = np.frombuffer(r.flag_tex.read(), np.uint8).reshape(H, W)[::-1] > 127
                np.save(OUT / f"band-{k}-{f}.npy", band)
                meta["timing"]["band_pixels"] = int(band.sum())
            timing[f] = meta["timing"]
            print(name, f, round(meta["timing"]["frame_s"], 1), flush=True)
    finally:
        r.close()
        stop.set()
    timing["process"] = {"vram_mib_peak": max(vram) if vram else None, **E1.own_memory()}
    (OUT / f"{name}-timing.json").write_bytes(json.dumps(timing, indent=1).encode())


def stats(a, mask, px_deg2):
    v = a[mask]
    if v.size == 0:
        return {"pixels": 0}
    return {"pixels": int(v.size), "p99": float(np.percentile(v, 99)), "p999": float(np.percentile(v, 99.9)), "max": float(v.max()),
            "over_1": int((v > 1).sum()), "over_4": int((v > 4).sum()),
            "deg2_over_1": float(np.broadcast_to(px_deg2, a.shape)[mask][v > 1].sum()),
            "deg2_over_4": float(np.broadcast_to(px_deg2, a.shape)[mask][v > 4].sum())}


def analyse():
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    px_deg2 = ((360.0 / W) * (180.0 / H) * np.cos(lat))[:, None]
    L = np.array([0.2126, 0.7152, 0.0722])
    res = {"frames": {}}
    for f in FRAMES:
        b2, b8 = np.load(OUT / f"band-k2-{f}.npy"), np.load(OUT / f"band-k8-{f}.npy")
        b4 = np.load(OUT / f"band-k4-{f}.npy")
        old_band = np.load(OLD / f"band-{f}.npy")
        ring = np.load(OUT / f"ring256-k8-{f}.npy").astype(np.float64) * SCALE
        ref64 = np.load(OLD / f"reference-{f}.npy").astype(np.float64) * SCALE
        comp = np.where(b8[..., None], ring, ref64)
        regions = {"band_k2": b2, "annulus_k2_k8": b8 & ~b2, "annulus_k2_k4": b4 & ~b2, "outside_k8": ~b8, "sphere": np.ones_like(b2)}
        row = {"band_pixels": {"k2": int(b2.sum()), "k4": int(b4.sum()), "k8": int(b8.sum())},
               "k2_band_equals_temporal02_band": bool((b2 == old_band).all())}
        cands = [(n, OUT / f"{n}-{f}.npy") for n in CONFIGS if n != "ring256-k8"]
        cands += [(f"t02-{n}", OLD / f"{n}-{f}.npy") for n in ("production", "reference", "sched-total64")]
        for name, path in cands:
            if not path.exists():
                continue
            a = np.abs((np.load(path).astype(np.float64) * SCALE - comp) @ L)
            row[name] = {reg: stats(a, m, px_deg2) for reg, m in regions.items()}
            del a
        # Independent check of the 256-instant reference: 512 disjoint instants, inside the k = 8 band.
        r512 = OUT / f"ring512-k8-{f}.npy"
        if r512.exists():
            d = np.abs((np.load(r512).astype(np.float64) * SCALE - ring) @ L)
            row["ring512_vs_ring256"] = {reg: stats(d, m, px_deg2) for reg, m in (("band_k2", b2), ("band_k8", b8))}
            del d
        # Glare coupling: sched-exact and sched-total32 share every scene pixel outside the k = 2 band.
        se, s32 = OLD / f"sched-exact-{f}.npy", OLD / f"sched-total32-{f}.npy"
        if se.exists() and s32.exists():
            d = np.abs((np.load(se).astype(np.float64) - np.load(s32).astype(np.float64)) * SCALE @ L)
            row["glare_coupling_outside_k2"] = stats(d, ~old_band, px_deg2)
            row["band_change_inside_k2"] = stats(d, old_band, px_deg2)
            del d
        res["frames"][f] = row
        del ring, ref64, comp
        print(f, json.dumps({k: (v.get("band_k2", {}).get("max"), v.get("annulus_k2_k8", {}).get("max"))
                             for k, v in row.items() if isinstance(v, dict) and "band_k2" in v}), flush=True)
    for name in CONFIGS:
        p = OUT / f"{name}-timing.json"
        if p.exists():
            res.setdefault("timing", {})[name] = json.loads(p.read_text())
    (OUT / "band.json").write_bytes(json.dumps(res, indent=1).encode())


def visuals():
    from PIL import Image
    vis = OUT / "visuals"
    vis.mkdir(exist_ok=True)
    L = np.array([0.2126, 0.7152, 0.0722])
    C = 384
    meta = {}
    for f in FRAMES:
        b2, b8 = np.load(OUT / f"band-k2-{f}.npy"), np.load(OUT / f"band-k8-{f}.npy")
        comp = np.where(b8[..., None], np.load(OUT / f"ring256-k8-{f}.npy"), np.load(OLD / f"reference-{f}.npy"))
        k2 = np.load(OUT / f"k2-32-{f}.npy")
        a = np.abs((k2.astype(np.float64) - comp) * SCALE @ L)
        for tag, region in (("band", b2), ("outside", b8 & ~b2)):
            masked = np.where(region, a, -1)
            y, x = np.unravel_index(np.argmax(masked), masked.shape)
            y0, x0 = int(np.clip(y - C // 2, 0, H - C)), int(np.clip(x - C // 2, 0, W - C))
            rows = [(comp[y0:y0 + C, x0:x0 + C] >> 8).astype(np.uint8)]
            for name in ("k2-32", "k4-32", "k8-32", "k4-64"):
                c = np.load(OUT / f"{name}-{f}.npy", mmap_mode="r")[y0:y0 + C, x0:x0 + C]
                d = np.abs((c.astype(np.float64) - comp[y0:y0 + C, x0:x0 + C]) * SCALE @ L)
                heat = np.repeat((np.clip(d * 16, 0, 255)).astype(np.uint8)[..., None], 3, -1)
                rows.append(np.concatenate([(c >> 8).astype(np.uint8), heat], 1))
            top = np.concatenate([rows[0], np.zeros_like(rows[0])], 1)
            Image.fromarray(np.concatenate([top] + rows[1:], 0)).save(vis / f"{f}-{tag}.png")
            meta[f"{f}-{tag}"] = {"crop_y0_x0": [y0, x0], "max_codes_k2_32": float(a[y, x]), "at": [int(y), int(x)]}
        del comp, k2, a
    (vis / "visuals.json").write_bytes(json.dumps(meta, indent=1).encode())


if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(sys.argv[2])
    elif sys.argv[1] == "visuals":
        visuals()
    else:
        analyse()
