"""DISK-01/08 five-minute and short temporal validation of the promising candidates.

Reuses the iteration 07 procedures (tools/flow07_validate.py) with outputs under the
iteration 08 folder, for O-B (track B) and O-BE (combined; its broad tracer channel),
plus the intermittent channel of O-BE: per-second annulus mean, 99th percentile and the
share carried by the top 10% of texels, to check that the emission split is stationary.

Run from the project venv: python tools/flow08_validate.py short|fields|intermittent
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import flow07_validate as v7  # noqa: E402
from flow06_display import record, sheet  # noqa: E402
from flow07_morph import VERTEX, context  # noqa: E402
from flow08_morphology import IndexedPatches  # noqa: E402

from cosmic_engine.flow import FlowField, FlowSettings  # noqa: E402

OUT = TOOLS.parent / "renders/refinements/DISK-01/08"
v7.OUT = OUT
v7.Patches = IndexedPatches


def fields():
    for seed in (42, 137, 917):
        v7.run_field("O-B", seed, 2048)
    v7.run_field("O-B", 42, 4096)
    for seed in (42, 137):
        v7.run_field("O-BE", seed, 2048)
    v7.run_field("O-fast", 42, 2048)   # reference statistics from the exact replica of O
    panels = []
    for directory in sorted((OUT / "fields").iterdir()):
        if (directory / "disk-0.png").exists():
            for t in (0, 120, 300):
                panels.append((f"{directory.name} | {t}s", Image.open(directory / f"disk-{t}.png")))
    sheet(OUT / "fields" / "field-evolution.jpg", panels, columns=3, width=260)


def intermittent(seed=42, size=2048):
    ctx = context()
    flow = FlowField(ctx, VERTEX, FlowSettings(field="O-BE", size=size, seed=seed), 6, 18)
    mask = flow.annulus_mask()
    series = []
    for t in range(301):
        flow.update(float(t))
        d = np.maximum(flow.read_split(0)[..., 1][mask], 0.0)
        ordered = np.sort(d)[::-1]
        series.append([t, float(d.mean()), float(np.percentile(d, 99)),
                       float(ordered[:len(ordered) // 10].sum() / max(ordered.sum(), 1e-12))])
    s = np.array(series)
    result = {"field": "O-BE", "seed": seed, "size": size, "series_t_mean_p99_top10share": series,
              "mean_relative_sd": float(s[:, 1].std() / s[:, 1].mean()),
              "mean_first_last_minute_ratio": float(s[240:, 1].mean() / s[:60, 1].mean()),
              "top10_share_min_max": [float(s[:, 3].min()), float(s[:, 3].max())]}
    record(OUT / "fields" / "intermittent-O-BE.json", result)
    print({k: v for k, v in result.items() if not k.startswith("series")})
    flow.release()
    ctx.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("short", "fields", "intermittent"))
    stage = parser.parse_args().stage
    if stage == "short":
        (OUT / "temporal").mkdir(parents=True, exist_ok=True)
        print(json.dumps(v7.short(fields=("O-fast", "O-B")), indent=1)[:3000])
    elif stage == "fields":
        fields()
    else:
        intermittent()
