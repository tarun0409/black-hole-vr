"""DISK-01/07 intrinsic morphology: exact patch evaluation and structure metrics.

The production generator writes a field into a disk-plane texture. Here the same
GLSL field function is evaluated directly on small disk patches at any spacing,
so intrinsic bandwidth can be separated from texture sampling and image
resolution. Patches are centred on the +x axis, so patch x is radial and patch
y is azimuthal (prograde).

Run from the project venv: python tools/flow07_morph.py diagnose
"""

import argparse
from importlib.resources import files
import json
from pathlib import Path
import sys

import moderngl
import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from flow05_metrics import blur  # noqa: E402

from cosmic_engine.flow import FlowField, FlowSettings, flow_defines, flow_sources  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/07"
VERTEX = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
SHADERS = files("cosmic_engine").joinpath("shaders")
PATCH_MAIN = """
uniform vec2 patch_center;
uniform float patch_size;
uniform float patch_side;
uniform float patch_angle;
uniform float patch_t0;   // Lagrangian mode when >= 0: patch_center is (r, phi) at patch_t0
void main() {
    vec2 uv = gl_FragCoord.xy / patch_side;
    vec2 local = (uv - 0.5) * patch_size;
    if (patch_t0 >= 0.0) {
        // Each radius follows its own Keplerian rate, so only intrinsic change remains.
        float r = patch_center.x + local.x;
        float phi = patch_center.y + local.y / patch_center.x + flow_omega(r) * (flow_time - patch_t0);
        fragment_color = vec4(flow_value(r * vec2(cos(phi), sin(phi))), 0.0, 0.0, 1.0);
        return;
    }
    float c = cos(patch_angle), s = sin(patch_angle);
    fragment_color = vec4(flow_value(patch_center + vec2(c * local.x - s * local.y, s * local.x + c * local.y)),
                          0.0, 0.0, 1.0);
}
"""
# Bands in wavelength (r_g): large, the brief's 0.2-0.067 and 0.067-0.03 ranges, and finer.
BANDS = {"lambda>0.2": (0.0, 5.0), "0.2-0.067": (5.0, 15.0), "0.067-0.03": (15.0, 33.3), "lambda<0.03": (33.3, 1e9)}


def context():
    ctx = moderngl.create_standalone_context(require=330)
    if "RTX 3050" not in ctx.info["GL_RENDERER"]:
        ctx.release()
        raise SystemExit("RTX 3050 context required")
    return ctx


class Patches:
    """Exact field samples on square disk patches, using a calibrated FlowField's uniforms."""

    def __init__(self, ctx, settings: FlowSettings, side: int = 1024):
        self.ctx, self.side = ctx, side
        self.flow = FlowField(ctx, VERTEX, settings, 6.0, 18.0)
        defines = "".join(f"#define {name}\n" for name in flow_defines(settings))
        source = "#version 330 core\n" + defines + "\n".join(
            SHADERS.joinpath(name).read_text(encoding="utf-8") for name in flow_sources(settings)) + PATCH_MAIN
        self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=source)
        self.quad = ctx.vertex_array(self.program, [])
        self.texture = ctx.texture((side, side), 1, dtype="f4")
        self.target = ctx.framebuffer(color_attachments=[self.texture])
        # Copy every field uniform the generator set, including the calibrated gain.
        for name in self.program:
            source_uniform = self.flow.program.get(name, None)
            if isinstance(source_uniform, moderngl.Uniform) and name != "flow_time":
                self.program[name].value = source_uniform.value
        self.program["patch_side"].value = float(side)

    def sample(self, center, size, time, angle=0.0, lagrangian_t0=-1.0):
        self.program["patch_center"].value = tuple(center)
        self.program["patch_angle"].value = float(angle)
        self.program["patch_t0"].value = float(lagrangian_t0)
        self.program["patch_size"].value = float(size)
        self.program["flow_time"].value = float(time)
        self.target.use()
        self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
        data = np.frombuffer(self.texture.read(alignment=1), np.float32).reshape(self.side, self.side)
        return data.T.copy()  # index [x, y]: x radial, y azimuthal

    def release(self):
        for item in (self.target, self.texture, self.quad, self.program):
            item.release()
        self.flow.release()


