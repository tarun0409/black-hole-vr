"""TEMPORAL-01/01: temporal references, convergence and diagnostics on native 8K crops (docs/TEMPORAL-01-01.md).

The CropSampler drives the production scene code (OfflineRenderer: state, camera, disk field, scene pass) at any film
time, disk-field time, diagnostic view and spatial sampling, but draws and reads back only a crop of the 7680 x 3840
equirectangular frame (scissor; pixels are independent). Instantaneous crops at the 129 times of a dyadic grid over the
exposure give every midpoint rule up to 64 samples, the trapezoid and Simpson rules from shared samples
(cosmic_engine/temporal.py); the production frame (I6-REF schedule and R3 field strata) is rebuilt from its own samples.

Studies (one GPU process each; outputs in renders/refinements/TEMPORAL-01/01/):
  validate   the crop sampler against the production renderer (full 8K frame, same crop)
  windows    temporal reference windows: convergence, production error, components, regions, display codes
  ...
Run from the project venv: python tools/temporal01.py STUDY [options]"""
from __future__ import annotations

import argparse
import json
import sys
import time as clock
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import offline as O, temporal as T  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/01"
W, H = 7680, 3840
FPS = 60.0
FILM = O.Shot("film", 0.0, O.FILM_SECONDS)


def config(name="I6-REF", **changes):
    return replace(O.PRESETS[name], **changes)


class CropSampler:
    """Production scene code, drawn and read back for crops only."""

    def __init__(self, cfg=None, yaw=0.0, pitch=0.0, views=True):
        cfg = cfg or config()
        if views and cfg.ring_view == "off":
            cfg = replace(cfg, ring_view="normal")          # diagnostic hooks compiled, unchanged output (checked by `validate`)
        self.cfg = cfg
        self.r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
        self.program = self.r.view.program
        self.shot = O.Shot("film", 0.0, O.FILM_SECONDS, yaw, pitch)
        self.timing = {"field_s": 0.0, "field_updates": 0, "scene_s": 0.0, "read_s": 0.0, "passes": 0}

    def orient(self, yaw, pitch):
        self.shot = O.Shot("film", 0.0, O.FILM_SECONDS, yaw, pitch)

    def set_state(self, t, field_t=None, view=None):
        r = self.r
        state = r.state(t, self.shot)
        r._set_camera(self.shot, state)
        if view is not None:
            from cosmic_engine.ring import set_view
            set_view(self.program, view)
        if r.flow is not None:
            began = clock.perf_counter()
            disk_time = state["disk_time"] if field_t is None else r.state(field_t, self.shot)["disk_time"]
            if r.flow.time != disk_time:
                r._field(disk_time)
                self.timing["field_updates"] += 1
            r.flow.bind(self.program)
            r.ctx.finish()
            self.timing["field_s"] += clock.perf_counter() - began
        return state

    def draw(self, crops, spatial=None):
        """Mean over the spatial offsets of the current state's scene-linear radiance in each crop (x, y, w, h; top-down)."""
        r, p = self.r, self.program
        s = spatial or self.cfg.spatial_samples
        offsets = [((i + 0.5) / s - 0.5, (j + 0.5) / s - 0.5) for j in range(s) for i in range(s)]
        p["footprint_scale"].value = 1.0 / s
        sums = [np.zeros((h, w, 3)) for (_, _, w, h) in crops]
        for off in offsets:
            p["pixel_offset"].value = off
            r.scene.use()
            began = clock.perf_counter()
            for (x, y, w, h) in crops:
                gy = H - y - h
                band = 256
                for y0 in range(gy, gy + h, band):
                    r.scene.scissor = (x, y0, w, min(band, gy + h - y0))
                    r.view.triangle.render(mode=O.moderngl.TRIANGLES, vertices=3)
                    r.ctx.finish()
            r.scene.scissor = None
            self.timing["scene_s"] += clock.perf_counter() - began
            self.timing["passes"] += 1
            began = clock.perf_counter()
            for k, (x, y, w, h) in enumerate(crops):
                data = r.scene.read(viewport=(x, H - y - h, w, h), components=3, dtype="f4", alignment=1)
                sums[k] += np.frombuffer(data, np.float32).reshape(h, w, 3)[::-1]
            self.timing["read_s"] += clock.perf_counter() - began
        p["pixel_offset"].value = (0.0, 0.0)
        p["footprint_scale"].value = 1.0
        return [x / len(offsets) / self.cfg.scene_scale for x in sums]

    def instant(self, t, crops, field_t=None, view=None, spatial=None):
        self.set_state(t, field_t, view)
        return self.draw(crops, spatial)

    def production(self, t, crops):
        """The production frame at film time t (exposure_times, samples_at and the R3 field strata of OfflineRenderer.render),
        accumulated in float64 (the GPU accumulates in float32)."""
        r = self.r
        times, _ = r.exposure_times(t, self.shot)
        r._prepare_frame_field(times)
        field_times = list(times)
        if r.flow is not None and self.cfg.field_reuse == "adaptive":
            m = len(r.adaptive_times)
            duration = self.cfg.shutter_degrees / 360.0 / self.cfg.fps
            start = 0.5 * (r.adaptive_times[0] + r.adaptive_times[-1]) - 0.5 * duration
            field_times = [r.adaptive_times[min(m - 1, max(0, int((x - start) / duration * m)))] for x in times]
        acc = None
        for x, ft in zip(times, field_times):
            imgs = self.instant(x, crops, field_t=ft)
            acc = imgs if acc is None else [a + b for a, b in zip(acc, imgs)]
        return [a / len(times) for a in acc], {"times": list(map(float, times)), "field_times": list(map(float, field_times)),
                                               "strata": len(set(field_times))}

    def close(self):
        self.r.close()


