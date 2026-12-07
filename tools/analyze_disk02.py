"""Re-evaluate the cinematic display stages on captured RTX linear RGB."""

from array import array
import json
from pathlib import Path

from disk_diagnostics import percentiles


ROOT = Path(__file__).resolve().parent.parent / "renders/refinements/DISK-01/02/diagnostics"
LUMA = (0.2126, 0.7152, 0.0722)


def luminance(rgb):
    return sum(value * weight for value, weight in zip(rgb, LUMA, strict=True))


def smoothstep(low, high, value):
    t = min(1.0, max(0.0, (value - low) / (high - low)))
    return t * t * (3.0 - 2.0 * t)


def measure_stages(run: Path) -> dict:
    capture = json.loads((run / "manifest.json").read_text(encoding="utf-8"))["captures"]["close-disk"]
    diagnostic = capture["diagnostics"]
    raw = diagnostic["raw_hdr"]
    width, height = raw["width"], raw["height"]
    rgb = array("f")
    with (run / "close-disk-diagnostics" / raw["file"]).open("rb") as source:
        rgb.fromfile(source, width * height * 4)
    values = {name: [] for name in ("linear_hdr", "grade_without_bloom", "tone_map_without_bloom")}
    for y in range(height):
        if not 0.72 <= 1.0 - (y + 0.5) / height < 0.94:
            continue
        for x in range(width):
            if not 0.36 <= (x + 0.5) / width < 0.51:
                continue
            offset = (y * width + x) * 4
            color = rgb[offset:offset + 3]
            brightness = luminance(color)
            mix = smoothstep(0.015, 0.55, brightness)
            graded = [
                value * (shadow + (highlight - shadow) * mix) * 0.82
                for value, shadow, highlight in zip(color, (0.88, 0.96, 1.08), (1.035, 1.01, 0.96), strict=True)
            ]
            peak = max(graded)
            shoulder = max(0.0, peak - 0.37)
            mapped = min(peak, 0.37) + shoulder / (1.0 + shoulder / 0.63)
            desaturation = 0.20 * smoothstep(0.6, 0.98, mapped)
            result = [
                channel * mapped / max(peak, 1e-6) * (1.0 - desaturation) + mapped * desaturation
                for channel in graded
            ]
            values["linear_hdr"].append(brightness)
            values["grade_without_bloom"].append(luminance(graded))
            values["tone_map_without_bloom"].append(luminance(result))
    stages = {name: percentiles(samples) for name, samples in values.items()}
    stages["actual_display"] = diagnostic["sweep"]["+0"]["inspection_crop"]
    return stages


if __name__ == "__main__":
    report = {name: measure_stages(ROOT / name) for name in ("i01-conservative", "i01-cinematic", "e-neutral")}
    result = json.dumps(report, indent=2) + "\n"
    (ROOT / "display-stage-analysis.json").write_text(result, encoding="utf-8")
    print(result)
