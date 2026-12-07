"""Replay DISK-01/05 RTX float probes on the CPU. Work in linear RGB until sRGB encoding."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from flow05_metrics import DetailAnalyzer, interior, luminance
from flow05_render import CONFIG, OUT as PRIOR, PRESETS, font
from refinement import read_presets
from summarize_flow04 import chart

OUT = PRIOR.parent / "06"
BUNDLE = OUT / "review-bundle"


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def exposure_for_radius(radius):
    # T4: deterministic camera exposure for the cut, keyed only to observer radius.
    return float(-1.5 + 1.5 * smooth(10, 55, radius))


def resample_axis(image, coords, axis):
    coords = np.clip(coords, 0, image.shape[axis] - 1)
    lo = coords.astype(int)
    weight = (coords - lo).astype("f4").reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
    return image.take(lo, axis) * (1 - weight) + image.take(np.minimum(lo + 1, image.shape[axis] - 1), axis) * weight


def bloom(image):
    # OpenGL samples texel centres. Downsample and prefilter in the same order as bloom.frag.
    h, w = image.shape[:2]
    hh, hw = (h + 1) // 2, (w + 1) // 2
    y = (np.arange(hh) + .5) * h / hh - .5
    x = (np.arange(hw) + .5) * w / hw - .5
    row = resample_axis(image, y, 0)
    taps = [(0, .227027), (1.384615, .316216), (-1.384615, .316216),
            (3.230769, .070270), (-3.230769, .070270)]
    horizontal = np.zeros((hh, hw, 3), dtype="f4")
    for offset, weight in taps:
        sample = resample_axis(row, x + offset * w / hw, 1)
        horizontal += weight * sample * smooth(.7, 1.5, sample.max(axis=2))[..., None]
    horizontal = horizontal.astype("f2").astype("f4")
    vertical = sum(weight * resample_axis(horizontal, np.arange(hh) + offset, 0) for offset, weight in taps)
    vertical = vertical.astype("f2").astype("f4")
    return resample_axis(resample_axis(vertical, (np.arange(h) + .5) * hh / h - .5, 0),
                         (np.arange(w) + .5) * hw / w - .5, 1)


def curve(x, operator):
    if operator == "T3":
        return x / (1 + x)
    if operator == "T2":
        knee, width, join = .12, .23, 4.
        shoulder = knee + width * np.log1p(np.maximum(np.minimum(x, join) - knee, 0) / width)
        tail = np.maximum(x - join, 0) * width / (width + join - knee)
        return np.minimum(x, shoulder) + tail / (1 + tail / (1 - shoulder))
    d = np.maximum(x - .37, 0)
    return np.minimum(x, .37) + d / (1 + d / .63)


def encode(rgb):
    code = np.where(rgb < .0031308, 12.92 * rgb, 1.055 * np.maximum(rgb, 0) ** (1 / 2.4) - .055)
    return np.rint(255 * np.clip(code, 0, 1)).astype("uint8")


def display(hdr, glow, operator, amount=.16, desaturate=True):
    linear = hdr + amount * glow
    t = smooth(.015, .55, luminance(linear))[..., None]
    grade = np.array([.88, .96, 1.08], "f4") + t * np.array([.155, .05, -.12], "f4")
    graded = linear * grade * .82
    driver = luminance(graded) if operator == "T3" else graded.max(axis=2)
    m = curve(driver, operator)
    if operator == "T3":
        chroma = graded / (1 + driver[..., None]) - m[..., None]
        scale = np.minimum(1, (1 - m) / np.maximum(chroma.max(axis=2), 1e-8))
        rgb = m[..., None] + chroma * scale[..., None]
    else:
        rgb = graded * (m / np.maximum(driver, 1e-6))[..., None]
        if desaturate:
            rgb += (m[..., None] - rgb) * (.20 * smooth(.6, .98, m))[..., None]
    return encode(rgb), driver


def sheet(path, panels, columns=3, width=400):
    if not panels:
        return
    height = round(width * panels[0][1].height / panels[0][1].width)
    canvas = Image.new("RGB", (columns * width, ((len(panels) + columns - 1) // columns) * (height + 28)), "#171921")
    pen = ImageDraw.Draw(canvas)
    for i, (label, pic) in enumerate(panels):
        x, y = i % columns * width, i // columns * (height + 28)
        canvas.paste(pic.resize((width, height), Image.Resampling.LANCZOS), (x, y + 28))
        pen.text((x + 5, y + 4), label, font=font(15), fill="white")
    canvas.save(path)


def record(path, data):
    temp = path.with_suffix(".part")
    temp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def replay():
    BUNDLE.mkdir(parents=True, exist_ok=True)
    poses = read_presets(CONFIG, list(PRESETS))
    curves = ("T0", "T2", "T3")
    x = np.geomspace(.005, 32, 500)
    for name, fn, ylabel in (("curves", curve, "Linear SDR output"),
                             ("contrast", lambda x, op: log_transfer(x, op), "d log(output) / d log(input)")):
        chart(BUNDLE / f"{name}.png", "Global display response", "Neutral ramp after grade; T0 and T1 share a curve",
              [(op, list(zip(x, fn(x, op)))) for op in curves], "Linear input after grade", ylabel, log_x=True)
    results, full = {}, []
    for pose in PRESETS:
        directory = PRIOR / "stages/720p/V6-F2-Cr-ev-1" / f"{pose}-stages"
        with np.load(directory / "probes-f16.npz") as probe:
            hdr = probe["hdr"].astype("f4")
            mask = (probe["first"][..., 3] > 0) & probe["covered"]
            bg = ~ (probe["first"][..., 3] > 0)
            reference = np.log2(np.maximum(probe["reference"].astype("f4"), 1e-6))
        glow = bloom(hdr)
        cases = [("T0", 0), ("T1", -1), ("T2", -1), ("T3", -1)]
        if poses[pose]["observer_radius"] is not None:
            cases.append(("T4", exposure_for_radius(poses[pose]["observer_radius"])))
        results[pose] = {}
        analyzer = DetailAnalyzer(mask, {"tracer": reference}) if pose == "close-disk" else None
        out = OUT / "replay" / pose
        out.mkdir(parents=True, exist_ok=True)
        panels = []
        for op, ev in cases:
            exposed = hdr * 2 ** (ev + 1)
            code, driver = display(exposed, glow if ev == -1 else bloom(exposed), op)
            image = Image.fromarray(code)
            image.save(out / f"{op}.png")
            panels.append((f"{pose} | {op} | {ev:+.2f} EV", image))
            transfer = log_transfer(driver, op)
            luma = luminance(code.astype("f4"))
            active = mask if mask.any() else None
            stats = {"EV": ev, "scene_mean_code": float(luma.mean()), "disk_pixels": int(mask.sum()),
                     "background_pixels_above_code_32": int((bg & (luma > 32)).sum()),
                     "background_luma_p99": float(np.percentile(luma[bg], 99)) if bg.any() else None}
            if active is not None:
                stats.update({"disk_curve_input_p05_p50_p95_p99": np.percentile(driver[mask], [5, 50, 95, 99]).tolist(),
                              "disk_luma_code_p05_p50_p95": np.percentile(luma[mask], [5, 50, 95]).tolist(),
                              "disk_median_log_transfer": float(np.median(transfer[mask])),
                              "disk_fraction_slope_below_025": float((transfer[mask] < .25).mean()),
                              "disk_any_channel_255": float((code[mask].max(axis=1) == 255).mean())})
            if analyzer:
                stats["detail_code"] = analyzer.spectrum(luma, "tracer")
            if op == "T1":
                error = np.abs(code.astype("i2") - np.asarray(Image.open(directory / "7b-final.png")).astype("i2"))
                stats["replay_absolute_code_error_mean_p99_max"] = [float(error.mean()), *np.percentile(error, [99, 100]).tolist()]
            results[pose][op] = stats
        sheet(out / "comparison.jpg", panels)
        full.extend(panels[:4])
        if pose == "close-disk":
            sheet(BUNDLE / "close-display.jpg", panels)
            material = [(label, Image.open(directory / file)) for label, file in (
                ("Exact tracer at first hit", "2a-exact-tracer.png"), ("Emitted Y | log2 [-4,4]", "3-emissivity-log2.png"),
                ("Exposed HDR Y | log2 [-8,4]", "6-hdr-log2.png"))]
            no_glow, _ = display(hdr, glow, "T1", amount=0)
            no_desat, _ = display(hdr, glow, "T1", desaturate=False)
            material.extend([("Phase 5 | bloom off", Image.fromarray(no_glow)),
                             ("Phase 5 | highlight desaturation off", Image.fromarray(no_desat)), panels[1]])
            sheet(BUNDLE / "material-control.jpg", material)
    sheet(BUNDLE / "full-scene-display.jpg", full, columns=4, width=320)
    record(BUNDLE / "display-replay.json", results)


def log_transfer(x, operator):
    positive = np.maximum(x, 1e-7)
    return (np.log(curve(positive * 1.001, operator)) - np.log(curve(positive / 1.001, operator))) / (2 * np.log(1.001))


if __name__ == "__main__":
    replay()
