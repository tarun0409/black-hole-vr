"""DISK-01/05 intrinsic structure analysis of the F family (resolution versus genuine detail).

Generates each field with the production generator at 2K, 4K and 8K, then measures:
  * the radially averaged power spectrum of a fixed disk patch in cycles per r_g,
    so added resolution can be separated from added structure;
  * structure-tensor coherence, a measure of how strongly aligned (hair-like) the
    field is, and the alignment of its dominant direction with the orbit;
  * the spread of local properties across the disk (structural diversity).
"""

import argparse
from importlib.resources import files
import json
from pathlib import Path
import sys

import moderngl
import numpy as np
from PIL import Image, ImageDraw

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from flow05_metrics import blur  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/05/intrinsic"
FIELDS = ("B", "F-short", "F-0.40", "F-0.48", "F", "F-long", "F2")
CENTRE, PATCH_RG = (9.6, -7.2), 9.36   # the iteration 03/04 native crop, in r_g
TIME = 120.0


def generate(ctx, field, size, time=TIME, seed=42):
    from cosmic_engine.flow import FlowField, FlowSettings
    vertex = files("cosmic_engine").joinpath("shaders", "preview.vert").read_text(encoding="utf-8")
    flow = FlowField(ctx, vertex, FlowSettings(field=field, size=size, seed=seed), 6.0, 18.0)
    flow.update(time, force=True)
    data = flow.read(0)
    extent = flow.extent
    flow.release()
    return data, extent


def patch(data, extent, centre=CENTRE, width=PATCH_RG):
    n = data.shape[0]
    scale = n / extent
    cx, cy = (np.array(centre) / extent + 0.5) * n
    half = int(round(width * scale / 2))
    return data[int(cy) - half:int(cy) + half, int(cx) - half:int(cx) + half], scale


def spectrum(values, pixels_per_rg):
    """Radially averaged power per unit frequency, in cycles per r_g."""
    n = values.shape[0]
    window = np.outer(np.hanning(n), np.hanning(n))
    f = np.fft.fftshift(np.fft.fft2((values - values.mean()) * window))
    power = np.abs(f) ** 2 / (window ** 2).sum()
    k = np.fft.fftshift(np.fft.fftfreq(n)) * pixels_per_rg
    radius = np.hypot(k[None, :], k[:, None])
    edges = np.geomspace(0.1, pixels_per_rg / 2, 40)
    index = np.digitize(radius, edges)
    centres, values_out = [], []
    for i in range(1, len(edges)):
        sel = index == i
        if sel.any():
            centres.append(float(np.sqrt(edges[i - 1] * edges[i])))
            values_out.append(float(power[sel].mean()))
    total = power.sum()
    beyond = {f">{c} cycles/r_g": float(power[radius > c].sum() / total) for c in (2, 5, 10, 20)}
    return centres, values_out, beyond


def structure_tensor(values, pixels_per_rg, smoothing_rg=0.15):
    gy, gx = np.gradient(values.astype(np.float64))
    sigma = smoothing_rg * pixels_per_rg
    jxx, jyy, jxy = blur(gx * gx, sigma), blur(gy * gy, sigma), blur(gx * gy, sigma)
    trace = jxx + jyy
    delta = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2)
    coherence = delta / np.maximum(trace, 1e-12)
    # Direction of least change (the streak direction) is perpendicular to the main gradient.
    gradient_angle = 0.5 * np.arctan2(2 * jxy, jxx - jyy)
    return coherence, gradient_angle + np.pi / 2


def orbit_alignment(angle, extent, n, region):
    """|cos| between the streak direction and the local azimuth (1 = concentric streaks)."""
    (y0, y1), (x0, x1) = region
    c = (np.arange(n) + 0.5) / n * extent - extent / 2
    x, y = np.meshgrid(c[x0:x1], c[y0:y1])
    azimuth = np.arctan2(y, x) + np.pi / 2
    return np.abs(np.cos(angle - azimuth))


