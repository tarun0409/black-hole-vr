"""Measure image-space motion in the saved RTX flow clips, without a GL context."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def main():
    root = Path(__file__).resolve().parents[1] / "renders/refinements/DISK-01/03"
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    extent = manifest["half_extent_rg"]
    inner, outer = manifest["radii_rg"]
    cases = manifest["cases"]
    sheet = Image.new("RGB", (3 * 256, len(cases) * 280))
    labels = ImageDraw.Draw(sheet)
    results = {}
    for row, (name, case) in enumerate(cases.items()):
        ticks = np.asarray(case["motion_frames_30hz"])
        with Image.open(root / name / "motion.gif") as clip:
            width, height = clip.size
            assert clip.n_frames == len(ticks) and width == height
            frames = []
            for index, tick in enumerate(ticks):
                clip.seek(index)
                frames.append(np.asarray(clip.convert("L"), dtype=float))
                indices = (0, len(ticks) // 2, len(ticks) - 1)
                if index in indices:
                    x, y = indices.index(index) * 256, row * 280
                    sheet.paste(clip.convert("RGB").resize((256, 256)), (x, y))
                    labels.text((x + 5, y + 259), f"{name}   t = {tick * manifest['dt_s']:.2f}s")
        data = np.stack(frames)
        py, px = np.indices((height, width))
        scale = width / (2 * extent)
        center = (width - 1) / 2
        x, y = (px - center) / scale, (center - py) / scale
        radius = np.hypot(x, y)
        mask = (radius > inner + 0.3) & (radius < outer - 0.5)
        adjacent = np.abs(np.diff(data, axis=0))[:, mask].mean(axis=1)
        results[name] = {"adjacent_mean_abs_delta_range_u8": [adjacent.min(), adjacent.max()]}
        if name == "B-shear":
            intervals = np.diff(ticks)
            assert np.all(intervals == intervals[0])
            dt = intervals[0] * manifest["dt_s"]
            speeds = {"stationary": 0.0, "rigid_at_mid_radius": 1.4 * (inner / ((inner + outer)/2))**1.5,
                      "differential": 1.4 * (inner / radius[mask])**1.5}
            errors = {}
            for label, speed in speeds.items():
                angle = -speed * dt
                u = center + scale * (x[mask]*np.cos(angle) - y[mask]*np.sin(angle))
                v = center - scale * (y[mask]*np.cos(angle) + x[mask]*np.sin(angle))
                i, j = u.astype(int), v.astype(int)
                s, t = u-i, v-j
                before = data[:-1]
                predicted = ((1-t) * ((1-s)*before[:, j, i] + s*before[:, j, i+1])
                             + t * ((1-s)*before[:, j+1, i] + s*before[:, j+1, i+1]))
                errors[label] = float(np.abs(predicted - data[1:, mask]).mean())
            results[name]["one_frame_prediction_mean_abs_error_u8"] = errors
    sheet.save(root / "motion-comparison.png")
    (root / "motion-analysis.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
