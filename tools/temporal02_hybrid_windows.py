"""TEMPORAL-01/02: offline hybrid candidates for the validation windows (composited from saved exact samples, so every
sub-sample has its own exact field). Pixels within 2 px of a source whose 4-sample mean luminance exceeds the threshold, and
which the range flag (tau 0.05) refined, take refine-t0.05-x8; the rest take the geometric band candidate geo-k2-x4.
Thresholds 1 and 10 (scene luminance). Writes <frame>-<region>-hybrid-b{1,10}.npy beside the window candidates and the
flagged fractions to hybrid-flagged.json. Note the in-engine hybrid tests the brightest base sample, not the mean.
Run from the project venv after temporal02_windows.py and temporal02_geoflag.py: python tools/temporal02_hybrid_windows.py"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import temporal as T  # noqa: E402

BASE = ROOT / "renders/refinements/TEMPORAL-01/02"


def dilate(m, k=2):
    out = m.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def main():
    stats = {}
    for w in sorted((BASE / "windows").iterdir()):
        rec = json.loads((w / "window.json").read_text())
        for reg in rec["crops"]:
            fractions = []
            for f in rec["frames"]:
                i = f["index"]
                e4 = np.load(w / f"{i}-{reg}-exact4.npy")
                r8 = np.load(w / f"{i}-{reg}-refine-t0.05-x8.npy")
                g4 = np.load(w / f"{i}-{reg}-geo-k2-x4.npy")
                for threshold in (1.0, 10.0):
                    bright = dilate(T.luminance(e4) > threshold) & (np.abs(r8 - e4).sum(-1) > 0)
                    np.save(w / f"{i}-{reg}-hybrid-b{int(threshold)}.npy", np.where(bright[..., None], r8, g4).astype(np.float32))
                    fractions.append((threshold, float(bright.mean())))
            stats[f"{w.name}/{reg}"] = {t: float(np.mean([v for u, v in fractions if u == t])) for t in (1.0, 10.0)}
    (BASE / "hybrid-flagged.json").write_text(json.dumps(stats, indent=1))
    for k, v in stats.items():
        print(k, {a: round(b, 4) for a, b in v.items()})


if __name__ == "__main__":
    main()
