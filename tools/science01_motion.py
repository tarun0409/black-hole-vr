"""SCIENCE-01/01: consecutive 60 fps film frames at native 8K density, patches of the panorama, for every emission-time method (RTX 3050).

render PLACE [FRAMES H]   the film's stored frames from the place's radius; pivot, phase and reference through one renderer, the global slice
                          through I8-DEV itself; linear RGB patches (float16) to motion/<place>.npz
measure PLACE..           (CPU) e_k = (method - reference) / ring-mean image per frame: rms, outliers, first and second differences beside the
                          reference's own, temporal bias, the motion of the pattern
film PLACE..              (RTX 3050) the patches graded with presentation B's exposure and curve, without glare (a patch has no surroundings): clip of
                          reference | pivot | phase | global above residuals x 4, and a still
PLACE: 60rg (the whole inner disk, features turning visibly), 5rg-second (the second image over the shadow), 2rg-side (horizon, looking right)
Run: python tools/science01_motion.py render 60rg"""
import json
import subprocess
import sys
import time

import numpy as np

from journey04_state import L
from science01_delay import OUT, directions, trace, visible
from science01_methods import Bench, global_slice, rungs_for, spans

PATH = OUT / "motion"
W = 7680
PLACES = {"60rg": ("60rg", 60.0, (0.0, 0.0)), "5rg-second": ("5rg", 5.0, None), "2rg-side": ("2rg", 2.0, None)}
SIZE = (640, 480)
METHODS = ("reference", "pivot", "phase", "global")


