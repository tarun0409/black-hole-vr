"""LENS-01/01 section 14: separate geometric lensing, observer motion, the frequency factor,
the approximate RGB hue response, the g cap, sky structure and sampling in production frames.

Each control recompiles the production shader with one documented text substitution in a
temporary copy (the repository shaders are untouched) and renders the same shot, film time,
1080p perspective framebuffer and D09-S1-R3 configuration on the RTX 3050. Measurements use
the scene-linear accumulation; the sheets use the unchanged production display.
Run from the project venv: python tools/lens01_optics.py
"""
from contextlib import contextmanager
from dataclasses import replace
import json
from math import acos, cos, degrees, radians, sin, sqrt
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw

from lens01_gpu import OUT, ROOT, SHADERS
from lens01_reference import critical_cosine, trace

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import InfallTimeline, OfflineRenderer, PRESETS, RadialInfall, representative_shots

DEST = OUT / "optics"
SHOTS = ("cut-14rg", "strong-field", "photon-sphere", "late")
BANDS = ((0., 1.), (1., 4.), (4., 12.), (12., 30.), (30., 180.))  # degrees outside the critical curve
LUMA = np.array([0.2126, 0.7152, 0.0722])

FRAG, SKY = "black_hole.frag", "universe.glsl"
TINT = ("vec3 tint = exp2(vec3(-0.65, -0.15, 0.65) * shift);", "vec3 tint = vec3(1.0);")
FACTOR = ("return light * tint * (g * g * g);", "return light * tint;")
VARIANTS = {
    "production": ("Production D09-S1-R3", {}, {}),
    "no-hue": ("RGB hue approximation off, g^3 kept", {FRAG: [TINT]}, {}),
    "no-g3": ("Intensity factor g^3 off, hue kept", {FRAG: [FACTOR]}, {}),
    "geometry": ("Lensing + observer aberration only (no g^3, no hue)", {FRAG: [TINT, FACTOR]}, {}),
    "uncapped": ("g cap removed: g^3 and hue unbounded", {FRAG: [
        ("float g = min(frequency_ratio, 4.0);", "float g = frequency_ratio;"),
        ("clamp(log2(max(g, 0.01)), -2.0, 2.0)", "clamp(log2(max(g, 0.01)), -8.0, 8.0)")]}, {}),
    "stars-only": ("Sky: stars only (band, galaxies, dust off)", {SKY: [
        ("light += vec3(0.012, 0.010, 0.014) * band * mottling;", ""),
        ("light += galaxy(", "light += 0.0 * galaxy("),
        ("light += dust_cloud(", "light += 0.0 * dust_cloud(")]}, {}),
    "disk-dark": ("Disk emission off, disk occlusion kept", {FRAG: [
        ("light += transmission * coverage * emitted;", "light += 0.0 * transmission * coverage * emitted;")]}, {}),
    "static": ("Static observer at the same r (no aberration; static mode applies no shift)", {}, {"static": True}),
    "point": ("Point sampled: S0 and zero shutter", {}, {"config": dict(spatial_samples=1, shutter_degrees=0.0)}),
}
REPEATED = {"light += galaxy(": 3, "light += dust_cloud(": 3}


@contextmanager
def shader_copy(edits):
    if not edits:
        yield
        return
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "shaders"
        shutil.copytree(SHADERS, root)
        for name, substitutions in edits.items():
            path = root / name
            text = path.read_text(encoding="utf8")
            for old, new in substitutions:
                if text.count(old) != REPEATED.get(old, 1):
                    raise ValueError(f"Unexpected occurrences of {old!r} in {name}")
                text = text.replace(old, new)
            path.write_text(text, encoding="utf8")
        with patch("cosmic_engine.preview.files", return_value=Path(temp)):
            yield


def make_static(renderer):
    original = renderer._set_camera

    def static(shot, state):
        original(shot, state)
        program = renderer.view.program
        program["infalling"].value = False
        program["camera_position"].value = (0.0, 0.0, -24.0 + 0.8 * state["observer_radius"])
    renderer._set_camera = static


