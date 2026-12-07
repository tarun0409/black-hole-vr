"""RTX-only DISK-01/04 sustained-flow review. Run 'review' from the project root.

Every case runs five simulated minutes on the 30 Hz clock. Statistics come from the
raw R16F field. Images use iteration 03's fixed diagnostic display."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
from time import perf_counter

import moderngl
import numpy as np
from PIL import Image, ImageDraw

from flow03 import HZ, ROOT, check_device, pixels, sources, write_json
from flow04_stats import (EXTENT, INNER, OUT, OUTER, RADII, SEEDS, band_profile, comoving_correlation,
                          diagnostics, e_folding, fold_band, omega, pattern_speed, polar_sample,
                          prediction_errors, ring_sample)
from refinement import measure


# Each tuple specifies lifetime in local periods (0 = unlimited), curl velocity
# amplitude, relaxation source and bounded MacCormack limiter.
CASES = {
    "B": (0, 0, False, False),
    "F-short": (0.32, 0, False, False), "F": (0.64, 0, False, False), "F-long": (1.28, 0, False, False),
    "G-zero": (0, 0, False, False), "G-weak": (0, 0.03, False, False),
    "G": (0, 0.075, False, False), "G-strong": (0, 0.15, False, False),
    "H-source": (0, 0, True, False), "H-limiter": (0, 0, False, True),
    "H": (0, 0, True, True),
}
MAIN = ("B", "F", "G", "H")
DURATION = 300
SNAPSHOTS = (0, 3, 12, 30, 60, 120, 180, 240, 300)
PROFILE_RADII = (6.75, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5)
RING_SAMPLES = 2048
STATS_START = 12
LAGS = tuple(range(1, 121))
REPORTED_LAGS = (1, 2, 3, 5, 10, 20, 30, 60, 120)
SPEED_WINDOWS = ((12, 60), (60, 180), (180, 300))
# Matched short clips: 23 frames two ticks apart, as in iteration 03 (3.00-4.47 s).
CLIP_STARTS = (3, 60, 296)
CLIP_FRAMES, CLIP_SIDE = 23, 512
LONG_CLIP = (290, 300, 3, 384)  # start s, end s, tick stride, side
PATCH_EDGES = (6.3, 9.0, 12.5, 17.5)
PATCH_SECTORS = 16
SOURCE_PATTERN_SPEED = 0.42  # rigid rotation of H's source in evolution.frag
PROFILE_KEYS = ("mean", "variance", "angular_gradient", "radial_gradient")
NULL_PERIODS = (0.17, 0.205, 0.29, 0.33)  # ln r periods unrelated to F's 0.24 bands
PRIOR = ROOT / "renders/refinements/DISK-01/03"


def programs():
    vert, base, display = sources()
    prefix = base[:base.rindex("void main()")]
    return vert, prefix + Path(__file__).with_name("flow04").joinpath("evolution.frag").read_text(), display


def identity():
    h = sha256()
    for code in programs():
        h.update(code.encode())
    for name in ("flow04.py", "flow04_stats.py", "flow03.py", "refinement.py"):
        h.update(Path(__file__).with_name(name).read_bytes())
    return h.hexdigest()


class Field:
    def __init__(self, ctx, case, n, seed):
        self.ctx, self.case, self.n = ctx, case, n
        lifetime, self.strength, self.source, self.limiter = CASES[case]
        self.analytic = case == "B" or case.startswith("F")
        vert, field, display = programs()
        self.program = ctx.program(vertex_shader=vert, fragment_shader=field)
        self.show = ctx.program(vertex_shader=vert, fragment_shader=display)
        self.quad = ctx.vertex_array(self.program, [])
        self.screen_quad = ctx.vertex_array(self.show, [])
        self.show["radii"].value = self.program["radii"].value = (INNER, OUTER)
        self.show["falloff"].value = 0.35
        self.show["sample_field"].value = True
        rng = random.Random(seed)
        self.program["key"].value = tuple(rng.uniform(-30, 30) for _ in range(3))
        self.program["strength"].value = self.strength
        self.program["lifetime_orbits"].value = lifetime
        self.program["predicted"].value = 1
        self.program["replenish"].value = self.source
        self.dummy = ctx.texture((1, 1), 1, data=b"\0")
        self.states, self.fbos = [], []
        for _ in range(1 if self.analytic else 2+int(self.limiter)):
            tex = ctx.texture((n, n), 1, dtype="f2")
            tex.repeat_x = tex.repeat_y = False
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            self.states.append(tex)
            self.fbos.append(ctx.framebuffer([tex]))
        self.reset()

    def draw_pass(self, target, op, tick, old=None, prediction=None):
        (old or self.dummy).use(0)
        (prediction or self.dummy).use(1)
        target.use()
        self.program["side"].value = target.size[0]
        self.program["operation"].value = op
        self.program["step_size"].value = 1/HZ
        self.program["field_time"].value = tick/HZ
        self.quad.render(vertices=3)

    def reset(self):
        self.front, self.tick = 0, 0
        self.draw_pass(self.fbos[0], int(self.case.startswith("F")), 0)

    def seek(self, tick):
        if self.analytic:
            self.draw_pass(self.fbos[0], int(self.case.startswith("F")), tick)
        else:
            if tick < self.tick:
                self.reset()
            for frame in range(self.tick+1, tick+1):
                old = self.states[self.front]
                self.front = 1-self.front
                target = self.fbos[self.front]
                if self.limiter:
                    self.draw_pass(self.fbos[2], 3, frame, old)
                    self.draw_pass(target, 4, frame, old, self.states[2])
                else:
                    self.draw_pass(target, 2, frame, old)
        self.tick = tick

    def raw16(self):
        return np.frombuffer(self.states[self.front].read(), np.float16).reshape(self.n, self.n)

    def display(self, target, channel):
        target.use()
        self.states[self.front].use(0)
        self.show["output_size"].value = target.size
        self.show["channel"].value = channel
        self.screen_quad.render(vertices=3)


def velocity(field, directory, tick, image=False):
    n = 72
    tex = field.ctx.texture((n, n), 4, dtype="f4")
    target = field.ctx.framebuffer([tex])
    field.draw_pass(target, 6, tick)
    v = np.frombuffer(tex.read(), np.float32).reshape(n, n, 4)[::-1]
    y, x = np.indices((n, n))
    radii = np.hypot(x+0.5-n/2, y+0.5-n/2)*EXTENT/n
    ratio = np.linalg.norm(v[:, :, 2:], axis=2)/np.maximum(np.linalg.norm(v[:, :, :2]-v[:, :, 2:], axis=2), 1e-10)
    if image:
        canvas = Image.new("RGB", (432, 432))
        draw = ImageDraw.Draw(canvas)
        for j in range(0, n, 2):
            for i in range(0, n, 2):
                if INNER < radii[j, i] < OUTER:
                    vx, vy = v[j, i, :2]
                    shade = int(255*min(1, ratio[j, i]/0.12))
                    draw.line((6*i, 6*j, 6*i+vx, 6*j-vy), fill=(shade, 210-shade//2, 250))
                    draw.point((6*i+vx, 6*j-vy), fill="white")
        canvas.save(directory/"velocity.png")
    target.release()
    tex.release()
    return {str(r): {"rms": float(np.sqrt(np.mean(ratio[abs(radii-r) < 1]**2))),
                     "max": float(ratio[abs(radii-r) < 1].max())} for r in RADII}


def pixel_radii(n, step=1):
    centers = (np.arange(0, n, step)+0.5)/n - 0.5
    return np.hypot(centers[None, :], centers[:, None])*EXTENT


def patch_labels(n, step):
    """Fixed polar patches (radial band x sector) on the subsampled raw grid."""
    centers = (np.arange(0, n, step)+0.5)/n - 0.5
    x, y = centers[None, :]*EXTENT, centers[:, None]*EXTENT
    r, theta = np.hypot(x, y), np.arctan2(y, x) % (2*np.pi)
    band = np.digitize(r, PATCH_EDGES) - 1
    sector = np.minimum((theta/(2*np.pi)*PATCH_SECTORS).astype(int), PATCH_SECTORS-1)
    return np.where((band >= 0) & (band < len(PATCH_EDGES)-1), band*PATCH_SECTORS+sector, -1)


def capture(args, directory):
    started = perf_counter()
    ctx = moderngl.create_standalone_context(require=330)
    check_device(ctx)
    n, case, seed = args.size, args.case, args.seed
    directory.mkdir(parents=True, exist_ok=True)
    field = Field(ctx, case, n, seed)
    full = ctx.simple_framebuffer((n, n), components=4)
    small = ctx.simple_framebuffer((320, 320), components=4)
    clip_target = ctx.simple_framebuffer((CLIP_SIDE, CLIP_SIDE), components=4)
    long_target = ctx.simple_framebuffer((LONG_CLIP[3],)*2, components=4)
    reference = n == 2048 and seed == 42
    keep_stills = reference and case in MAIN
    data = {"implementation": identity(), "renderer": ctx.info["GL_RENDERER"], "version": ctx.info["GL_VERSION"],
            "case": case, "seed": seed, "n": n, "dt": 1/HZ, "duration_s": DURATION,
            "parameters": dict(zip(("lifetime_local_periods", "curl_amplitude", "relaxation_source",
                                    "bounded_maccormack"), CASES[case], strict=True)),
            "snapshots": [], "series": [], "state_bytes": 2*n*n*len(field.states),
            "profile_radii_rg": PROFILE_RADII, "ring_samples": RING_SAMPLES}
    timings = {"initial": measure(field, field.reset, full, 12)}

    step = max(1, n//512)
    sub_radius = pixel_radii(n, step)
    sub_interior = (sub_radius > 6.3) & (sub_radius < 17.5)
    full_radius = pixel_radii(n)
    grad_mask = ((full_radius > 6.3) & (full_radius < 17.5))[:-1, :-1]
    del full_radius
    labels = patch_labels(n, step)
    valid_labels = labels >= 0
    patch_count = np.bincount(labels[valid_labels], minlength=(len(PATCH_EDGES)-1)*PATCH_SECTORS)
    patch_history, rings, profile_sum = [], [], {}

    clip_ticks = {}
    if reference:
        for start in CLIP_STARTS:
            for k in range(CLIP_FRAMES):
                clip_ticks.setdefault(start*HZ+2*k, []).append(start)
    long_ticks = set(range(LONG_CLIP[0]*HZ, LONG_CLIP[1]*HZ+1, LONG_CLIP[2])) if keep_stills else set()
    events = sorted(set(range(0, DURATION*HZ+1, HZ)) | set(clip_ticks) | long_ticks)
    clips = {start: [] for start in CLIP_STARTS} if reference else {}
    long_frames = []
    replay_hash = None

    for tick in events:
        field.seek(tick)
        for start in clip_ticks.get(tick, ()):
            field.display(clip_target, 0)
            clips[start].append(pixels(clip_target).convert("L"))
        if tick in long_ticks:
            field.display(long_target, 0)
            long_frames.append(pixels(long_target).convert("L"))
        if tick % HZ:
            continue
        t = tick//HZ
        raw16 = field.raw16()
        raw = raw16.astype(np.float32)
        if not np.isfinite(raw).all():
            raise ValueError(f"Nonfinite tracer at {t} s")
        sub = raw[::step, ::step]
        values = sub[sub_interior]
        gx = raw[:-1, 1:] - raw[:-1, :-1]
        gy = raw[1:, :-1] - raw[:-1, :-1]
        grad = float(np.sqrt(np.mean((gx*gx+gy*gy)[grad_mask])))
        del gx, gy
        data["series"].append(dict(t=t, mean=float(values.mean()), sd=float(values.std()),
                                   gradient_rms_per_texel=grad, gradient_rms_per_rg=grad*n/EXTENT))
        sums = np.bincount(labels[valid_labels], sub[valid_labels], minlength=patch_count.size)
        squares = np.bincount(labels[valid_labels], sub[valid_labels]**2, minlength=patch_count.size)
        patch_history.append(np.sqrt(np.maximum(squares/patch_count-(sums/patch_count)**2, 0)))
        rings.append([ring_sample(raw, r, RING_SAMPLES) for r in PROFILE_RADII])
        if t == 12:
            replay_hash = sha256(raw16.tobytes()).hexdigest()
        if t >= STATS_START:
            # Accumulate fine radial profiles every second. One snapshot has too few
            # independent features per ring for a ring-artifact test.
            profile = band_profile(raw)
            for key in PROFILE_KEYS:
                profile_sum[key] = profile_sum.get(key, 0) + profile[key]
            profile_sum["count"] = profile_sum.get("count", 0) + 1
            profile_sum["r"] = profile["r"]
        if t not in SNAPSHOTS:
            continue
        data["snapshots"].append(dict(
            t=t, minimum=float(raw.min()), maximum=float(raw.max()),
            negative_pixels=int((raw < 0).sum()), above_one_pixels=int((raw > 1).sum()),
            raw_sha256=sha256(raw16.tobytes()).hexdigest(),
            annuli=[diagnostics(polar_sample(raw, r), r) for r in RADII]))
        field.display(small, 0)
        pixels(small).convert("L").save(directory/f"t{t}-overview.png")
        field.display(full, 0)
        density = pixels(full)
        # Same annular point as iteration 03, 512 actual pixels at either resolution.
        cx, cy = int(n*(0.5+9.6/EXTENT)), int(n*(0.5-7.2/EXTENT))
        density.crop((cx-256, cy-256, cx+256, cy+256)).save(directory/f"t{t}-crop.png")
        if t == DURATION or (keep_stills and t in (3, 60)):
            density.save(directory/f"t{t}-density.png")
        if t == DURATION:
            field.display(full, 2)
            pixels(full).save(directory/"gold.png")
            if keep_stills:
                np.save(directory/f"t{t}-raw-f16.npy", raw16)
        print(f"  {case} {n} seed {seed}: {t:3d} s", flush=True)

    # Time-averaged radial profiles folded on F's band period, with incommensurate
    # periods on the same data as the noise floor.
    count = profile_sum.pop("count")
    radius_grid = profile_sum.pop("r")
    folds = {}
    for key in PROFILE_KEYS:
        averaged = profile_sum[key]/count
        bins, amplitude = fold_band(radius_grid, averaged)
        floor = [fold_band(radius_grid, averaged, band=b)[1] for b in NULL_PERIODS]
        folds[key] = {"bins": bins, "peak_to_peak": amplitude, "null_peak_to_peak": floor,
                      "profile": averaged[::5].tolist()}
    data["band_fold"] = {"seconds_averaged": count, "radius_rg": radius_grid[::5].tolist(),
                         "null_periods_ln_r": NULL_PERIODS, **folds}

    # Separate normal update, cached display and state storage. Readback and encoding excluded.
    # Sustained warm-up first so the laptop GPU reaches its working clocks.
    def warm(draw, seconds=1.0):
        began = perf_counter()
        while perf_counter()-began < seconds:
            draw()
            ctx.finish()
    warm(lambda: field.seek(field.tick+1))
    timings["update"] = measure(field, lambda: field.seek(field.tick+1), full, 30)
    warm(lambda: field.display(full, 0))
    timings["display"] = measure(field, lambda: field.display(full, 0), full, 30)
    data["timings"] = timings
    data["velocity_ratio_by_radius"] = {str(t): velocity(field, directory, t*HZ, image=t == DURATION)
                                        for t in (60, DURATION)}

    # Contrast stability in fixed patches: temporal coefficient of variation of local sd.
    history = np.array(patch_history)[STATS_START:]
    cv = history.std(axis=0)/np.maximum(history.mean(axis=0), 1e-9)
    data["patch_contrast_cv"] = {f"{PATCH_EDGES[b]:g}-{PATCH_EDGES[b+1]:g}":
                                 float(cv[b*PATCH_SECTORS:(b+1)*PATCH_SECTORS].mean())
                                 for b in range(len(PATCH_EDGES)-1)}
    data["patch_mean_sd"] = float(history.mean())

    tracks = np.array(rings, dtype=np.float64)
    ring_results = {}
    for index, r in enumerate(PROFILE_RADII):
        speeds = {f"{a}-{b}s": pattern_speed(tracks[a:b+1, index:index+1], 1.0)[0] for a, b in SPEED_WINDOWS}
        measured = float(np.median(list(speeds.values())))
        keplerian = comoving_correlation(tracks[:, index], float(omega(r)), LAGS, start=STATS_START)
        at_pattern = comoving_correlation(tracks[:, index], measured, LAGS, start=STATS_START)
        ring_results[str(r)] = {
            "keplerian_speed": float(omega(r)), "pattern_speed_by_window": speeds,
            "pattern_to_keplerian": measured/float(omega(r)),
            "comoving_keplerian": {str(l): keplerian[l-1] for l in REPORTED_LAGS},
            "comoving_pattern": {str(l): at_pattern[l-1] for l in REPORTED_LAGS},
            "memory_s_keplerian": e_folding(LAGS, keplerian),
            "memory_s_pattern": e_folding(LAGS, at_pattern)}
    data["rings"] = ring_results

    if clips:
        dt = 2/HZ
        speeds = {"stationary": 0.0, "rigid_at_12rg": float(omega(12.0)),
                  "differential": omega, "rigid_source_0.42": SOURCE_PATTERN_SPEED}
        data["clips"] = {}
        for start, frames in clips.items():
            frames[0].save(directory/f"clip-{start}s.gif", save_all=True, append_images=frames[1:],
                           duration=67, loop=0)
            stack = np.stack([np.asarray(f, dtype=float) for f in frames])
            errors = prediction_errors(stack, CLIP_SIDE/EXTENT, dt, speeds)
            r = pixel_radii(CLIP_SIDE)
            ring_mask = (r > 6.3) & (r < 17.5)
            adjacent = np.abs(np.diff(stack, axis=0))[:, ring_mask].mean(axis=1)
            data["clips"][str(start)] = {"ticks": [start*HZ+2*k for k in range(CLIP_FRAMES)],
                                         "prediction_mae_u8": errors,
                                         "adjacent_mae_u8_min_median_max": [float(adjacent.min()),
                                                                            float(np.median(adjacent)),
                                                                            float(adjacent.max())]}
    if long_frames:
        long_frames[0].save(directory/"continuity-290-300s.gif", save_all=True,
                            append_images=long_frames[1:], duration=100, loop=0)

    # Deterministic replay from t = 0, including the advected history.
    field.reset()
    field.seek(12*HZ)
    data["replay_12s_identical"] = sha256(field.raw16().tobytes()).hexdigest() == replay_hash
    if not data["replay_12s_identical"]:
        raise ValueError(f"{case}: replay at 12 s differs")
    data["capture_wall_s"] = perf_counter()-started
    data["hashes"] = {p.name: sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
                      if p.suffix in (".png", ".gif", ".npy")}
    tmp = directory/"manifest.tmp"
    write_json(tmp, data)
    tmp.replace(directory/"manifest.json")


def contact_sheet(rows, columns, destination, tile=208):
    sheet = Image.new("RGB", (len(columns)*(tile+4), len(rows)*(tile+28)), (17, 18, 23))
    labels = ImageDraw.Draw(sheet)
    for j, (name, directory) in enumerate(rows):
        for i, (label, filename) in enumerate(columns):
            with Image.open(directory/filename) as im:
                sheet.paste(im.convert("RGB").resize((tile, tile), Image.Resampling.LANCZOS),
                            ((tile+4)*i, (tile+28)*j))
            labels.text(((tile+4)*i+4, (tile+28)*j+tile+4), f"{name} | {label}", fill="white")
    sheet.save(destination)


def gpu_state():
    query = "name,driver_version,pstate,temperature.gpu,power.draw,power.limit,clocks.sm,clocks.mem,utilization.gpu"
    try:
        result = subprocess.run(["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader"],
                                capture_output=True, text=True, timeout=20, check=True)
    except (OSError, subprocess.SubprocessError) as error:
        return {"status": f"nvidia-smi failed: {error}"}
    return dict(zip(query.split(","), (v.strip() for v in result.stdout.strip().split(",")), strict=False))


def plan():
    return [(n, seed, case) for n in (2048, 4096) for seed in SEEDS for case in CASES
            if (n == 2048 or seed == 42) and ((seed == 42 and n == 2048) or case in MAIN)]


def regression_against_iteration_03(out):
    """B at 3 s must reproduce iteration 03's archived B density and clip."""
    result = {}
    ours, prior = out/"2048-42-B", PRIOR/"B-shear"
    with Image.open(ours/"t3-density.png") as a, Image.open(prior/"density.png") as b:
        diff = np.abs(np.asarray(a.convert("RGB"), dtype=int)-np.asarray(b.convert("RGB"), dtype=int))
        result["t3_density"] = {"identical": bool(not diff.any()), "max_abs_u8": int(diff.max()),
                                "differing_pixels": int(diff.any(axis=2).sum()), "pixels": diff.shape[0]*diff.shape[1]}
    with Image.open(ours/"clip-3s.gif") as a, Image.open(prior/"motion.gif") as b:
        worst, differing = 0, 0
        for k in range(CLIP_FRAMES):
            a.seek(k)
            b.seek(k)
            delta = np.abs(np.asarray(a.convert("L"), dtype=int) - np.asarray(b.convert("L"), dtype=int))
            worst, differing = max(worst, int(delta.max())), differing + int((delta > 0).sum())
        result["clip_3s"] = {"frames": CLIP_FRAMES, "max_abs_u8": worst, "differing_pixels": differing,
                             "pixels": CLIP_FRAMES*CLIP_SIDE**2}
    return result