def texture_patch(flow: FlowField, center, size, side, time):
    """The same patch read by bilinear filtering from the generated texture (mip level 0)."""
    flow.update(time, force=True)
    raw = flow.read(0)  # [row = y, column = x]
    n = raw.shape[0]
    coords = center[0] + (np.arange(side) + 0.5) / side * size - size / 2, \
        center[1] + (np.arange(side) + 0.5) / side * size - size / 2
    gx = (coords[0] / flow.extent + 0.5) * n - 0.5
    gy = (coords[1] / flow.extent + 0.5) * n - 0.5
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    fx, fy = gx - x0, gy - y0
    def at(ix, iy):
        return raw[np.clip(iy, 0, n - 1)[None, :], np.clip(ix, 0, n - 1)[:, None]]
    return ((1 - fx)[:, None] * (1 - fy)[None, :] * at(x0, y0) + fx[:, None] * (1 - fy)[None, :] * at(x0 + 1, y0)
            + (1 - fx)[:, None] * fy[None, :] * at(x0, y0 + 1) + fx[:, None] * fy[None, :] * at(x0 + 1, y0 + 1))


def power2d(values, spacing):
    n = values.shape[0]
    window = np.outer(np.hanning(n), np.hanning(n))
    f = np.fft.fft2((values - values.mean()) * window)
    power = np.abs(f) ** 2 / (window ** 2).sum()
    k = np.fft.fftfreq(n, d=spacing)  # cycles per r_g
    return power, k[:, None], k[None, :]


def band_fractions(values, spacing):
    power, kx, ky = power2d(values, spacing)
    k = np.hypot(kx, ky)
    total = power[k > 0].sum()
    out = {}
    for name, (lo, hi) in BANDS.items():
        sel = (k >= max(lo, 1e-9)) & (k < hi)
        p = power[sel].sum()
        # Anisotropy within the band: radial-wavenumber power over azimuthal-wavenumber power.
        # Structures elongated along the orbit have most of their variation across it (large kx).
        radial = power[sel & (np.abs(kx) > np.abs(ky))].sum()
        out[name] = {"variance_fraction": float(p / total), "variance": float(p / values.size),
                     "radial_over_azimuthal_power": float(radial / max(p - radial, 1e-30))}
    return out


def radial_spectrum(values, spacing, bins=48):
    power, kx, ky = power2d(values, spacing)
    k = np.hypot(kx, ky)
    edges = np.geomspace(0.5, 0.5 / spacing, bins)
    index = np.digitize(k, edges)
    centres, density = [], []
    for i in range(1, len(edges)):
        sel = index == i
        if sel.any():
            area = np.pi * (edges[i] ** 2 - edges[i - 1] ** 2)
            centres.append(float(np.sqrt(edges[i] * edges[i - 1])))
            density.append(float(power[sel].sum() / area))
    return centres, density


def structure_tensor(values, spacing, scale_rg):
    """Coherence and orientation of the band near scale_rg (difference of Gaussians, then tensor)."""
    sigma = scale_rg / spacing
    band = blur(values, 0.25 * sigma) - blur(values, sigma)
    gx, gy = np.gradient(band)
    jxx, jyy, jxy = (blur(a, sigma) for a in (gx * gx, gy * gy, gx * gy))
    trace = jxx + jyy
    root = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2)
    coherence = root / np.maximum(trace, 1e-30)
    # Dominant gradient direction alpha from +x; structures run perpendicular to it, at
    # alpha from the azimuthal (+y, prograde) axis. Positive alpha means the structure
    # moves inward as it runs prograde: a trailing tilt, as shear produces.
    trailing = np.degrees(0.5 * np.arctan2(2 * jxy, jxx - jyy))
    m = slice(int(2 * sigma), -int(2 * sigma) or None)
    w = trace[m, m]
    return {"coherence_weighted": float((coherence[m, m] * w).sum() / w.sum()),
            "trailing_tilt_deg_weighted_median": float(weighted_median(trailing[m, m], w)),
            "abs_tilt_p25_p50_p75": np.percentile(np.abs(trailing[m, m]), [25, 50, 75]).tolist()}


def weighted_median(values, weights):
    order = np.argsort(values, axis=None)
    cumulative = np.cumsum(weights.ravel()[order])
    return values.ravel()[order][np.searchsorted(cumulative, 0.5 * cumulative[-1])]


