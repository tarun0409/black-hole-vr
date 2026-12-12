"""TEMPORAL-01/02 sections 4-7: shadow-boundary temporal integration (docs/TEMPORAL-01-02.md).

  series STATE   a native 8K crop (128 x 128) straddling the critical curve, left of the hole on the horizon line, at the
                 middle frame of the state's TEMPORAL-01/01 window. Instantaneous scene-linear images (2 x 2 spatial, exact
                 field) at the 1,025 times j / 1024 of the exposure and, independently, at the 997 stratified midpoints
                 (k + 1/2) / 997 (no time in common with the first grid). Every 8th grid time also: the captured fraction of
                 the four sub-samples (classification view), the components (first crossing, crossings 2-5+, stars, diffuse)
                 and a 4 x 4 spatial image. The production frame (schedule and R3 strata) is rendered from its own samples.
  analyse        localized references and their uncertainty, the causes of the production error per boundary pixel, and the
                 integration candidates evaluated on the same series (uniform n; refinement of flagged pixels; transition
                 localisation); writes shadow.json
Run from the project venv: python tools/temporal02_shadow.py series STATE | analyse"""
from __future__ import annotations

import json
import sys
import time as clock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01 as T1  # noqa: E402
from cosmic_engine import temporal as T  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/02/shadow"
STATES = {"distant": 360, "intermediate": 7524, "cut-14rg": 10885, "close-disk": 12262, "photon-sphere": 13682,
          "horizon": 14400, "interior-1.0": 17421}
SIZE = 128
N = 1024
M = 997


