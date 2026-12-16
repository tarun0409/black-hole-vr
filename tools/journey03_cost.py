"""JOURNEY-01/03 section 27: production-cost estimate per schedule, from measured 8K frame times along the actual timeline (CPU).

Render time: the 8K states of film/perf-C200.json interpolated in ln r within each temporal-sample regime (4 above 5 r_g, 8 for one
second, 16 below), summed over every frame at 60 fps. Stages other than rendering: per-frame costs measured in TEMPORAL-01/03.
Master size: measured (film/master-size.json) at journey states where present, else TEMPORAL-01/03's 29.2 MB, labelled.
Output: renders/refinements/JOURNEY-01/03/cost/cost.json. Run: python tools/journey03_cost.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine.journey import SCHEDULES, PacedTimeline  # noqa: E402

BASE = ROOT / "renders/refinements/JOURNEY-01/03"
# TEMPORAL-01/03, seconds per 8K frame: packing + hashing and FFV1 writing (0.47-0.54 + 0.13-0.17), first full verification (2.11-2.19),
# x265 CRF 12 (0.70 distant, 0.90 strong field), delivery content check (22-24 h for 18,000 frames)
STAGES = {"packing, hashing and lossless writing": 0.655, "initial master verification": 2.15, "delivery encoding": 0.80, "delivery content check": 4.6}
PARTS = {"scene": ("scene_s",), "material (fields)": ("field_s",), "boundary refinement": ("refine_field_s", "refine_composite_s", "refine_flag_s", "refine_s"), "display": ("display_s",), "readback": ("readback_s",)}


def main():
    (BASE / "cost").mkdir(parents=True, exist_ok=True)
    perf = json.loads((BASE / "film/perf-C200.json").read_text())["states"]
    R = np.array([float(k) for k in perf])
    n = np.array([v["temporal_samples"] for v in perf.values()])
    total = np.array([v["frame_s"] for v in perf.values()])
    part = {k: np.array([sum(v["timing"].get(x, 0.0) for x in xs) for v in perf.values()]) for k, xs in PARTS.items()}
    size_file = BASE / "film/master-size.json"
    sizes = json.loads(size_file.read_text()) if size_file.exists() else None
    out = {"first_frame_raw_s": float(list(perf.values())[0]["frame_s"]), "schedules": {}}
    for name, (dur, beats) in SCHEDULES.items():
        tl = PacedTimeline(dur, beats)
        t = np.arange(0, round(dur * 60)) / 60
        r = np.array([tl.radius_at(x) for x in t])
        strong = r < 5
        mid = ~strong & (np.interp(-5.0, -r, t) - t < 1.0)
        def along(v):
            f = lambda q: np.interp(-np.log(r), -np.log(R[q]), v[q])
            return np.where(strong, f(n == 16), np.where(mid, 1.5 * f(n == 4), f(n == 4)))
        frames = len(t)
        hours = {"rendering": float(along(total).sum() / 3600)}
        split = {k: float(along(v).sum() / 3600) for k, v in part.items()}
        hours.update({k: frames * v / 3600 for k, v in STAGES.items()}, **{"final assembly": 0.2})
        mb = np.interp(-np.log(r), -np.log([float(k) for k in sizes]), list(sizes.values())) if sizes else np.full(frames, 29.2)
        out["schedules"][name] = row = {"frames": frames, "strong_frames": int(strong.sum()), "hours": hours, "rendering_parts_h": {**split, "unattributed (accumulation, CPU)": hours["rendering"] - sum(split.values())},
                                        "total_h": sum(hours.values()), "mean_frame_s": hours["rendering"] * 3600 / frames, "masters_gb": float(mb.sum() / 1000), "master_mb_source": "measured" if sizes else "assumed 29.2",
                                        "bounded_retention_gb": float(np.sort(np.convolve(mb, np.ones(180), "valid"))[-1] / 1000), "delivery_gb": dur * 170e6 / 8 / 1e9}
        print(f"{name}: {frames} frames ({row['strong_frames']} at 16 samples), render {hours['rendering']:.0f} h (" + ", ".join(f"{k} {v:.0f}" for k, v in row["rendering_parts_h"].items())
              + f"), other {row['total_h']-hours['rendering']:.0f} h, total {row['total_h']:.0f} h | masters {row['masters_gb']:.0f} GB ({row['master_mb_source']}), bounded batch {row['bounded_retention_gb']:.1f} GB, delivery about {row['delivery_gb']:.0f} GB")
    (BASE / "cost/cost.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