def review(args):
    # A separate process per case prevents GPU allocations leaking between measurements.
    ctx = moderngl.create_standalone_context(require=330)
    check_device(ctx)
    renderer = ctx.info["GL_RENDERER"]
    ctx.release()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    run = {"renderer": renderer, "gpu_before": gpu_state(), "implementation": identity(), "captures": {}}
    for n, seed, case in plan():
        directory = out/f"{n}-{seed}-{case}"
        marker = directory/"manifest.json"
        if marker.exists():
            data = json.loads(marker.read_text())
            if data["implementation"] != identity():
                raise ValueError(f"{directory} is from different source. Use a fresh --out.")
            if all((directory/file).is_file() and sha256((directory/file).read_bytes()).hexdigest() == h
                   for file, h in data["hashes"].items()):
                continue
        print(f"RTX capture {directory.name}", flush=True)
        began = perf_counter()
        subprocess.run([sys.executable, __file__, "capture", "--size", str(n), "--seed", str(seed),
                        "--case", case, "--out", str(out)], check=True)
        run["captures"][directory.name] = {"wall_s": perf_counter()-began, "gpu_after": gpu_state()}
    run["gpu_after"] = gpu_state()
    reference = [(c, out/f"2048-42-{c}") for c in CASES]
    contact_sheet(reference, [(f"{t}s", f"t{t}-overview.png") for t in SNAPSHOTS], out/"evolution.png", 160)
    contact_sheet([(f"{c} seed {s}", out/f"2048-{s}-{c}") for c in MAIN for s in SEEDS],
                  [(f"{t}s", f"t{t}-overview.png") for t in (12, 60, 300)], out/"seeds.png")
    rows = [(name, PRIOR/name) for name in ("legacy", "A-strands", "B-shear", "C-curl", "D-advected")]
    # All archived iteration-03 controls use the same t=3, seed, resolution and display.
    overview = Image.new("RGB", (5*212, 2*236), (17, 18, 23))
    draw = ImageDraw.Draw(overview)
    for row, entries in enumerate(([(name, d/"density.png") for name, d in rows],
                                   [(c, out/f"2048-42-{c}/t3-overview.png") for c in MAIN])):
        for col, (name, path) in enumerate(entries):
            with Image.open(path) as im:
                overview.paste(im.convert("RGB").resize((208, 208), Image.Resampling.LANCZOS), (212*col, 236*row))
            draw.text((212*col+4, 236*row+211), f"{name} | 3 s", fill="white")
    overview.save(out/"prior-comparison.png")
    contact_sheet([(c, out/f"2048-42-{c}") for c in ("B", "F-short", "F", "F-long", "G", "H")],
                  [("crop 3s", "t3-crop.png"), ("crop 60s", "t60-crop.png"), ("crop 300s", "t300-crop.png"),
                   ("gold 300s", "gold.png"), ("velocity", "velocity.png")], out/"late-detail.png", 256)
    resolution = {}
    for case in MAIN:
        d2, d4 = [out/f"{n}-42-{case}" for n in (2048, 4096)]
        with Image.open(d2/"t300-density.png") as low, Image.open(d4/"t300-density.png") as high:
            small = np.asarray(low.convert("L"), dtype=float)
            hi = high.convert("L")
            lo = hi.resize(low.size, Image.Resampling.BOX)
            averaged = np.asarray(lo, dtype=float)
            # Interior mask shared by the two images; separate convergence from
            # subpixel power (which can include aliasing as well as real detail).
            radius = pixel_radii(2048)
            ann = (radius > 6.3) & (radius < 17.5)
            residual = np.asarray(hi, dtype=np.int16)-np.asarray(lo.resize(hi.size, Image.Resampling.NEAREST),
                                                                 dtype=np.int16)
            block_power = np.square(residual.reshape(2048, 2, 2048, 2), dtype=np.float32).mean(axis=(1, 3))
            resolution[case] = dict(downsampled_mae_u8=float(np.abs(averaged-small)[ann].mean()),
                                    within_2x2_rms_u8=float(np.sqrt(block_power[ann].mean())))
            # Same disk area: 2K native, 4K box-filtered to 2K, and 4K native centre.
            cx, cy = int(2048*(0.5+9.6/EXTENT)), int(2048*(0.5-7.2/EXTENT))
            area = (cx-256, cy-256, cx+256, cy+256)
            low.crop(area).save(d2/"t300-area-2k.png")
            lo.crop(area).save(d4/"t300-area-4k-box.png")
    write_json(out/"resolution.json", resolution)
    resolution_sheet(out)
    run["regression_vs_iteration_03"] = regression_against_iteration_03(out)
    write_json(out/"run.json", run)
    print(f"Review complete: {out.resolve()}")


