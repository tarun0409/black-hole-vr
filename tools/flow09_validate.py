"""DISK-01/09 five-minute validation of the selected field, O-BE-wide (O-B morphology with
the ±5 rows / ±9 cells search, split into broad and intermittent channels).

fields        the iteration 04-08 five-minute statistics (flow07_validate.run_field) on the
              broad channel: stationarity, saturation, pattern speed, comoving times,
              band modulation, diversity, inner-ring 60 Hz error and random-access replay.
              Seeds 42, 137, 917 at 2048² and 42 at 4096².
intermittent  per-second annulus mean, 99th percentile and top-10% share of the intermittent
              channel, for the same seeds, plus a replay check.

Pattern speed of both channels and regional contrast are in tracks/ (flow09_delivery.py
tracks); radial flux profiles over five minutes are in flux/ (flow09.py flux).
Run from the project venv: python tools/flow09_validate.py fields|intermittent
"""

from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import flow07_validate as v7  # noqa: E402
from flow06_display import record  # noqa: E402
from flow07_morph import VERTEX, context  # noqa: E402
from cosmic_engine.flow import FlowField, FlowSettings  # noqa: E402

OUT = TOOLS.parent / "renders/refinements/DISK-01/09"
v7.OUT = OUT
FIELD = "O-BE-wide"
RUNS = ((42, 2048), (137, 2048), (917, 2048), (42, 4096))


def fields():
    for seed, size in RUNS:
        v7.run_field(FIELD, seed, size)


def intermittent():
    results = {}
    for seed, size in RUNS[:3]:
        ctx = context()
        flow = FlowField(ctx, VERTEX, FlowSettings(field=FIELD, size=size, seed=seed), 6, 18)
        mask = flow.annulus_mask()
        series = []
        for t in range(301):
            flow.update(float(t))
            d = np.maximum(flow.read_split(0)[..., 1][mask], 0.0)
            ordered = np.sort(d)[::-1]
            series.append([t, float(d.mean()), float(np.percentile(d, 99)),
                           float(ordered[:len(ordered) // 10].sum() / max(ordered.sum(), 1e-12))])
        last = sha256(flow.texture.read(alignment=1)).hexdigest()
        flow.update(49.125)
        flow.update(300.0)
        replay = sha256(flow.texture.read(alignment=1)).hexdigest() == last
        s = np.array(series)
        results[f"{seed}-{size}"] = {
            "series_t_mean_p99_top10share": series,
            "mean_relative_sd": float(s[:, 1].std() / s[:, 1].mean()),
            "mean_last_over_first_minute": float(s[240:, 1].mean() / s[:60, 1].mean()),
            "p99_min_max": [float(s[:, 2].min()), float(s[:, 2].max())],
            "top10_share_min_max": [float(s[:, 3].min()), float(s[:, 3].max())],
            "random_access_replay_identical": replay}
        print(seed, size, {k: v for k, v in results[f"{seed}-{size}"].items() if not k.startswith("series")}, flush=True)
        flow.release()
        ctx.release()
    (OUT / "fields").mkdir(parents=True, exist_ok=True)
    record(OUT / "fields" / "intermittent.json", results)


if __name__ == "__main__":
    {"fields": fields, "intermittent": intermittent}[sys.argv[1]]()