def directions(renderer):
    """Pixel-centre view directions (top-down rows), as perspective_ray() forms them."""
    program = renderer.view.program
    forward, right, up = (np.array(program[f"camera_{k}"].value) for k in ("forward", "right", "up"))
    t = program["tan_half_fov"].value
    w, h = renderer.size
    x = (2 * (np.arange(w) + 0.5) - w) / h * t
    y = (2 * (h - 1 - np.arange(h) + 0.5) - h) / h * t
    d = forward + x[None, :, None] * right + y[:, None, None] * up
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def magnification(r, delta_deg):
    """Tangential and radial image stretch of a sky element seen delta_deg outside the critical curve."""
    edge = acos(critical_cosine(r, True))
    a = edge - radians(delta_deg)
    step = radians(delta_deg) * 1e-4
    phi = [trace(r, cos(x), sin(x), True).angle() for x in (a - step, a + step)]
    phi0 = trace(r, cos(a), sin(a), True).angle()
    radial = abs(2 * step / (phi[1] - phi[0]))
    tangential = sin(a) / max(abs(sin(phi0)), 1e-12)
    return dict(delta_deg=delta_deg, source_angle_deg=degrees(phi0), tangential=tangential, radial=radial,
                elongation=max(tangential, radial) / min(tangential, radial))


def tile(image, label, size=(640, 360)):
    canvas = Image.new("RGB", (size[0], size[1] + 22), (18, 20, 23))
    canvas.paste(Image.fromarray(image).resize(size, Image.Resampling.LANCZOS), (0, 22))
    ImageDraw.Draw(canvas).text((6, 5), label, fill="white")
    return canvas


def g_image(cosine, r, escaping):
    energy = 1 + sqrt(2 / r) * cosine
    g = np.where(energy > 0, 1 / np.maximum(energy, 1e-9), np.nan)
    level = np.clip((np.log2(np.nan_to_num(g, nan=1.0)) + 2) / 4, 0, 1)
    out = np.repeat((255 * level)[..., None], 3, axis=-1).astype(np.uint8)
    out[np.isnan(g)] = (95, 55, 72)
    out[np.nan_to_num(g) > 4] = (255, 120, 40)
    out[~escaping] = (18, 20, 26)
    return out


