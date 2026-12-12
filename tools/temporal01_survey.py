"""TEMPORAL-01/01 section 10 and 24: an economical survey of the 300-second journey (docs/TEMPORAL-01-01.md).

  survey   full sphere at 2048 x 1024 (I6-REF scene code, scene-linear): brightness and light shares by component,
           frame-to-frame and in-exposure change, quadrature-error estimates from nested midpoint rules on a 16-step grid,
           the production sample count and R3 field strata, at coarse times plus dense ones at the events
  cost     one full 8K scene pass (one spatial sample) and one field update at coarse times: integration cost along the film
Run from the project venv: python tools/temporal01_survey.py survey|cost"""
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
from cosmic_engine import offline as O, temporal as T  # noqa: E402

OUT = T1.OUT / "survey"


def survey_times():
    coarse = np.arange(0.0, 300.0, 2.0)
    dense = np.concatenate([np.arange(214.0, 219.01, 0.25), np.arange(226.0, 230.01, 0.5), np.arange(239.0, 241.001, 0.05),
                            np.arange(296.0, 299.99, 0.5), [299.95, 299.9833]])
    frames = sorted({int(round(t * 60)) for t in np.concatenate([coarse, dense])})
    return [f for f in frames if f <= 17999]


def solid_angle_weights(h, w):
    lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    wt = np.cos(lat)[:, None] * np.ones((1, w))
    return wt / wt.sum()