def diversity(data, extent, pixels_per_rg, patches=48):
    """Local properties in polar patches over 7-17 r_g and their spread across the disk."""
    rows = []
    rng = np.random.default_rng(1)
    for _ in range(patches):
        r = np.sqrt(rng.uniform(7.5 ** 2, 16 ** 2))
        theta = rng.uniform(0, 2 * np.pi)
        values, scale = patch(data, extent, (r * np.cos(theta), r * np.sin(theta)), 1.6)
        coherence, angle = structure_tensor(values, scale)
        n = data.shape[0]
        cx, cy = ((np.array([r * np.cos(theta), r * np.sin(theta)]) / extent + 0.5) * n).astype(int)
        half = values.shape[0] // 2
        alignment = orbit_alignment(angle, extent, n, ((cy - half, cy - half + values.shape[0]),
                                                       (cx - half, cx - half + values.shape[1])))
        rows.append({"radius": float(r), "sd": float(values.std()), "coherence": float(coherence.mean()),
                     "alignment": float(alignment.mean()),
                     "dark_fraction": float((values < 0.25).mean()), "bright_fraction": float((values > 0.75).mean())})
    summary = {}
    for key in ("sd", "coherence", "alignment", "dark_fraction", "bright_fraction"):
        v = np.array([row[key] for row in rows])
        summary[key] = {"mean": float(v.mean()), "spread_sd": float(v.std()),
                        "cv": float(v.std() / max(abs(v.mean()), 1e-9))}
    return summary


def chart(path, series, title):
    from summarize_flow04 import chart as draw_chart
    draw_chart(path, title, "Radially averaged power of a 9.36 r_g disk patch · seed 42 · t = 120 s · log axes",
               series, "Spatial frequency (cycles per r_g)", "Power", log_y=True, log_x=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    ctx = moderngl.create_standalone_context(require=330)
    if "RTX 3050" not in ctx.info["GL_RENDERER"]:
        raise SystemExit("RTX 3050 required")
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"renderer": ctx.info["GL_RENDERER"], "time_s": TIME, "patch_rg": PATCH_RG, "centre_rg": CENTRE,
              "resolution": {}, "fields": {}}
    # Resolution: one field at three texture sizes over the same disk patch.
    resolution_series = []
    crops = []
    for size in (2048, 4096, 8192):
        data, extent = generate(ctx, "F", size)
        values, scale = patch(data, extent)
        k, p, beyond = spectrum(values, scale)
        report["resolution"][str(size)] = {"pixels_per_rg": scale, "nyquist_cycles_per_rg": scale / 2,
                                           "power_fraction_beyond": beyond}
        resolution_series.append((f"F {size} px", list(zip(k, p))))
        crop = Image.fromarray((np.clip(values, 0, 1) * 255).astype(np.uint8)[::-1])
        crops.append(crop.resize((480, 480), Image.Resampling.LANCZOS if size > 2048 else Image.Resampling.BICUBIC))
    chart(args.out / "spectrum-resolution.png", resolution_series, "F at 2K, 4K and 8K: same disk patch")
    sheet = Image.new("RGB", (3 * 484, 504), (17, 18, 23))
    draw = ImageDraw.Draw(sheet)
    for i, (crop, size) in enumerate(zip(crops, (2048, 4096, 8192), strict=True)):
        sheet.paste(crop.convert("RGB"), (484 * i, 0))
        draw.text((484 * i + 6, 484), f"F | {size} px texture | same 9.36 r_g patch shown at 480 px", fill="white")
    sheet.save(args.out / "resolution-patches.png")
    field_series = []
    for field in FIELDS:
        data, extent = generate(ctx, field, 2048)
        values, scale = patch(data, extent)
        k, p, beyond = spectrum(values, scale)
        coherence, angle = structure_tensor(values, scale)
        n = data.shape[0]
        cx, cy = ((np.array(CENTRE) / extent + 0.5) * n).astype(int)
        half = values.shape[0] // 2
        alignment = orbit_alignment(angle, extent, n, ((cy - half, cy - half + values.shape[0]),
                                                       (cx - half, cx - half + values.shape[1])))
        report["fields"][field] = {"power_fraction_beyond": beyond, "coherence_mean": float(coherence.mean()),
                                   "orbit_alignment_mean": float(alignment.mean()),
                                   "diversity": diversity(data, extent, scale)}
        if field in ("F-short", "F", "F-long", "F2"):
            field_series.append((field, list(zip(k, p))))
    chart(args.out / "spectrum-fields.png", field_series, "Spectra of the F family at 2K")
    (args.out / "intrinsic.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v["power_fraction_beyond"] for k, v in report["resolution"].items()}, indent=1))
    for field, row in report["fields"].items():
        print(field, {k: round(v, 3) for k, v in row["power_fraction_beyond"].items()},
              "coherence", round(row["coherence_mean"], 3), "alignment", round(row["orbit_alignment_mean"], 3),
              {k: round(v["cv"], 3) for k, v in row["diversity"].items()})


if __name__ == "__main__":
    main()