def run():
    DEST.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(RadialInfall(60), InfallTimeline(300))
    frames, linear, meta = {}, {}, {}
    geometry = {}
    for key, (label, edits, options) in VARIANTS.items():
        cfg = replace(PRESETS["D09-S1-R3"], width=1920, height=1080, projection="perspective",
                      **options.get("config", {}))
        with shader_copy(edits):
            renderer = OfflineRenderer(cfg, "RTX 3050")
        try:
            if options.get("static"):
                make_static(renderer)
            for name in SHOTS:
                shot = shots[name]
                t = shot.start + 0.5
                renderer.render(t - 1 / 60, shot)
                rgb, info = renderer.render(t, shot)
                frames[name, key] = rgb
                linear[name, key] = renderer.scene_linear(t, shot)
                if key == "production":
                    radii = [s["observer_radius"] for s in info["sample_states"]]
                    meta[name] = dict(film_seconds=t, temporal_samples=info["temporal_samples"],
                                      observer_radius=float(np.mean(radii)), renderer=info["renderer"],
                                      yaw=shot.yaw, pitch=shot.pitch)
                    geometry[name] = directions(renderer)
            print(key, "done", flush=True)
        finally:
            renderer.close()
    results = {}
    for name in SHOTS:
        r = meta[name]["observer_radius"]
        d = geometry[name]
        cosine = d[..., 2]
        edge = acos(critical_cosine(r, True))
        outside = degrees(edge) - np.degrees(np.arccos(np.clip(cosine, -1, 1)))
        prod, dark = linear[name, "production"], linear[name, "disk-dark"]
        lum = prod @ LUMA
        sky = (np.abs(prod - dark).sum(-1) <= 1e-6 * prod.sum(-1)) & (lum > 0) & (outside > 0)
        energy = 1 + sqrt(2 / r) * cosine
        g = np.where(energy > 0, 1 / np.maximum(energy, 1e-9), np.inf)
        bands = []
        for lo, hi in BANDS:
            mask = sky & (outside >= lo) & (outside < hi)
            entry = dict(band_deg=[lo, hi], pixels=int(mask.sum()))
            if mask.sum():
                entry["g_p50_max"] = [float(np.median(g[mask])), float(g[mask].max())]
                entry["fraction_g_over_cap"] = float((g[mask] > 4).mean())
                for key in VARIANTS:
                    if key in ("static", "point", "disk-dark"):
                        continue
                    rgb = linear[name, key][mask].mean(0)
                    entry[key] = dict(luminance=float(rgb @ LUMA), rgb=rgb.tolist(),
                                      blue_fraction=float(rgb[2] / max(rgb.sum(), 1e-12)))
                if entry["geometry"]["luminance"] > 0:
                    entry["luminance_gain_vs_geometry"] = entry["production"]["luminance"] / entry["geometry"]["luminance"]
                    entry["g3_gain"] = entry["production"]["luminance"] / max(entry["no-g3"]["luminance"], 1e-12)
                    entry["cap_effect"] = entry["uncapped"]["luminance"] / max(entry["production"]["luminance"], 1e-12)
                    entry["structure_share"] = 1 - entry["stars-only"]["luminance"] / max(entry["production"]["luminance"], 1e-12)
            bands.append(entry)
        stretch = [magnification(r, x) for x in (0.05, 0.5, 2.5, 8.0, 20.0)]
        whole = {key: float(np.mean(linear[name, key] @ LUMA)) for key in VARIANTS}
        point = np.abs(frames[name, "point"].astype(float) - frames[name, "production"])
        results[name] = dict(**meta[name], shadow_radius_deg=180 - degrees(edge),
                             static_shadow_radius_deg=180 - degrees(acos(critical_cosine(r, False))) if r > 2 else None,
                             sky_pixels=int(sky.sum()), bands=bands, image_stretch=stretch,
                             frame_mean_luminance=whole,
                             point_vs_production_display_codes_p50_p95_p99_max=np.percentile(point, [50, 95, 99, 100]).tolist())
        tiles = [tile(frames[name, key], f"{key}: {label}") for key, (label, _, _) in VARIANTS.items()]
        tiles.append(tile(g_image(cosine, r, outside > 0), "Theory sky g, log2: black 1/4, grey 1, white 4; orange >4 (capped); shadow dark"))
        sheet = Image.new("RGB", (2 * 640, 5 * 382), (18, 20, 23))
        for i, item in enumerate(tiles):
            sheet.paste(item, ((i % 2) * 640, (i // 2) * 382))
        sheet.save(DEST / f"{name}.png")
        crop = (720, 270, 1200, 540)
        row = [Image.fromarray(frames[name, key]).crop(crop) for key in ("production", "geometry", "no-hue", "point")]
        native = Image.new("RGB", (4 * 480, 292), (18, 20, 23))
        draw = ImageDraw.Draw(native)
        for i, (key, im) in enumerate(zip(("production", "geometry", "no-hue", "point"), row)):
            native.paste(im, (i * 480, 22))
            draw.text((i * 480 + 6, 5), f"{key} (native 1080p crop)", fill="white")
        native.save(DEST / f"{name}-native.png")
    (DEST / "optics.json").write_text(json.dumps(dict(renderer=meta[SHOTS[0]]["renderer"], variants={k: v[0] for k, v in VARIANTS.items()},
                                                      shots=results), indent=2))


if __name__ == "__main__":
    run()