def crop_join(parts):
    """Crops that wrap the longitude seam are drawn as two rectangles and joined left to right."""
    return np.concatenate(parts, axis=1) if len(parts) > 1 else parts[0]


def region_crops(name):
    """Named regions of the 7680 x 3840 panorama (yaw 0, pitch 0 puts the black hole at the centre)."""
    return {"centre": [(3328, 1664, 1024, 512)],                                  # +-24 x 24 degrees around the black hole
            "wide": [(2816, 1408, 2048, 1024)],
            "seam": [(7168, 1664, 512, 512), (0, 1664, 512, 512)],               # rear: across the longitude seam
            "zenith": [(0, 0, 7680, 96)], "nadir": [(0, 3744, 7680, 96)]}[name]


# ------------------------------------------------------------------------------------------------ validate
def validate(args):
    """Production renderer (full 8K frame, I6-REF) against the crop sampler in the same crop: run --part full, then
    --part crop (separate processes: one 8K renderer per process)."""
    out = OUT / "validate"
    out.mkdir(parents=True, exist_ok=True)
    t = args.t
    crops = region_crops(args.region)
    if args.part == "full":
        r = O.OfflineRenderer(config(), require_renderer="RTX 3050")
        began = clock.perf_counter()
        rgb, meta = r.render(t, FILM)
        wall = clock.perf_counter() - began
        lin = r.scene_linear(t, FILM)
        parts = [lin[y:y + h, x:x + w] for (x, y, w, h) in crops]
        np.save(out / f"full-{args.region}-{t:.4f}.npy", crop_join(parts).astype(np.float32))
        from PIL import Image
        Image.fromarray((rgb[::8, ::8] >> 8).astype(np.uint8)).save(out / f"full-{t:.4f}-preview.png")
        (out / f"full-{t:.4f}.json").write_text(json.dumps({"meta": meta, "wall_s": wall}, indent=1))
        r.close()
        print("full", wall, meta["temporal_samples"], meta["timing"])
        return
    s = CropSampler()
    began = clock.perf_counter()
    img, info = s.production(t, crops)
    wall = clock.perf_counter() - began
    crop = crop_join(img)
    ref = np.load(out / f"full-{args.region}-{t:.4f}.npy")
    d = crop - ref
    y = T.luminance(ref)
    res = {"t": t, "region": args.region, "info": info, "wall_s": wall, "timing": s.timing,
           "max_abs": float(np.abs(d).max()), "max_rel": float((np.abs(T.luminance(d)) / np.maximum(y, 1e-6)).max()),
           "identical_fraction": float((np.abs(d) == 0).all(-1).mean()), "ref_mean_y": float(y.mean())}
    (out / f"crop-{args.region}-{t:.4f}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    s.close()


# ------------------------------------------------------------------------------------------------ windows
PX_PER_DEG = W / 360.0
FLOOR = 0.0028      # scene luminance shown at display-linear 0.0015 by I6 (13/255 near-black guidance): relative-error guard
MASK_BITS = ("disk", "direct_disk", "higher_order_disk", "stars", "diffuse_sky", "near_black", "shadow_boundary")


def shadow_degrees(radius):
    """Angular radius of the shadow from the black hole's direction for the infalling observer (ring_view.glsl)."""
    import math
    s = (3.0 - radius) * math.sqrt((radius + 6.0) / radius ** 3)
    k2, v = 27.0 / radius ** 2, math.sqrt(2.0 / radius)
    return 180.0 - math.degrees(math.acos(max(-1.0, min(1.0, (s - k2 * v) / (1.0 + k2 * v * v)))))


def ring_crops(radius, size=512):
    """Two crops centred on the critical curve, left and right of the black hole along the horizon line."""
    a = shadow_degrees(radius) * PX_PER_DEG
    y = H // 2 - size // 2
    return [(int(round(W / 2 - a - size / 2)) // 2 * 2, y, size, size), (int(round(W / 2 + a - size / 2)) // 2 * 2, y, size, size)]


def window_plan():
    """Reference windows: (first frame, frames, regions). Frames are film frame indices at 60 FPS (t = index / 60)."""
    return {
        "distant": (358, 5, ["centre"]),            # r 59.9
        "intermediate": (7522, 5, ["centre"]),      # r 30
        "cut-14rg": (10883, 5, ["centre"]),         # r 14
        "close-disk": (12260, 5, ["centre", "seam"]),   # r 8
        "ramp-4to8": (12934, 5, ["ring"]),          # the schedule's 4 -> 8 step at frame 12936 (r 5.4)
        "strong-4.9": (13082, 5, ["ring"]),
        "photon-sphere": (13680, 5, ["ring", "seam", "zenith", "nadir"]),   # r 3.1
        "horizon": (14398, 5, ["ring"]),            # frames 14398..14402 straddle r = 2 at frame 14400
        "late-1.75": (15246, 5, ["ring"]),
        "interior-1.0": (17419, 5, ["ring", "seam"]),
        "end": (17995, 5, ["ring", "seam"]),        # the film's last frames (17999 is the last)
    }


def crops_for(region, radius):
    return ring_crops(radius) if region == "ring" else region_crops(region)


def windows(args):
    plan = window_plan()
    names = [args.window] if args.window else list(plan)
    for name in names:
        first, count, regions = plan[name]
        run_window(name, first, count, regions, n=args.grid)


def run_window(name, first, count, regions, n=T.GRID):
    out = OUT / "windows" / name
    out.mkdir(parents=True, exist_ok=True)
    s = CropSampler()
    cfg = s.cfg
    duration = cfg.shutter_degrees / 360.0 / cfg.fps
    began_all = clock.perf_counter()
    record = {"window": name, "frames": [], "grid": n, "shutter_degrees": cfg.shutter_degrees, "fps": cfg.fps,
              "digest_production": config().digest(), "renderer": s.r.renderer, "floor": FLOOR}
    middle = first + count // 2
    for index in range(first, first + count):
        t = index / FPS
        state = s.r.state(t, s.shot)
        # one crop layout for the whole window (the middle frame's), so frame-to-frame differences compare the same pixels
        layout = {reg: crops_for(reg, s.r.state(middle / FPS, s.shot)["observer_radius"]) for reg in regions}
        flat = [c for reg in regions for c in layout[reg]]
        spans = []
        k = 0
        for reg in regions:
            spans.append((reg, k, k + len(layout[reg])))
            k += len(layout[reg])
        def joined(imgs):
            return {reg: np.concatenate(imgs[a:b], axis=1) for reg, a, b in spans}
        frame = {"index": index, "t": t, "state": state, "crops": {reg: layout[reg] for reg in regions}}
        # production
        timing0 = dict(s.timing)
        began = clock.perf_counter()
        prod, info = s.production(t, flat)
        frame["production"] = info
        frame["production_wall_s"] = clock.perf_counter() - began
        # dyadic grid of instantaneous crops
        acc = T.RuleAccumulator(n)
        times, _ = s.r.exposure_times(t, s.shot)
        centre = 0.5 * (times[0] + times[-1])
        grid = T.grid_times(centre, duration, n)
        frame["grid_times"] = [float(grid[0]), float(grid[-1])]
        accs = None
        began = clock.perf_counter()
        for j in acc.needed():
            imgs = s.instant(float(grid[j]), flat)
            img = joined(imgs)
            if accs is None:
                accs = {reg: T.RuleAccumulator(n) for reg in regions}
            for reg in regions:
                accs[reg].add(j, img[reg])
        frame["grid_wall_s"] = clock.perf_counter() - began
        # components and classification at the frame centre (region masks)
        comps = {}
        for view in ("order-1", "order-2", "order-3", "order-4", "order-5+", "stars", "diffuse"):
            comps[view] = joined(s.instant(centre, flat, view=view))
        fate = joined(s.instant(centre, flat, view="classification", spatial=1))
        s.set_state(centre, view="normal")
        # spatial reference (4 x 4) at the frame centre
        spatial4 = joined(s.instant(centre, flat, spatial=4))
        joint = None
        if index == middle:
            jt = T.midpoint_fractions(16)
            acc16 = None
            for f in jt:
                imgs = joined(s.instant(float(centre + (f - 0.5) * duration), flat, spatial=4))
                acc16 = imgs if acc16 is None else {r_: acc16[r_] + imgs[r_] for r_ in regions}
            joint = {r_: acc16[r_] / 16.0 for r_ in regions}
        frame["timing_delta"] = {k_: s.timing[k_] - timing0[k_] for k_ in s.timing}
        frame["regions"] = {}
        pj = joined(prod)
        for reg in regions:
            a = accs[reg]
            ref = a.result("mid64") if n >= 128 else a.result(f"mid{n // 2}")
            higher = comps["order-2"][reg] + comps["order-3"][reg] + comps["order-4"][reg] + comps["order-5+"][reg]
            total_c = comps["order-1"][reg] + higher + comps["stars"][reg] + comps["diffuse"][reg]
            captured = (fate[reg][..., 0] > 0.5) & (fate[reg][..., 1] < 0.5) & (fate[reg][..., 2] < 0.5)
            masks = T.region_masks(T.Components(total=a.result("mid1"), order1=comps["order-1"][reg], higher=higher,
                                                stars=comps["stars"][reg], diffuse=comps["diffuse"][reg]), FLOOR, captured)
            row = {"component_sum_check": float(np.abs(total_c - a.result("mid1")).max() / max(np.abs(a.result("mid1")).max(), 1e-30)),
                   "rules": {}, "masks": {k_: int(v.sum()) for k_, v in masks.items()}}
            for rule in a.rules:
                if rule != "mid64":
                    row["rules"][rule] = T.residual(a.result(rule), ref, masks, FLOOR)
            prod_n = info and len(info["times"])
            row["production"] = T.residual(pj[reg], ref, masks, FLOOR)
            if f"mid{prod_n}" in a.rules:
                row["field_reuse"] = T.residual(pj[reg], a.result(f"mid{prod_n}"), masks, FLOOR)
            row["spatial_2x2_vs_4x4_at_centre"] = T.residual(a.result("mid1"), spatial4[reg], masks, FLOOR)
            if joint is not None:
                row["production_vs_joint"] = T.residual(pj[reg], joint[reg], masks, FLOOR)
                row["reference_vs_joint"] = T.residual(ref, joint[reg], masks, FLOOR)
                np.save(out / f"{index}-{reg}-joint.npy", joint[reg].astype(np.float32))
                np.save(out / f"{index}-{reg}-mid1.npy", a.result("mid1").astype(np.float32))
                if "mid16" in a.rules:
                    np.save(out / f"{index}-{reg}-mid16.npy", a.result("mid16").astype(np.float32))
                for view in ("order-1", "stars", "diffuse"):
                    np.save(out / f"{index}-{reg}-{view}.npy", comps[view][reg].astype(np.float32))
                np.save(out / f"{index}-{reg}-higher.npy", higher.astype(np.float32))
            frame["regions"][reg] = row
            np.save(out / f"{index}-{reg}-ref.npy", ref.astype(np.float32))
            np.save(out / f"{index}-{reg}-prod.npy", pj[reg].astype(np.float32))
            np.save(out / f"{index}-{reg}-mid4.npy", a.result("mid4").astype(np.float32))
            bits = np.zeros(masks["all"].shape, np.uint8)
            for b, key in enumerate(MASK_BITS):
                if key in masks:
                    bits |= (masks[key].astype(np.uint8) << b)
            np.save(out / f"{index}-{reg}-masks.npy", bits)
        record["frames"].append(frame)
        print(name, index, f"r={state['observer_radius']:.4f}", f"grid {frame['grid_wall_s']:.1f}s", flush=True)
        for reg in regions:
            pr = frame["regions"][reg]["production"]["all"]["rel_luminance"]
            print("   ", reg, "prod rel p99", f"{pr['p99']:.2e}", "max", f"{pr['max']:.2e}",
                  "mid4 p99", f"{frame['regions'][reg]['rules']['mid4']['all']['rel_luminance']['p99']:.2e}",
                  "mid32", f"{frame['regions'][reg]['rules']['mid32']['all']['rel_luminance']['p99']:.2e}" if 'mid32' in frame['regions'][reg]['rules'] else "",
                  "simpson", f"{frame['regions'][reg]['rules'][f'simpson{n}']['all']['rel_luminance']['p99']:.2e}", flush=True)
        (out / "window.json").write_text(json.dumps(record, indent=1))
    record["wall_s"] = clock.perf_counter() - began_all
    record["timing"] = s.timing
    (out / "window.json").write_text(json.dumps(record, indent=1))
    s.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("study")
    ap.add_argument("--t", type=float, default=125.4)
    ap.add_argument("--region", default="centre")
    ap.add_argument("--part", default="crop")
    ap.add_argument("--window", default=None)
    ap.add_argument("--grid", type=int, default=T.GRID)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    globals()[args.study](args)


if __name__ == "__main__":
    main()
