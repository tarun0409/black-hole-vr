"""Final-display detail of every still on one shared disk mask (DISK-01/05).

Legacy has no tracer probe, but its disk geometry is identical to the F variants
(same coverage and lensing; only emission differs). The analysed mask therefore
comes from the V1 probe and is applied unchanged to every 720p still."""

import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from flow05_metrics import DetailAnalyzer, luminance, relative_contrast, srgb_to_linear  # noqa: E402
from flow05_render import OUT, PRESETS  # noqa: E402

ORDER = ("V0-legacy", "V4-legacy-ev-1", "V1-F-A", "V2-F-B", "V2-F-C", "V2-F-Cr", "V2-F-D", "V4-F-C-loglin",
         "V4-F-Cr-ev-1", "V5-Fshort-Cr-ev-1", "V5-F048-Cr-ev-1", "V5-Flong-Cr-ev-1", "V6-F2-A", "V6-F2-Cr",
         "V6-F2-Cr-ev-1")


def main():
    stills = OUT / "stills" / "720p"
    report = {}
    lines = ["# DISK-01 / 05 · final-display detail on a shared disk mask", "",
             "720p finals. Mask: disk pixels of the V1 probe (identical geometry for every variant). Detail is the "
             "RMS band-pass of sRGB code-value luma in the 0-1, 1-2 and 2-4 px bands; contrast is p05-p95 relative "
             "contrast of decoded linear luminance.", "",
             "| Variant | " + " | ".join(PRESETS) + " |", "| --- |" + " --- |" * len(PRESETS)]
    analyzers = {}
    for preset in PRESETS:
        probe = np.load(OUT / "stages/720p/V1-F-A" / f"{preset}-stages" / "probes-f16.npz")
        mask = (probe["first"][..., 3].astype(np.float32) > 0) & probe["covered"]
        analyzers[preset] = (mask, DetailAnalyzer(mask, {}))
    for variant in ORDER:
        if not (stills / variant).exists():
            continue
        cells = []
        report[variant] = {}
        for preset in PRESETS:
            path = stills / variant / f"{preset}.png"
            if not path.exists():
                cells.append("—")
                continue
            rgb = np.asarray(Image.open(path).convert("RGB"))
            mask, analyzer = analyzers[preset]
            bands = analyzer.spectrum(luminance(rgb.astype(np.float64)))
            contrast = relative_contrast(luminance(srgb_to_linear(rgb)), mask)
            report[variant][preset] = {"detail_code_values": [b["rms"] for b in bands], "contrast": contrast,
                                       "mean_code_luma": float(luminance(rgb.astype(np.float64))[mask].mean())}
            cells.append(" / ".join(f"{b['rms']:.1f}" for b in bands[:3]))
        lines.append(f"| {variant} | " + " | ".join(cells) + " |")
    lines += ["", "Mean disk luma (code values), for brightness context:", "",
              "| Variant | " + " | ".join(PRESETS) + " |", "| --- |" + " ---: |" * len(PRESETS)]
    for variant, rows in report.items():
        lines.append(f"| {variant} | " + " | ".join(f"{rows[p]['mean_code_luma']:.0f}" if p in rows else "—"
                                                    for p in PRESETS) + " |")
    (OUT / "final-detail.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "final-detail.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
