"""SCIENCE-01/02: consecutive 60 fps film frames, whole sphere at 2048 x 1024, every layer made anew for every frame (RTX 3050).

render CLIP METHOD[,METHOD..]   stored frames of the film; linear RGB (float16) with a manifest, one file per method, in motion/<clip>/
measure CLIP..                  (CPU + display pass) per frame: edge-inclusive absolute linear error and displayed 8-bit codes (presentation B, with
                                the full surroundings for glare and that frame's own sky); contrast error on steady pixels with that frame's own
                                ring-mean image; the same inside the second image; temporal differences, bias, RMS of the time mean, worst frames
film CLIP..                     clips and stills: normal brightness above, |difference from the first column| x 4 below
CLIPS: transition (through the 4-8-16 sampling changes to both sides of the 5 r_g hold), horizon, end (to the last frame), switch (second map
switched on at 60 r_g). production: shutter, 2 x 2, boundary pass; point: one shutter time, for dense references.
Run: python tools/science02_motion.py render end reference-double,pivot,later"""
import json
import subprocess
import sys
import time

import numpy as np

import science02_store as store
from journey04_state import L, sha
from science01_delay import OUT
from science01_methods import PLAIN, Bench, one, rungs_for, spans, STEP

PATH = OUT / "motion"
W = 2048
CLIPS = {"transition": (19806, 19944, "production"), "horizon": (24950, 25000, "point"), "end": (26946, 27000, "point"), "switch": (8318, 8348, "production")}
POINT = ("flat", "sky")                  # one shutter time in every clip: the sky and the ring-mean disk move by under 0.2 M / 1/120 s
WINDOWS = ((19813, 19814), (19873, 19874), (24975, 24976), (26998, 26999))      # production sampling, dense references: both sampling changes, the horizon, the end
VIEW = {"transition": (0, 0, 110), "horizon": (50, -25, 90), "end": (70, -15, 90), "switch": (0, 0, 40)}


def manifest(clip, method):
    """What the file must be: the store's identity of its first frame, the frame list and the method's rule for every frame."""
    a, b, sampling = CLIPS[clip]
    sampling = "point" if method in POINT else sampling
    mode = PLAIN.get(method, "" if method == "sky" else "pivot")
    ident = store.identity(f"frame-{a}", method, {"frames": [a, b], "rule": method, "step": STEP.get(method)}, mode, W, sampling)
    ident["motion_source_16"] = sha(np.frombuffer((store.TOOLS / "science02_motion.py").read_bytes().split(b"# ---- analysis")[0], np.uint8))[:16]
    return ident