def patch(place):
    """Top-left corner: centred on the stated direction, or on the tile with most second-order light of the inner disk."""
    _, r0, at = PLACES[place]
    w, h = SIZE
    if at is None:
        from science01_survey import luminance_of
        cw, ch = 384, 192                                         # a 20-pixel grid
        d, _ = directions(cw, ch)
        order, v = visible(trace(r0, d, kmax=2, step=0.02))
        on = (order == 1) & (v["rho"] < 17)
        y = np.zeros(len(order))
        y[on] = luminance_of(v["rho"][on], v["g"][on]) ** 0.5     # root: spread rather than the single brightest streak
        y = y.reshape(ch, cw)
        x0s = range(0 if place != "2rg-side" else cw // 2, cw - w // 20)      # the side view: the right half
        best = max(((y[b:b + h // 20, a:a + w // 20].sum(), a, b) for a in x0s for b in range(0, ch - h // 20)))
        return best[1] * 20, best[2] * 20, w, h
    x, y = (at[0] / 360 + 0.5) * W, (0.5 - at[1] / 180) * W / 2
    return int(x - w / 2), int(y - h / 2), w, h


def render(place, frames="60", h="1"):
    PATH.mkdir(parents=True, exist_ok=True)
    state, r0, _ = PLACES[place]
    p, n, h = patch(place), int(frames), float(h)
    b = Bench(width=W, patch=p)
    keep = {m: [] for m in METHODS}
    began = time.perf_counter()
    try:
        first = int(np.ceil(b.s.at_radius(r0)["t"] * 60))
        times = [(first + k) / 60 for k in range(n)]
        span, rows = spans(state), []
        flat = b.flat(times[n // 2])
        for k, t in enumerate(times):
            st = b.r.state(t)
            for m in METHODS[:-1]:
                keep[m].append(b.method(m, t, span, h).astype(np.float16))
            rows.append({"t": t, "radius": st["observer_radius"], "T_obs": st["proper_time"], "pivots": b.pivots(t).tolist()})
            if k % 10 == 0:
                print(place, k, round(time.perf_counter() - began), "s", flush=True)
        print("rungs", [len(q) for q in rungs_for(span, h)])
    finally:
        b.close()
    x, y, w, hh = p
    s = global_slice({k: t for k, t in enumerate(times)}, width=W, patch=p, sky_once=True)
    keep["global"] = [s[k][0].astype(np.float16) for k in range(n)]
    np.savez(PATH / f"{place}.npz", **{m: np.stack(v) for m, v in keep.items()}, flat=flat, sky=s[0][1], info=json.dumps({"place": place, "patch": p, "width": W, "h": h, "rows": rows, "seconds": time.perf_counter() - began}))


def load(place):
    with np.load(PATH / f"{place}.npz") as d:
        return {k: d[k] for k in d.files if k != "info"}, json.loads(str(d["info"]))


def steady(flat, reach=8):
    """Disk pixels away from edges: the ring-mean image (held at the middle frame) varies by less than 2 x within `reach` pixels. The edges move by a
    few pixels during a clip, and there the ratio to a held ring-mean image measures the edge, not the material."""
    def window(a, f):
        for axis in (0, 1):
            a = f.reduce([np.roll(a, k, axis) for k in range(-reach, reach + 1)])
        return a
    on = (flat > 1e-3 * np.percentile(flat, 99.9)) & (window(flat, np.maximum) < 2 * np.maximum(window(flat, np.minimum), 1e-30))
    on[:reach] = on[-reach:] = on[:, :reach] = on[:, -reach:] = False
    return on


def measure(*places):
    out = {}
    for p in places or PLACES:
        d, info = load(p)
        flat = d["flat"].astype(np.float64) @ L
        disk, on = flat > 1e-3 * np.percentile(flat, 99.9), steady(flat)
        c = {m: (d[m].astype(np.float64) @ L)[:, on] / flat[on] for m in METHODS}
        ref = c["reference"]
        sd = ref.std()
        rms = lambda a: float(np.sqrt((a ** 2).mean()) / sd)
        row = {"patch": info["patch"], "frames": len(ref), "T_obs_span_M": info["rows"][-1]["T_obs"] - info["rows"][0]["T_obs"], "reference_sd": float(sd), "steady_pixels": int(on.sum()), "disk_pixels": int(disk.sum()),
               "reference_difference": {"first": rms(np.diff(ref, axis=0)), "second": rms(np.diff(ref, 2, axis=0)), "max_second": float(np.abs(np.diff(ref, 2, axis=0)).max() / sd)}, "methods": {}}
        for m in METHODS[1:]:
            e = c[m] - ref
            row["methods"][m] = {"rms_per_frame_min_max": [float(min(np.sqrt((q ** 2).mean()) for q in e) / sd), float(max(np.sqrt((q ** 2).mean()) for q in e) / sd)],
                                 "first_difference": rms(np.diff(e, axis=0)), "second_difference": rms(np.diff(e, 2, axis=0)), "own_first_difference": rms(np.diff(c[m], axis=0)),
                                 "time_mean_error_rms": rms(e.mean(0)), "spatial_mean_bias": float(e.mean()), "p999_abs": float(np.percentile(np.abs(e), 99.9) / sd), "max_second_difference": float(np.abs(np.diff(e, 2, axis=0)).max() / sd)}
        # the image's own motion includes the approach; the share that is material: correlation of the two difference fields
        a = np.diff(ref, axis=0).ravel()
        row["correlation_of_frame_differences_with_reference"] = {m: float(np.corrcoef(a, np.diff(c[m], axis=0).ravel())[0, 1]) for m in METHODS[1:]}
        out[p] = row
        print(p, json.dumps(row, indent=0), flush=True)
    (PATH / "measure.json").write_bytes(json.dumps(out, indent=1).encode())


def film(*places):
    from dataclasses import replace

    from PIL import Image, ImageDraw
    from journey03_present import BASE, CANDIDATES
    from cosmic_engine.cinema import PostProcessor
    ev = CANDIDATES["B"][1]
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for p in places or PLACES:
            d, info = load(p)
            w, h = info["patch"][2:]
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{4 * w}x{2 * h}", "-r", "60", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", str(PATH / f"{p}.mp4")]
            f = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            for k, r in enumerate(info["rows"]):
                pics = []
                for m in METHODS:
                    pp.load(d[m][k].astype(np.float32) + d["sky"])
                    pp.set(replace(BASE, exposure_ev=ev(r["radius"]), glare_scale=0.0))
                    pics.append(pp.show())
                low = [np.zeros_like(pics[0])] + [np.clip(4 * np.abs(q.astype(int) - pics[0]), 0, 255).astype(np.uint8) for q in pics[1:]]
                im = Image.fromarray(np.concatenate([np.concatenate(pics, 1), np.concatenate(low, 1)], 0))
                dr = ImageDraw.Draw(im)
                for i, t in enumerate(("time-ordered reference", "pivoted slices", "phase only", "global slice (I8)")):
                    dr.text((i * w + 8, 6), t, fill=(255, 255, 0))
                    dr.text((i * w + 8, h + 6), "" if i == 0 else "|difference| x 4", fill=(255, 255, 0))
                if k == len(info["rows"]) // 2:
                    im.save(PATH / f"{p}-still.png")
                f.stdin.write(np.asarray(im).tobytes())
            f.stdin.close()
            assert f.wait() == 0
            print(p, "ok", flush=True)
    finally:
        pp.close()


if __name__ == "__main__":
    {"render": render, "measure": measure, "film": film}[sys.argv[1]](*sys.argv[2:])