def gradient_stats(values, spacing):
    gx, gy = np.gradient(values, spacing)
    g = np.hypot(gx, gy) * values.std() ** -1  # per r_g, in units of the field's own sd
    v = (values - values.mean()) / values.std()
    return {"gradient_per_sd_rg_p50_p90_p99": np.percentile(g, [50, 90, 99]).tolist(),
            "gradient_kurtosis": float(((g - g.mean()) ** 4).mean() / g.var() ** 2),
            "value_skewness": float((v ** 3).mean()), "value_kurtosis": float((v ** 4).mean())}


def save_gray(path, values, low=None, high=None):
    low = values.min() if low is None else low
    high = values.max() if high is None else high
    image = np.uint8(255 * np.clip((values - low) / max(high - low, 1e-9), 0, 1))
    Image.fromarray(image.T[::-1]).save(path)  # rows: azimuth up, columns: radius right


def diagnose():
    directory = OUT / "diagnosis"
    directory.mkdir(parents=True, exist_ok=True)
    ctx = context()
    results = {"renderer": ctx.info["GL_RENDERER"], "patch_axes": "x radial outward, y azimuthal prograde"}
    time = 48.0
    centers = {"r10": (10.0, 0.0), "r7": (7.0, 0.0)}
    for field in ("F", "F2", "F2-fine"):
        patches = Patches(ctx, FlowSettings(field=field), side=1024)
        entry = {}
        for label, center in centers.items():
            exact = patches.sample(center, 1.0, time)          # 0.001 r_g spacing
            wide = patches.sample(center, 4.0, time)           # 0.004 r_g spacing
            save_gray(directory / f"{field}-{label}-exact-1rg.png", exact, 0, 1)
            save_gray(directory / f"{field}-{label}-exact-4rg.png", wide, 0, 1)
            k, p = radial_spectrum(wide, 4.0 / 1024)
            entry[label] = {"bands_1rg": band_fractions(exact, 1.0 / 1024),
                            "bands_4rg": band_fractions(wide, 4.0 / 1024),
                            "spectrum_4rg": {"cycles_per_rg": k, "power_density": p},
                            "gradients_1rg": gradient_stats(exact, 1.0 / 1024),
                            "anisotropy": {f"{s}rg": structure_tensor(wide, 4.0 / 1024, s)
                                           for s in (0.05, 0.1, 0.2, 0.5)}}
        results[field] = entry
        patches.release()
    # Texture sampling against exact values for F2 on the same 1 r_g patch.
    patches = Patches(ctx, FlowSettings(field="F2"), side=1024)
    exact = patches.sample(centers["r10"], 1.0, time)
    patches.release()
    texture = {}
    for size in (2048, 4096, 8192):
        flow = FlowField(ctx, VERTEX, FlowSettings(field="F2", size=size), 6.0, 18.0)
        sampled = texture_patch(flow, centers["r10"], 1.0, 1024, time)
        flow.release()
        save_gray(directory / f"F2-r10-texture-{size}.png", sampled, 0, 1)
        error = sampled - exact
        bands_exact = band_fractions(exact, 1 / 1024)
        power_e, kx, ky = power2d(exact, 1 / 1024)
        power_t, _, _ = power2d(sampled, 1 / 1024)
        k = np.hypot(kx, ky)
        transfer = {}
        for name, (lo, hi) in BANDS.items():
            sel = (k >= max(lo, 1e-9)) & (k < hi)
            transfer[name] = float(power_t[sel].sum() / max(power_e[sel].sum(), 1e-30))
        texture[size] = {"texel_rg": 2.08 * 18 / size, "rms_error_over_sd": float(error.std() / exact.std()),
                         "max_abs_error": float(np.abs(error).max()), "power_transfer_by_band": transfer,
                         "exact_band_fractions": {n: v["variance_fraction"] for n, v in bands_exact.items()}}
    results["texture_sampling_F2_r10"] = texture
    ctx.release()
    (directory / "metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results


def footprint():
    """Pixel footprint on the disk in the review views, from the renderer's own LOD estimate."""
    sys.path.insert(0, str(TOOLS))
    from flow05_render import open_view, render_probes
    from flow06_render import poses
    directory = OUT / "diagnosis"
    directory.mkdir(parents=True, exist_ok=True)
    texel = 2.08 * 18 / 8192
    out = {"texel_rg_8192": texel, "note": "footprint = texel * 2^lod; lod 0 means <= one 8K texel"}
    items = poses()
    extra = ["--look", "cinematic", "--disk-flow", "F2", "--disk-flow-mapping", "C", "--disk-flow-diagnostics",
             "--disk-flow-size", "8192"]
    for name in ("close-disk", "cut-14rg", "face-on", "intermediate", "edge-on", "distant"):
        for tag, size in (("720p", (1280, 720)), ("4k", (3840, 2160))):
            view = open_view(items[name], extra, size)
            from flow06_render import set_pose
            set_pose(view, items[name], size, name)
            _, first, path = render_probes(view, size)
            view.wnd.close()
            disk = first[..., 3] > 0
            lod = path[..., 3][disk]
            fp = texel * np.exp2(lod)
            out[f"{name}-{tag}"] = {"disk_pixels": int(disk.sum()),
                                    "footprint_rg_p10_p50_p90": np.percentile(fp, [10, 50, 90]).tolist(),
                                    "fraction_below_8k_texel": float((lod <= 1e-6).mean()),
                                    "fraction_below_4k_texel": float((fp <= 2 * texel * 1.0001).mean()),
                                    "fraction_below_2k_texel": float((fp <= 4 * texel * 1.0001).mean())}
    (directory / "footprint.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    return out


def morphology_metrics(patches, time, centers):
    entry = {}
    images = {}
    for label, center in centers.items():
        exact = patches.sample(center, 1.0, time)
        wide = patches.sample(center, 4.0, time)
        images[label] = (wide, exact)
        entry[label] = {"bands_1rg": band_fractions(exact, 1.0 / 1024), "bands_4rg": band_fractions(wide, 4.0 / 1024),
                        "gradients_1rg": gradient_stats(exact, 1.0 / 1024),
                        "gradients_4rg": gradient_stats(wide, 4.0 / 1024),
                        "anisotropy": {f"{s}rg": structure_tensor(wide, 4.0 / 1024, s) for s in (0.05, 0.1, 0.2, 0.5)},
                        "mean": float(wide.mean()), "sd": float(wide.std()),
                        "saturated_fraction": float(((wide < 0.03) | (wide > 0.97)).mean())}
    return entry, images


def averaged(cases, tag, times=(48.0, 120.0)):
    """Ablation metrics averaged over three radii and two times (single patches vary a lot)."""
    directory = OUT / "static" / tag
    directory.mkdir(parents=True, exist_ok=True)
    ctx = context()
    centers = {"r7": (7.0, 0.0), "r10": (0.0, 10.0), "r14": (-14.0, 0.0)}
    rows = {}
    for name, settings in cases.items():
        patches = Patches(ctx, settings, side=1024)
        samples = []
        for time in times:
            entry, _ = morphology_metrics(patches, time, {k: v for k, v in centers.items() if k == "r7"} |
                                          {"r10": (10.0, 0.0), "r14": (14.0, 0.0)})
            samples += list(entry.values())
        patches.release()
        def mean(get):
            return float(np.mean([get(e) for e in samples]))
        rows[name] = {
            "fine_sd_0.2-0.067_over_0.19": mean(lambda e: np.sqrt(e["bands_1rg"]["0.2-0.067"]["variance"])) / 0.19,
            "fine_sd_0.067-0.03_over_0.19": mean(lambda e: np.sqrt(e["bands_1rg"]["0.067-0.03"]["variance"])) / 0.19,
            "fine_sd_below_0.03_over_0.19": mean(lambda e: np.sqrt(e["bands_1rg"]["lambda<0.03"]["variance"])) / 0.19,
            "fine_radial_over_azimuthal": mean(lambda e: e["bands_4rg"]["0.2-0.067"]["radial_over_azimuthal_power"]),
            "coherence_0.1rg": mean(lambda e: e["anisotropy"]["0.1rg"]["coherence_weighted"]),
            "coherence_0.5rg": mean(lambda e: e["anisotropy"]["0.5rg"]["coherence_weighted"]),
            "trailing_tilt_0.1rg": mean(lambda e: e["anisotropy"]["0.1rg"]["trailing_tilt_deg_weighted_median"]),
            "value_kurtosis": mean(lambda e: e["gradients_4rg"]["value_kurtosis"]),
            "value_skewness": mean(lambda e: e["gradients_4rg"]["value_skewness"]),
            "gradient_kurtosis_1rg": mean(lambda e: e["gradients_1rg"]["gradient_kurtosis"]),
            "saturated_fraction": mean(lambda e: e["saturated_fraction"]),
            "patch_sd": mean(lambda e: e["sd"]),
        }
    ctx.release()
    (directory / "averaged.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return rows


def static(cases, tag, time=48.0):
    """Static morphology of each case on exact patches, against unchanged F2."""
    from flow06_display import sheet
    directory = OUT / "static" / tag
    directory.mkdir(parents=True, exist_ok=True)
    ctx = context()
    centers = {"r7": (7.0, 0.0), "r10": (10.0, 0.0), "r14": (14.0, 0.0)}
    results, panels = {}, []
    for name, settings in cases.items():
        patches = Patches(ctx, settings, side=1024)
        entry, images = morphology_metrics(patches, time, centers)
        entry["calibration"] = {"gain": patches.flow.gain, **patches.flow.morph}
        results[name] = entry
        for label, (wide, exact) in images.items():
            save_gray(directory / f"{name}-{label}-4rg.png", wide, 0, 1)
            save_gray(directory / f"{name}-{label}-1rg.png", exact, 0, 1)
        patches.release()
        for label in ("r10",):
            panels.append((f"{name} | r=10 | 4 r_g", Image.open(directory / f"{name}-{label}-4rg.png")))
            panels.append((f"{name} | r=10 | 1 r_g", Image.open(directory / f"{name}-{label}-1rg.png")))
        panels.append((f"{name} | r=7 | 1 r_g", Image.open(directory / f"{name}-r7-1rg.png")))
    ctx.release()
    sheet(directory / "sheet.jpg", panels, columns=3, width=360)
    (directory / "metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return {name: summary_line(entry) for name, entry in results.items()}


def summary_line(entry):
    e = entry["r10"]
    return {"band_fractions_1rg": {k: round(v["variance_fraction"], 4) for k, v in e["bands_1rg"].items()},
            "fine_radial_over_azimuthal": round(e["bands_4rg"]["0.2-0.067"]["radial_over_azimuthal_power"], 2),
            "coherence_0.1": round(e["anisotropy"]["0.1rg"]["coherence_weighted"], 3),
            "tilt_0.1": round(e["anisotropy"]["0.1rg"]["trailing_tilt_deg_weighted_median"], 1),
            "kurtosis_4rg": round(e["gradients_4rg"]["value_kurtosis"], 2),
            "skew_4rg": round(e["gradients_4rg"]["value_skewness"], 2),
            "mean": round(e["mean"], 3), "sd": round(e["sd"], 3), "saturated": round(e["saturated_fraction"], 4)}


FIRST_PASS = {name: FlowSettings(field=name) for name in ("F2", "F2-fine", "K-grad", "K-ridge", "K-warp", "K-gabor", "L")}
SECOND_PASS = {"F2": FlowSettings(field="F2"), "L": FlowSettings(field="L"), "L2": FlowSettings(field="L2"),
               "L2-flat": FlowSettings(field="L2", morph=(("nest", 0, 0.0),)),
               "L2-M": FlowSettings(field="L2", morph=(("mix", 2, 0.8),)),
               "L2-N": FlowSettings(field="L2", morph=(("mix", 3, 0.04),)),
               "L2-x2": FlowSettings(field="L2", morph=(("mix", 0, 2.0), ("mix", 1, 2.0)))}
RIBBON = (("detail", 0, 0, 3.0), ("detail", 0, 1, 0.25), ("detail", 0, 2, 0.35), ("detail", 0, 3, 2.5),
          ("detail", 1, 0, 3.0), ("detail", 1, 1, 0.3), ("detail", 1, 2, 0.45), ("detail", 1, 3, 3.0))
THIRD_PASS = {"F2": FlowSettings(field="F2"), "L2": FlowSettings(field="L2"),
              "L3": FlowSettings(field="L2", morph=RIBBON + (("mix", 0, 0.7), ("mix", 1, 2.0), ("nest", 0, 0.5))),
              "L3-wide": FlowSettings(field="L2", morph=RIBBON + (("mix", 0, 0.7), ("mix", 1, 2.0), ("nest", 0, 0.5),
                                                                 ("shape", 0, 0, 0.11), ("deform", 0, 2, 0.3))),
              "L3-dense": FlowSettings(field="L2", morph=RIBBON + (("mix", 0, 0.7), ("mix", 1, 2.0), ("nest", 0, 0.3),
                                                                  ("rows", 1, 2, 4.0), ("rows", 1, 0, 0.018),
                                                                  ("rows", 1, 1, 220.0))),
              "L-fine-M": FlowSettings(field="L", morph=(("detail", 0, 0, 3.0), ("detail", 0, 1, 0.3),
                                                         ("detail", 0, 2, 0.45), ("detail", 0, 3, 3.0),
                                                         ("mix", 0, 2.0), ("mix", 2, 0.8),
                                                         ("shape", 0, 0, 0.018), ("shape", 0, 1, 0.15)))}
ABLATIONS = {
    "O": (), "no-meso": (("mix", 0, 0.0),), "no-fine": (("mix", 1, 0.0),), "no-nesting": (("nest", 0, 0.0),),
    "no-M": (("mix", 2, 0.0),), "no-cavities": (("nest", 2, 0.0),),
    "no-N": (("mix", 3, 0.0), ("life", 0, 2, 0.0), ("life", 1, 2, 0.0)),
    "spindle": (("detail", 0, 0, 1.0), ("detail", 0, 1, 0.0), ("detail", 0, 2, 0.0),
                ("detail", 1, 0, 1.0), ("detail", 1, 1, 0.0), ("detail", 1, 2, 0.0)),
    "no-offset-bands": (("define", "F2_REMOVE_OFFSET"),), "with-K-grad": (("define", "K_GRADIENT"),),
    "N0.04": (("mix", 3, 0.04),), "N0.15": (("mix", 3, 0.15),),
}
ABLATION_PASS = {"F2": FlowSettings(field="F2")} | {name: FlowSettings(field="O", morph=items)
                                                    for name, items in ABLATIONS.items()}
PASSES = {"first-pass": FIRST_PASS, "second-pass": SECOND_PASS, "third-pass": THIRD_PASS, "ablation": ABLATION_PASS}


def exact_sheet():
    """Matched exact-tracer patches, F2 against O, for the review bundle."""
    from flow06_display import sheet
    directory = OUT / "static" / "exact"
    directory.mkdir(parents=True, exist_ok=True)
    (OUT / "review-bundle").mkdir(parents=True, exist_ok=True)
    ctx = context()
    entries = []
    for name in ("F2", "O"):
        patches = Patches(ctx, FlowSettings(field=name), side=1024)
        for r, size in ((7, 4.0), (10, 4.0), (14, 4.0), (10, 1.0)):
            path = directory / f"{name}-r{r}-{size:g}rg.png"
            save_gray(path, patches.sample((float(r), 0.0), size, 48.0), 0, 1)
            entries.append((f"{name} | exact tracer | r={r} | {size:g} r_g", Image.open(path)))
        patches.release()
    ctx.release()
    sheet(OUT / "review-bundle" / "exact-patches.jpg", entries, columns=4, width=360)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("diagnose", "footprint", "static", "averaged", "exact"))
    parser.add_argument("--tag", default="first-pass")
    args = parser.parse_args()
    if args.stage == "exact":
        exact_sheet()
        return
    if args.stage == "averaged":
        rows = averaged(PASSES[args.tag], args.tag)
        for name, row in rows.items():
            print(f"{name:16s} " + " ".join(f"{k.split('_over')[0]}={v:.3f}" for k, v in row.items()))
        return
    if args.stage == "static":
        print(json.dumps(static(PASSES[args.tag], args.tag), indent=1))
        return
    print(json.dumps({"diagnose": diagnose, "footprint": footprint}[args.stage](), indent=1)[:6000])


if __name__ == "__main__":
    main()


def generation_ms(settings, repeats=5):
    """Median GPU time of one field generation (fragment pass only, mips excluded), after a warm-up."""
    ctx = context()
    flow = FlowField(ctx, VERTEX, settings, 6.0, 18.0)
    query = ctx.query(time=True)
    times = []
    for i in range(repeats + 1):
        flow.framebuffer.use()
        flow.program["flow_time"].value = 100.0 + i
        with query:
            flow.quad.render(mode=moderngl.TRIANGLES, vertices=3)
        ctx.finish()
        if i:
            times.append(query.elapsed * 1e-6)
    with query:
        flow.texture.build_mipmaps()
    ctx.finish()
    mips = query.elapsed * 1e-6
    flow.release()
    ctx.release()
    return float(np.median(times)), mips