def survey(argv):
    w, h = 2048, 1024
    T1.W, T1.H = w, h
    s = T1.CropSampler(T1.config(width=w, height=h))
    crop = [(0, 0, w, h)]
    wt = solid_angle_weights(h, w)
    duration = s.cfg.shutter_degrees / 360.0 / s.cfg.fps
    n = 16
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    began_all = clock.perf_counter()
    for index in survey_times():
        t = index / 60.0
        times, shift = s.r.exposure_times(t, s.shot)
        centre = 0.5 * (times[0] + times[-1])
        grid = T.grid_times(centre, duration, n)
        acc = T.RuleAccumulator(n)
        imgs = {}
        began = clock.perf_counter()
        t0 = dict(s.timing)
        for j in range(n + 1):
            img = s.instant(float(grid[j]), crop)[0]
            acc.add(j, img)
            if j in (0, n // 2, n):
                imgs[j] = img
        pass_s = (s.timing["scene_s"] - t0["scene_s"]) / (n + 1)
        field_s = (s.timing["field_s"] - t0["field_s"]) / (n + 1)
        nxt = s.instant(min((index + 1) / 60.0, O.FILM_SECONDS), crop)[0]
        comps = {v: T.luminance(s.instant(t, crop, view=v)[0]) for v in ("order-1", "stars", "diffuse")}
        s.set_state(t, view="normal")
        y = T.luminance(imgs[n // 2])
        total = float((y * wt).sum())
        state = s.r.state(t, s.shot)
        ref = acc.result("mid8")
        yref = T.luminance(ref)
        def change(a, b):
            d = np.abs(T.luminance(a) - T.luminance(b))
            rel = d / np.maximum(np.maximum(T.luminance(a), T.luminance(b)), T1.FLOOR)
            return {"mean_rel": float((d * wt).sum() / max(total, 1e-30)), "p99_rel": float(np.percentile(rel, 99)),
                    "p999_rel": float(np.percentile(rel, 99.9)), "frac_gt_10pct": float((wt * (rel > 0.1)).sum())}
        est = {}
        for rule in ("mid1", "mid2", "mid4"):
            e = np.abs(T.luminance(acc.result(rule)) - yref) / np.maximum(yref, T1.FLOOR)
            est[rule] = {"p99": float(np.percentile(e, 99)), "p999": float(np.percentile(e, 99.9)), "max": float(e.max()),
                         "mean_abs_rel": float((wt * np.abs(T.luminance(acc.result(rule)) - yref)).sum() / max(total, 1e-30))}
        field_times = None
        if s.r.flow is not None:
            field_times = s.r.field_updates(times)
        higher = y - comps["order-1"] - comps["stars"] - comps["diffuse"]
        row = {"index": index, "t": t, "state": state, "exposure_shift_s": shift, "production_samples": len(times),
               "r3_strata": len(field_times) if field_times else None,
               "mean_luminance": total, "max_luminance": float(y.max()),
               "share": {"direct_disk": float((comps["order-1"] * wt).sum() / total), "higher_order": float((higher * wt).sum() / total),
                         "stars": float((comps["stars"] * wt).sum() / total), "diffuse": float((comps["diffuse"] * wt).sum() / total)},
               "frame_to_frame": change(nxt, imgs[n // 2]), "in_exposure": change(imgs[n], imgs[0]),
               "quadrature_vs_mid8": est, "pass_s_2k": pass_s, "field_s": field_s, "wall_s": clock.perf_counter() - began}
        rows.append(row)
        print(f"{index} t={t:.3f} r={state['observer_radius']:.4f} L={total:.4g} f2f={row['frame_to_frame']['p99_rel']:.3g} "
              f"exp={row['in_exposure']['p99_rel']:.3g} mid4={est['mid4']['p99']:.3g} mid1={est['mid1']['p99']:.3g} n={len(times)} m={row['r3_strata']}", flush=True)
        if index % 60 == 0 or len(rows) % 10 == 0:
            (OUT / "survey.json").write_text(json.dumps({"rows": rows}, indent=1))
        if index in (360, 7524, 10885, 12262, 13084, 13682, 14400, 15248, 17421, 17999):
            np.save(OUT / f"frame-{index}.npy", imgs[n // 2].astype(np.float16))
    (OUT / "survey.json").write_text(json.dumps({"rows": rows, "wall_s": clock.perf_counter() - began_all, "timing": s.timing,
                                                 "resolution": [w, h], "grid": n, "renderer": s.r.renderer}, indent=1))
    s.close()


def timed_pass(s):
    """One full-frame scene pass at the centre offset, no readback."""
    r, p = s.r, s.program
    p["footprint_scale"].value = 1.0
    p["pixel_offset"].value = (0.0, 0.0)
    r.scene.use()
    r.ctx.finish()
    began = clock.perf_counter()
    for y0 in range(0, T1.H, 256):
        r.scene.scissor = (0, y0, T1.W, min(256, T1.H - y0))
        r.view.triangle.render(mode=O.moderngl.TRIANGLES, vertices=3)
        r.ctx.finish()
    r.scene.scissor = None
    return clock.perf_counter() - began


def cost(argv):
    """Full 8K scene passes (one spatial sample, production bands of 256 rows, synchronised) and field updates."""
    s = T1.CropSampler()
    crop = [(0, 0, T1.W, T1.H)]
    rows = []
    frames = sorted({int(round(t * 60)) for t in list(np.arange(0, 300, 10.0)) + [217.6, 222.7, 228.04, 232.6, 237.3, 240.0, 245.0, 254.14, 290.35, 299.98]})
    OUT.mkdir(parents=True, exist_ok=True)
    for index in frames:
        t = min(index / 60.0, 299.9833)
        s.set_state(t)                                    # field and camera (excluded from the pass time)
        f0 = clock.perf_counter()
        s.r._field(s.r.state(t + 1e-4, s.shot)["disk_time"])     # one forced field update, timed
        s.r.ctx.finish()
        field = clock.perf_counter() - f0
        s.set_state(t)
        scene, scene2 = timed_pass(s), timed_pass(s)
        times, _ = s.r.exposure_times(t, s.shot)
        rows.append({"index": index, "t": t, "r": s.r.state(t, s.shot)["observer_radius"], "pass_s": min(scene, scene2),
                     "pass_s_runs": [scene, scene2], "field_s": field, "production_samples": len(times),
                     "r3_strata": len(s.r.field_updates(times)) if s.r.flow is not None else None})
        print(rows[-1], flush=True)
    (OUT / "cost-8k.json").write_text(json.dumps({"rows": rows, "renderer": s.r.renderer,
                                                   "note": "scene pass: one spatial sample over the full 7680 x 3840 frame, drawn in bands of 256 rows with a finish after each (the production draws 16 bands); readback of the whole frame excluded"}, indent=1))
    s.close()


def spatial(argv):
    """Section 8 (joint attribution): spatial convergence at one instant, by component. s x s stratified sub-pixel samples,
    s = 1, 2, 4, 8, 16, each with the production footprint scale 1 / s; components from the RING-01/01 views."""
    out = T1.OUT / "spatial"
    out.mkdir(parents=True, exist_ok=True)
    s = T1.CropSampler()
    res = {}
    cases = {"distant": (360, "centre"), "intermediate": (7524, "centre"), "photon-sphere": (13682, "ring")}
    try:
        for name, (index, region) in cases.items():
            t = index / 60.0
            crops = T1.crops_for(region, s.r.state(t, s.shot)["observer_radius"])
            row = {}
            imgs = {}
            for view in ("normal", "stars", "diffuse", "disk"):
                for n in (1, 2, 4, 8, 16):
                    imgs[(view, n)] = np.concatenate(s.instant(t, crops, view=view, spatial=n), axis=1)
            for view in ("normal", "stars", "diffuse", "disk"):
                ref = imgs[(view, 16)]
                yr = T.luminance(ref)
                row[view] = {}
                for n in (1, 2, 4, 8):
                    y = T.luminance(imgs[(view, n)])
                    rel = (y - yr) / np.maximum(yr, T1.FLOOR)
                    row[view][f"s{n}_vs_s16"] = {"p99": float(np.percentile(np.abs(rel), 99)), "p999": float(np.percentile(np.abs(rel), 99.9)),
                                                 "integrated": float((y.sum() - yr.sum()) / max(yr.sum(), 1e-30)), "mean_abs_rel_weighted": float(np.abs(y - yr).sum() / max(yr.sum(), 1e-30))}
                np.save(out / f"{name}-{view}-s2.npy", imgs[(view, 2)].astype(np.float32))
                np.save(out / f"{name}-{view}-s16.npy", ref.astype(np.float32))
            res[name] = row
            print(name, json.dumps(row), flush=True)
            (out / "spatial.json").write_text(json.dumps(res, indent=1))
    finally:
        s.close()


def laplace(y):
    return 4 * y - np.roll(y, 1, 0) - np.roll(y, -1, 0) - np.roll(y, 1, 1) - np.roll(y, -1, 1)


def shutter(argv):
    """Section 7: one 129-point grid over a 360-degree exposure (1/60 s) holds the instantaneous image (j = 64) and the
    references of the 90, 180 and 360-degree shutters (midpoints of 16, 32 and 64 strata). 60 FPS 360 degrees is also the
    exposure of 30 FPS 180 degrees. Two consecutive frames per case."""
    out = T1.OUT / "shutter"
    out.mkdir(parents=True, exist_ok=True)
    s = T1.CropSampler()
    cases = {"distant": (360, "centre"), "close-disk": (12262, "centre"), "strong-4.9": (13084, "ring"), "photon-sphere": (13682, "ring"),
             "interior-1.0": (17421, "ring")}
    n = 128
    sets = {"instant": [64], "90": list(range(49, 80, 2)), "180": list(range(33, 96, 2)), "360": list(range(1, 128, 2))}
    res = {}
    try:
        for name, (index, region) in cases.items():
            frames = {}
            crops = T1.crops_for(region, s.r.state(index / 60.0, s.shot)["observer_radius"])
            for k in (0, 1):
                t = (index + k) / 60.0
                grid = T.grid_times(t, 1.0 / 60.0, n)
                need = sorted(set(sum(sets.values(), [])))
                sums = {key: 0.0 for key in sets}
                for j in need:
                    img = np.concatenate(s.instant(float(grid[j]), crops), axis=1).astype(np.float64)
                    for key, js in sets.items():
                        if j in js:
                            sums[key] = sums[key] + img / len(js)
                frames[k] = sums
                if k == 0:
                    for key, v in sums.items():
                        np.save(out / f"{name}-{key}.npy", v.astype(np.float32))
            comps = {v: T.luminance(np.concatenate(s.instant(index / 60.0, crops, view=v), axis=1)) for v in ("order-1", "stars", "diffuse")}
            s.set_state(index / 60.0, view="normal")
            y0 = T.luminance(frames[0]["instant"])
            higher = y0 - comps["order-1"] - comps["stars"] - comps["diffuse"]
            lit = y0 > T1.FLOOR
            regions = {"disk_direct": lit & (comps["order-1"] > 0.5 * y0), "higher_order": lit & (higher > 0.5 * y0),
                       "stars": lit & (comps["stars"] > 0.5 * y0)}
            peaks = regions["stars"] & (comps["stars"] >= np.maximum.reduce([np.roll(comps["stars"], d, a) for d in (-1, 1) for a in (0, 1)]))
            row = {}
            for key in sets:
                y = T.luminance(frames[0][key])
                yn = T.luminance(frames[1][key])
                lap, lap0 = laplace(y), laplace(y0)
                r = {}
                for g, m in regions.items():
                    if m.any():
                        r[g] = {"detail_vs_instant": float((lap[m] ** 2).sum() / max((lap0[m] ** 2).sum(), 1e-30)),
                                "frame_to_frame_rel_p99": float(np.percentile(np.abs(yn - y)[m] / np.maximum(y[m], T1.FLOOR), 99)),
                                "frame_to_frame_highpass_energy": float((laplace(yn - y)[m] ** 2).sum() / max((lap[m] ** 2).sum(), 1e-30))}
                if peaks.any():
                    r["star_peak_vs_instant_median"] = float(np.median(y[peaks] / np.maximum(y0[peaks], 1e-30)))
                    r["star_peaks"] = int(peaks.sum())
                row[key] = r
            res[name] = row
            print(name, json.dumps(row), flush=True)
            (out / "shutter.json").write_text(json.dumps(res, indent=1))
    finally:
        s.close()


if __name__ == "__main__":
    globals()[sys.argv[1]](sys.argv[2:])