def crop_for(radius):
    a = T1.shadow_degrees(radius) * T1.PX_PER_DEG
    x = int(round(T1.W / 2 - a - SIZE / 2)) // 2 * 2
    return [(x, T1.H // 2 - SIZE // 2, SIZE, SIZE)]


def series(name):
    OUT.mkdir(parents=True, exist_ok=True)
    index = STATES[name]
    t = index / 60.0
    s = T1.CropSampler()
    try:
        crop = crop_for(s.r.state(t, s.shot)["observer_radius"])
        times, _ = s.r.exposure_times(t, s.shot)
        duration = s.cfg.shutter_degrees / 360.0 / s.cfg.fps
        centre = 0.5 * (times[0] + times[-1])
        start = centre - 0.5 * duration
        began = clock.perf_counter()
        grid = np.zeros((N + 1, SIZE, SIZE, 3), np.float32)
        sub = {k: np.zeros((N // 8 + 1, SIZE, SIZE, 3), np.float32) for k in ("captured", "order1", "higher", "stars", "diffuse", "spatial4")}
        for j in range(N + 1):
            tj = start + j / N * duration
            grid[j] = s.instant(tj, crop)[0]
            if j % 8 == 0:
                k = j // 8
                fate = s.instant(tj, crop, view="classification")[0]
                sub["captured"][k, ..., 0] = np.clip(fate[..., 0] - fate[..., 1], 0, 1)
                sub["order1"][k] = s.instant(tj, crop, view="order-1")[0]
                sub["higher"][k] = sum(s.instant(tj, crop, view=v)[0] for v in ("order-2", "order-3", "order-4", "order-5+"))
                sub["stars"][k] = s.instant(tj, crop, view="stars")[0]
                sub["diffuse"][k] = s.instant(tj, crop, view="diffuse")[0]
                sub["spatial4"][k] = s.instant(tj, crop, spatial=4)[0]
                s.set_state(tj, view="normal")
        offset = np.zeros((M, SIZE, SIZE, 3), np.float32)
        for k in range(M):
            offset[k] = s.instant(start + (k + 0.5) / M * duration, crop)[0]
        prod, info = s.production(t, crop)
        np.savez(OUT / f"{name}.npz", grid=grid, offset=offset, production=prod[0].astype(np.float32),
                 **{k: (v[..., 0] if k == "captured" else v) for k, v in sub.items()})
        meta = {"state": name, "index": index, "t": t, "radius": s.r.state(t, s.shot)["observer_radius"], "crop": crop,
                "exposure": [start, start + duration], "production": info, "wall_s": clock.perf_counter() - began, "timing": s.timing}
        (OUT / f"{name}.json").write_text(json.dumps(meta, indent=1))
        print(name, crop, f"{meta['wall_s']:.0f} s", flush=True)
    finally:
        s.close()


# ------------------------------------------------------------------------------------------------ analysis
def trapezoid(g):
    w = np.full(g.shape[0], 1.0 / (g.shape[0] - 1))
    w[[0, -1]] *= 0.5
    return np.tensordot(w, g.astype(np.float64), axes=1)


def simpson(g):
    n = g.shape[0] - 1
    w = np.ones(n + 1)
    w[1:-1:2], w[2:-1:2] = 4.0, 2.0
    return np.tensordot(w / (3.0 * n), g.astype(np.float64), axes=1)


def midpoint(g, n):
    idx = ((2 * np.arange(n) + 1) * (g.shape[0] - 1)) // (2 * n)
    return g[idx].astype(np.float64).mean(0), idx


def look_codes(x, post):
    post.load(np.asarray(x, np.float32))
    return post.show().astype(np.float64)[..., :3] * 1023.0


def analyse(argv):
    from dataclasses import replace
    import moderngl
    from cosmic_engine import cinema as C
    ctx = moderngl.create_standalone_context(require=330)
    post = C.PostProcessor(replace(C.LOOKS["I6"], glare="off", dither=False), context=ctx, bits=32)
    floor = T1.FLOOR
    res = {}
    for name in STATES:
        f = OUT / f"{name}.npz"
        if not f.exists():
            continue
        d = np.load(f)
        meta = json.loads((OUT / f"{name}.json").read_text())
        grid, offset = d["grid"], d["offset"]
        ref_t, ref_s = trapezoid(grid), simpson(grid)
        ref_m = offset.astype(np.float64).mean(0)
        ref = 0.5 * (ref_t + ref_m)
        y = T.luminance
        yref = y(ref)
        unc = np.abs(y(ref_t) - y(ref_m))
        cap = np.clip(d["captured"] / 2.0 ** T1.config().exposure, 0, 1)   # (129, H, W); the view carries the scene exposure
        events = (cap.max(0) - cap.min(0)) > 0.01           # visibility changes within the exposure
        mixed = ((cap > 0.01) & (cap < 0.99)).any(0)         # spatial coverage partial at some time
        boundary = events | mixed
        # production and uniform candidates
        cands = {"production": d["production"].astype(np.float64)}
        for n in (4, 8, 16, 32, 64, 128):
            cands[f"mid{n}"], _ = midpoint(grid, n)
        # refinement of flagged pixels: base mid4 samples, flag from their luminance range
        base, idx4 = midpoint(grid, 4)
        yb = y(grid[idx4].astype(np.float64))
        spread = (yb.max(0) - yb.min(0)) / np.maximum(yb.mean(0), floor)
        for tau in (0.01, 0.03, 0.1):
            flag = spread > tau
            for m in (2, 4, 8):
                finer, _ = midpoint(grid, 4 * m)          # flagged pixels: 4m stratified midpoints (base samples not reused)
                cands[f"refine-tau{tau}-x{m}"] = np.where(flag[..., None], finer, base)
            cands[f"_flag{tau}"] = flag
        # dilated range flag (computable on the GPU from the base samples: min, max, then a 3 x 3 maximum)
        def dilate(m):
            o = m.copy()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    o |= np.roll(np.roll(m, dy, 0), dx, 1)
            return o
        for tau in (0.05, 0.1, 0.2):
            flag = dilate(spread > tau)
            for m in (4, 8, 16):
                finer, _ = midpoint(grid, 4 * m)
                cands[f"dilated-tau{tau}-x{m}"] = np.where(flag[..., None], finer, base)
            cands[f"_flag{tau}d"] = flag
        codes_ref = look_codes(ref, post)
        row = {"radius": meta["radius"], "crop": meta["crop"], "pixels": SIZE * SIZE, "boundary_pixels": int(boundary.sum()),
               "event_pixels": int(events.sum()), "mixed_pixels": int(mixed.sum()),
               "reference_uncertainty": {"boundary_abs_lum_p99": float(np.percentile(unc[boundary], 99)) if boundary.any() else None,
                                         "boundary_rel_p99": float(np.percentile(unc[boundary] / np.maximum(yref[boundary], floor), 99)) if boundary.any() else None,
                                         "boundary_rel_max": float((unc[boundary] / np.maximum(yref[boundary], floor)).max()) if boundary.any() else None,
                                         "all_rel_p99": float(np.percentile(unc / np.maximum(yref, floor), 99)),
                                         "simpson_vs_trapezoid_rel_p99": float(np.percentile(np.abs(y(ref_s) - y(ref_t)) / np.maximum(yref, floor), 99))},
               "candidates": {}}
        # attribution of the production (and mid4) error to components, boundary pixels (129-point component references)
        comp = {k: d[k].astype(np.float64) for k in ("order1", "higher", "stars", "diffuse")}
        attr = {}
        for k, v in comp.items():
            cref = trapezoid(v)
            c4 = v[[16, 48, 80, 112]].mean(0)                # mid4 positions on the 129-point subgrid
            e = np.abs(y(c4 - cref))
            attr[k] = float(e[boundary].sum()) if boundary.any() else 0.0
        tot = sum(attr.values()) or 1.0
        row["mid4_error_share_by_component_boundary"] = {k: v / tot for k, v in attr.items()}
        # spatial: 4 x 4 against 2 x 2, both trapezoid over the 129 subgrid
        row["spatial4_vs_2_boundary_rel_p99"] = float(np.percentile(np.abs(y(trapezoid(d["spatial4"].astype(np.float64)) - trapezoid(grid[::8].astype(np.float64))))[boundary] / np.maximum(yref[boundary], floor), 99)) if boundary.any() else None
        # event statistics: transitions per pixel within the exposure
        flips = (np.abs(np.diff(cap, axis=0)) > 0.2).sum(0)
        row["transitions_per_event_pixel"] = {"mean": float(flips[events].mean()) if events.any() else 0, "max": int(flips.max())}
        for cname, cand in cands.items():
            if cname.startswith("_"):
                continue
            e = y(cand - ref)
            rel = np.abs(e) / np.maximum(yref, floor)
            codes = look_codes(cand, post)
            dc = np.abs((codes - codes_ref) @ T.LUMA)
            r = {}
            for g, m in (("boundary", boundary), ("other", ~boundary), ("all", np.ones_like(boundary))):
                if not m.any():
                    continue
                r[g] = {"abs_lum_p99": float(np.percentile(np.abs(e[m]), 99)), "rel_p99": float(np.percentile(rel[m], 99)),
                        "rel_p99_floor_x0.1": float(np.percentile(np.abs(e[m]) / np.maximum(yref[m], 0.1 * floor), 99)),
                        "rel_max": float(rel[m].max()), "integrated_rel": float(e[m].sum() / max(yref[m].sum(), 1e-30)),
                        "code10_p95": float(np.percentile(dc[m], 95)), "code10_p99": float(np.percentile(dc[m], 99)),
                        "code10_p999": float(np.percentile(dc[m], 99.9)), "code10_max": float(dc[m].max()),
                        "pixels_over_1_code": int((dc[m] > 1).sum()), "pixels_over_4_codes": int((dc[m] > 4).sum())}
            if cname.startswith(("refine", "dilated")):
                tau = float(cname.split("-")[1][3:])
                fl = cands[f"_flag{tau}" + ("d" if cname.startswith("dilated") else "")]
                m = int(cname.split("x")[-1])
                r["flagged_fraction"] = float(fl.mean())
                r["flag_recall_of_boundary"] = float((fl & boundary).sum() / max(boundary.sum(), 1))
                r["samples_per_pixel_mean"] = float(4 + 4 * m * fl.mean())
            row["candidates"][cname] = r
        # maps for the report
        np.save(OUT / f"{name}-maps.npy", np.stack([yref, unc, y(cands['production'] - ref), y(cands['mid4'] - ref), boundary.astype(float), events.astype(float)]).astype(np.float32))
        res[name] = row
        pb = row["candidates"]["production"].get("boundary", {})
        print(name, "boundary px", row["boundary_pixels"], "events", row["event_pixels"], "unc p99", row["reference_uncertainty"]["boundary_rel_p99"],
              "prod boundary rel p99", pb.get("rel_p99"), "codes p99/max", pb.get("code10_p99"), pb.get("code10_max"),
              "share", {k: round(v, 2) for k, v in row["mid4_error_share_by_component_boundary"].items()}, flush=True)
    post.close()
    (OUT / "shadow.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "series":
        series(sys.argv[2])
    else:
        analyse(sys.argv[2:])