def render(clip, methods):
    from cosmic_engine import disk_delay as DD
    a, b, sampling = CLIPS[clip]
    folder = PATH / clip
    folder.mkdir(parents=True, exist_ok=True)
    groups = {}
    for m in methods.split(","):
        groups.setdefault((PLAIN.get(m, "" if m == "sky" else "pivot"), "point" if m in POINT else sampling), []).append(m)
    for (mode, sampling), names in groups.items():
        names = [m for m in names if not stored(clip, m)]
        if not names:
            continue
        bench = Bench(W, mode=mode, sampling=sampling)
        files = {m: np.lib.format.open_memmap(folder / f"{m}.partial.npy", mode="w+", dtype=np.float16, shape=(b - a, W // 2, W, 3)) for m in names}
        hashes, log, began = {m: [] for m in names}, [], time.perf_counter()
        try:
            # one ladder for the clip: absolute lookbacks from the widest span of its ends, so a rung never jumps between frames
            radii = [store.event(k / 60, bench.s.cfg)["radius"] for k in (a, (a + b) // 2, b - 1)]
            for k in range(a, b):
                t = k / 60
                for m in names:
                    if m == "sky":
                        bench.r.view.sky.gain = bench.gain
                        full = bench.linear(t)
                        bench.r.view.sky.gain = 0.0
                        y = full - bench.linear(t)
                    elif m in PLAIN:
                        y = bench.linear(t)
                    elif m == "flat":
                        with bench.flat():
                            y = bench.one(t, DD.pivot(store.event(t, bench.s.cfg)["radius"]))
                    else:
                        s = np.stack([spans(r) for r in radii])
                        y = bench.ladder(t, rungs_for(np.stack([s[..., 0].min(0), s[..., 1].max(0)], -1), STEP[m]))
                    y = y.astype(np.float16)
                    files[m][k - a] = y
                    hashes[m].append(sha(y))
                times, shift = bench.r.exposure_times(t, bench.shot)
                st = bench.r.state(t)
                log.append({"frame": k, "t": t, "radius": st["observer_radius"], "T_obs": st["proper_time"], "temporal_samples": len(times), "shift_s": shift, "boundary_samples": bench.s.cfg.boundary_total, "second_map": bool(bench.base and bench.base.later_held is not None)})
                if (k - a) % 10 == 0:
                    print(clip, names, k, round(time.perf_counter() - began), "s", flush=True)
        finally:
            bench.close()
        for m in names:
            files[m].flush()
            files.pop(m)
            (folder / f"{m}.partial.npy").replace(folder / f"{m}.npy")
            (folder / f"{m}.json").write_bytes(json.dumps({**manifest(clip, m), "frames_sha256": hashes[m], "states": log, "seconds": time.perf_counter() - began}).encode())


def stored(clip, method):
    p = PATH / clip / f"{method}.json"
    if not p.exists():
        return False
    d, want = json.loads(p.read_text()), manifest(clip, method)
    bad = [k for k in want if d.get(k) != want[k]]
    if bad:
        raise RuntimeError(f"{clip}/{method} was made for another {', '.join(bad)}: move it away to render again")
    return True


def load(clip, method):
    if not stored(clip, method):
        raise FileNotFoundError(f"{clip}/{method}")
    d = json.loads((PATH / clip / f"{method}.json").read_text())
    a = np.load(PATH / clip / f"{method}.npy", mmap_mode="r")
    for k in (0, len(a) // 2, len(a) - 1):
        if sha(np.asarray(a[k])) != d["frames_sha256"][k]:
            raise RuntimeError(f"{clip}/{method}: frame {k} differs from its manifest")
    return a, d


# ---- analysis (not part of what decides pixel values)
def steady(flat, reach=8):
    """Disk pixels away from edges: the ring-mean image varies by less than 2 x within `reach` pixels."""
    def window(a, f):
        for axis in (0, 1):
            a = f.reduce([np.roll(a, k, axis) for k in range(-reach, reach + 1)])
        return a
    on = (flat > 1e-3 * np.percentile(flat[flat > 0], 99.9)) & (window(flat, np.maximum) < 2 * np.maximum(window(flat, np.minimum), 1e-30))
    on[:reach] = on[-reach:] = False
    return on


def grader():
    from dataclasses import replace

    from journey03_present import BASE, CANDIDATES
    from cosmic_engine.cinema import PostProcessor
    ev, pp = CANDIDATES["B"][1], PostProcessor(BASE, buffer="f4")

    def show(linear, radius):
        pp.load(linear)
        pp.set(replace(BASE, exposure_ev=ev(radius)))
        return pp.show()
    return pp, show


def measure(*clips):
    from science01_compare import classes, geometry, merge, solid_angle
    sr = solid_angle()
    pp, show = grader()
    try:
        for clip in clips:
            have = [m for m in ("reference-double", "reference", "pivot", "later", "later-full", "global") if (PATH / clip / f"{m}.json").exists()]
            base = have[0]
            data = {m: load(clip, m) for m in have}
            sky, flat = load(clip, "sky")[0], load(clip, "flat")[0]
            states = data[base][1]["states"]
            n = len(states)
            mid = states[n // 2]["frame"]
            second = classes(*geometry(f"frame-{mid}"))[0] == 2                   # pure second image at the middle frame
            flats = [np.asarray(flat[k], np.float64) @ L for k in range(n)]
            calm = np.logical_and.reduce([steady(f) for f in (flats[0], flats[n // 2], flats[-1])])
            disk = flats[n // 2] > 1e-6 * flats[n // 2].max()
            rows, series, codes = {}, {}, {}
            near = np.logical_and.reduce([steady(f, 2) for f in (flats[0], flats[n // 2], flats[-1])])      # the second image is a narrow band: 2 pixels
            regions = {"disk": calm, "second image": near & second}
            for m in have:
                series[m] = {g: np.stack([(np.asarray(data[m][0][k], np.float64) @ L)[q] / flats[k][q] for k in range(n)]) for g, q in regions.items()}
            for k in range(n):
                s = np.asarray(sky[k], np.float32)
                codes[k] = {m: show(np.asarray(data[m][0][k], np.float32) + s, states[k]["radius"]).astype(np.float32) @ L for m in have}
            for m in have[1:]:
                frames = []
                for k in range(n):
                    a, r = (np.asarray(data[x][0][k], np.float64) @ L for x in (m, base))
                    e, on = np.abs(codes[k][m] - codes[k][base]), flats[k] > 1e-6 * flats[k].max()
                    frames.append({"linear_rms_over_mean_disk": float(np.sqrt(((a - r) ** 2 * sr).sum() / sr[on].sum()) / ((r * sr)[on].sum() / sr[on].sum())), "flux_ratio": float((a * sr).sum() / (r * sr).sum()),
                                   "code_rms_disk": float(np.sqrt((e[on] ** 2 * sr[on]).sum() / sr[on].sum())), "code_rms_second_image": float(np.sqrt((e[second] ** 2 * sr[second]).sum() / sr[second].sum())) if second.any() else None,
                                   "code_max": float(e.max()), "share_above_10": float(sr[on & (e > 10)].sum() / sr[on].sum())})
                row = {"per_frame_mean": {q: float(np.mean([f[q] for f in frames])) for q in frames[0] if frames[0][q] is not None}, "worst_frame": {q: max(((f[q], states[k]["frame"]) for k, f in enumerate(frames)))for q in ("code_rms_disk", "code_max", "linear_rms_over_mean_disk")}, "steady": {}}
                for g in regions:
                    ref, c = series[base][g], series[m][g]
                    if ref.shape[1] < 50:
                        continue
                    sd, e = ref.std(), c - ref
                    rms = lambda q: float(np.sqrt((q ** 2).mean()) / sd)
                    row["steady"][g] = {"pixels": int(ref.shape[1]), "share_of_region": float(regions[g].sum() / max((disk if g == "disk" else disk & second).sum(), 1)), "rms": rms(e), "per_frame_min_max": [float(f(np.sqrt((e ** 2).mean(1))) / sd) for f in (min, max)],
                                        "signed_bias": float(e.mean()), "rms_of_time_mean": rms(e.mean(0)), "first_difference": rms(np.diff(e, axis=0)), "second_difference": rms(np.diff(e, 2, axis=0)), "reference_first_second": [rms(np.diff(ref, axis=0)), rms(np.diff(ref, 2, axis=0))],
                                        "max_second_difference": float(np.abs(np.diff(e, 2, axis=0)).max() / sd), "reference_max_second": float(np.abs(np.diff(ref, 2, axis=0)).max() / sd), "frame_difference_correlation": float(np.corrcoef(np.diff(ref, axis=0).ravel(), np.diff(c, axis=0).ravel())[0, 1])}
                # frame-to-frame change of the method's own displayed picture: a switch or a sampling change must not stand out
                own = [float(np.sqrt(((codes[k + 1][m] - codes[k][m]) ** 2 * sr).sum() / sr.sum())) for k in range(n - 1)]
                row["own_display_change"] = {"median": float(np.median(own)), "max": max(own), "max_between_frames": states[int(np.argmax(own))]["frame"], "series": own}
                row["frames"] = frames
                rows[m] = row
                print(clip, m, "against", base, {k: round(v, 4) for k, v in row["per_frame_mean"].items()}, "\n   ", {g: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in q.items()} for g, q in row["steady"].items()}, "\n    own change", {k: v for k, v in row["own_display_change"].items() if k != "series"}, flush=True)
            own = [float(np.sqrt(((codes[k + 1][base] - codes[k][base]) ** 2 * sr).sum() / sr.sum())) for k in range(n - 1)]
            changes = [(states[k]["frame"], states[k - 1]["temporal_samples"], states[k]["temporal_samples"]) for k in range(1, n) if states[k]["temporal_samples"] != states[k - 1]["temporal_samples"]]
            merge_at = {clip: {"against": base, "frames": [states[0]["frame"], states[-1]["frame"]], "radius": [states[0]["radius"], states[-1]["radius"]], "T_obs_span_M": states[-1]["T_obs"] - states[0]["T_obs"], "sampling_changes": changes, "crosses_5_at": next((q["frame"] for q in states if q["radius"] < 5), None) if states[0]["radius"] > 5 else None,
                               "reference_own_display_change": {"median": float(np.median(own)), "max": max(own), "series": own}, "methods": rows}}
            path = OUT / "compare/motion.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(json.dumps({**(json.loads(path.read_text()) if path.exists() else {}), **merge_at}, indent=1).encode())
    finally:
        pp.close()


def windows():
    """Production shutter, spatial and boundary sampling on pairs of consecutive frames, against a ladder at 2 M of the same sampling."""
    from science01_compare import solid_angle, stats
    from science01_methods import images, load as image
    sr, out = solid_angle(), {}
    names = [f"frame-{k}" for w in WINDOWS for k in w]
    images(W, "production", "pivot,later,reference-double", *names)
    images(W, "point", "flat,sky,pivot,later,reference-double", *names)
    pp, show = grader()
    try:
        for pair in WINDOWS:
            row, change = {}, {}
            for k in pair:
                s = f"frame-{k}"
                flat, sky = image(s, "flat")["linear"].astype(np.float64) @ L, image(s, "sky")["linear"]
                on, R = flat > 1e-6 * flat.max(), store.event(k / 60, store.config_for(""))["radius"]
                for sampling in ("production", "point"):
                    im = {m: image(s, m, W, sampling)["linear"] for m in ("reference-double", "pivot", "later")}
                    c = {m: np.where(on, a.astype(np.float64) @ L / np.where(on, flat, 1), 0) for m, a in im.items()}
                    code = {m: show(a + sky, R).astype(np.float32) @ L for m, a in im.items()}
                    calm = steady(flat, 4)                                        # a production edge pixel over a point ring-mean image has no meaningful ratio
                    change[sampling, k], change["calm", k] = c, calm
                    for m in ("pivot", "later"):
                        e = np.abs(code[m] - code["reference-double"])
                        row.setdefault(f"{sampling} {m}", {})[str(k)] = {"radius": R, "contrast_light_weighted_steady": stats(c[m][calm], c["reference-double"][calm], (sr * flat)[calm])["rms_over_sd"], "steady_light_share": float((sr * flat)[calm].sum() / (sr * flat)[on].sum()), "code_rms_disk": float(np.sqrt((e[on] ** 2 * sr[on]).sum() / sr[on].sum())), "share_above_10": float(sr[on & (e > 10)].sum() / sr[on].sum()), "code_max": float(e.max())}
            for sampling in ("production", "point"):
                d = {m: change[sampling, pair[1]][m] - change[sampling, pair[0]][m] for m in ("reference-double", "pivot", "later")}
                q = change["calm", pair[0]] & change["calm", pair[1]]
                weight = (sr * flat)[q] / (sr * flat)[q].sum()
                rms = lambda e: float(np.sqrt((e[q] ** 2 * weight).sum()))
                first = change[sampling, pair[0]]["reference-double"]
                sd = rms(first - (first[q] * weight).sum())
                for m in ("pivot", "later"):
                    row[f"{sampling} {m}"].update(error_of_frame_difference_over_sd=rms(d[m] - d["reference-double"]) / sd, reference_frame_difference_over_sd=rms(d["reference-double"]) / sd)
            out["-".join(map(str, pair))] = row
            print(pair, *(f"\n    {q}: {v}" for q, v in row.items()), flush=True)
    finally:
        pp.close()
    (OUT / "compare/windows.json").write_bytes(json.dumps(out, indent=1).encode())


def film(*clips):
    from PIL import Image, ImageDraw

    from cosmic_engine.cinema import view
    pp, show = grader()
    try:
        for clip in clips:
            cols = [m for m in ("reference-double", "later", "pivot", "global") if (PATH / clip / f"{m}.json").exists()]
            data = {m: load(clip, m) for m in cols}
            sky, states, size = load(clip, "sky")[0], data[cols[0]][1]["states"], 480
            out = OUT / f"compare/{clip}.mp4"
            f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{len(cols) * size}x{2 * size}", "-r", "60", "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
            for k, st in enumerate(states):
                yaw, pitch, fov = VIEW[clip]
                pics = [view(show(np.asarray(data[m][0][k], np.float32) + np.asarray(sky[k], np.float32), st["radius"]), yaw, pitch, fov=fov, size=size) for m in cols]
                low = [np.zeros_like(pics[0])] + [np.clip(4 * np.abs(q.astype(int) - pics[0]), 0, 255).astype(np.uint8) for q in pics[1:]]
                im = Image.fromarray(np.concatenate([np.concatenate(pics, 1), np.concatenate(low, 1)], 0))
                dr = ImageDraw.Draw(im)
                for i, m in enumerate(cols):
                    dr.text((i * size + 8, 6), m + (f"   frame {st['frame']}  r {st['radius']:.3f}  {st['temporal_samples']} samples" if i == 0 else ""), fill=(255, 255, 0))
                    dr.text((i * size + 8, size + 6), "" if i == 0 else f"|difference from {cols[0]}| x 4", fill=(255, 255, 0))
                if k == len(states) // 2:
                    im.save(OUT / f"compare/{clip}-still.png")
                f.stdin.write(np.asarray(im).tobytes())
            f.stdin.close()
            assert f.wait() == 0
            print(clip, "ok", flush=True)
    finally:
        pp.close()


if __name__ == "__main__":
    {"render": render, "measure": measure, "film": film, "windows": windows}[sys.argv[1]](*sys.argv[2:])