def resolution_sheet(out, tile=384):
    columns = (("2K native", "2048-42-{}/t300-area-2k.png"), ("4K box-filtered to 2K", "4096-42-{}/t300-area-4k-box.png"),
               ("4K native, centre", "4096-42-{}/t300-crop.png"))
    sheet = Image.new("RGB", (len(columns)*(tile+4), len(MAIN)*(tile+28)), (17, 18, 23))
    labels = ImageDraw.Draw(sheet)
    for j, case in enumerate(MAIN):
        for i, (label, pattern) in enumerate(columns):
            with Image.open(out/pattern.format(case)) as im:
                sheet.paste(im.convert("RGB").resize((tile, tile), Image.Resampling.LANCZOS),
                            ((tile+4)*i, (tile+28)*j))
            labels.text(((tile+4)*i+4, (tile+28)*j+tile+4), f"{case} | {label} | 300 s", fill="white")
    sheet.save(out/"resolution.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compile", "review", "capture"))
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--size", type=int, choices=(2048, 4096), default=2048)
    parser.add_argument("--case", choices=tuple(CASES), default="F")
    args = parser.parse_args()
    if args.action == "compile":
        ctx = moderngl.create_standalone_context(require=330)
        vert, frag, display = programs()
        for f in (frag, display):
            ctx.program(vertex_shader=vert, fragment_shader=f).release()
        print("GLSL programs linked. Compile only.")
    elif args.action == "review":
        review(args)
    else:
        capture(args, args.out/f"{args.size}-{args.seed}-{args.case}")
