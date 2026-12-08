"""DISK-01/08 track B: what makes O read as combed fibres, and B1-B3 against O.

population  brightness-weighted statistics of the live filaments, read from the
            per-timestamp records: current pitch from azimuth (birth tilt sheared by
            the flow over the filament's age), age in local orbits, sheared length.
patches     exact intrinsic patches (3 r_g, spacing 0.003 r_g) at r = 7, 10, 14 and
            t = 48, 120 s: fine-band coherence and trailing tilt (as iteration 07), the
            spread of local orientation between 0.5 r_g windows (orientation domains),
            the share of windows with low coherence (locally disrupted), and band detail.
sheet       matched patch images of every case.

Run from the project venv: python tools/flow08_morphology.py population|patches|sheet
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow05_metrics import blur  # noqa: E402
from flow06_display import sheet  # noqa: E402
from flow07_morph import Patches, band_fractions, context, save_gray  # noqa: E402
from cosmic_engine.flow import FlowSettings  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/08/morphology"
MESO_YOUNG = (("shape", 0, 1, 0.30), ("life", 0, 0, 0.35))   # shorter, younger meso filaments
WEAK_COUPLING = (("mix", 2, 0.45),)                            # weaker locking to the broad F2 bands
VARIANTS = {"O-fast": ("O-fast", ()), "O-B1": ("O-B1", ()), "O-B2": ("O-B2", ()), "O-B12": ("O-B12", ()),
            "O-B3": ("O-B3", ()), "O-Bm": ("O-fast", MESO_YOUNG), "O-Bc": ("O-fast", WEAK_COUPLING),
            "O-B12m": ("O-B12", MESO_YOUNG), "O-B12mc": ("O-B12", MESO_YOUNG + WEAK_COUPLING),
            "O-B": ("O-B", ()), "O-B-f4.2": ("O-B", (("mix", 1, 4.2),)), "O-B-f5": ("O-B", (("mix", 1, 5.0),))}
CASES = tuple(VARIANTS)


def settings(name, size):
    field, morph = VARIANTS[name]
    return FlowSettings(field=field, size=size, morph=morph)
CENTERS = ((7.0, 0.0), (10.0, 0.0), (14.0, 0.0))
TIMES = (48.0, 120.0)


class IndexedPatches(Patches):
    """Exact patches of indexed fields: records and index are prepared for each time."""

    def sample(self, center, size, time, angle=0.0, lagrangian_t0=-1.0):
        if self.flow.index is not None:
            self.flow.prepare(time)
            self.flow._bind_index()
        return super().sample(center, size, time, angle, lagrangian_t0)


def population(side=1024, time=48.0):
    """Live filaments of the fine and meso levels, from the records (no image involved)."""
    ctx = context()
    result = {}
    for name in CASES:
        patches = IndexedPatches(ctx, settings(name, side), side=64)
        flow = patches.flow
        flow.prepared = None
        flow.prepare(time)
        records = [np.frombuffer(t.read(alignment=1), np.float32).reshape(t.height, t.width, 4) for t in flow.records]
        params = flow.settings.filaments
        result[name] = {}
        for level, label in ((0, "meso"), (1, "fine")):
            geometry = flow.index_geometry[level]
            first, count = geometry["records"]
            offset = 0 if level == 0 else flow.index_geometry[0]["records"][1]
            width = geometry["cells"] * geometry["slots"]
            a, b, c, d = (r[offset:offset + count, :width] for r in records[:4])
            factor = records[4][offset:offset + count, :width, 0] if len(records) > 4 else np.ones(a.shape[:2])
            j = first + np.arange(count)[:, None] * np.ones((1, width))
            life_p = params["life"][level]
            dl = params["rows"][level][0]
            wj = 1.4 * (6.0 / np.maximum(6.0 * np.exp((j + 0.5) * dl), 6.0)) ** 1.5
            life = life_p[0] * 2 * np.pi / wj * (1 + life_p[1] * (2 * a[..., 1] - 1)) * factor
            generation = time / life + a[..., 2]
            phase = generation - d[..., 1]
            rc = a[..., 3]
            live = (d[..., 0] >= 0) & (rc > 6.0) & (rc < 18.0)
            age = phase * life
            omega = 1.4 * (6.0 / np.maximum(rc, 6.0)) ** 1.5
            shear = 1 + life_p[2] * (2 * b[..., 0] - 1)
            stretch = 1.5 * shear * omega * age
            sin_t, cos_t, half = b[..., 1], b[..., 2], b[..., 3]
            along_y = cos_t + stretch * sin_t
            pitch = np.degrees(np.arctan2(sin_t, along_y))
            length = 2 * half * np.hypot(sin_t, along_y)
            weight = (d[..., 0] * np.sin(np.pi * phase) ** 2 * length)[live]
            pitch, length, orbits = pitch[live], length[live], (omega * age / (2 * np.pi))[live]
            scale = rc[live] / 10.0

            def wq(values, qs=(10, 50, 90)):
                order = np.argsort(values)
                cumulative = np.cumsum(weight[order]) / weight.sum()
                return [float(values[order][np.searchsorted(cumulative, q / 100)]) for q in qs]
            result[name][label] = {
                "live": int(live.sum()),
                "pitch_deg_p10_p50_p90": wq(pitch),
                "pitch_share_above_15deg": float(weight[pitch > 15].sum() / weight.sum()),
                "pitch_share_below_6deg": float(weight[pitch < 6].sum() / weight.sum()),
                "age_orbits_p10_p50_p90": wq(orbits),
                "length_rg_at_r10_p10_p50_p90": wq(length / scale),
            }
        patches.release()
        print(name, json.dumps(result[name]), flush=True)
    ctx.release()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "population.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


def orientation(values, spacing, scale_rg=0.1, window_rg=0.5):
    """Local orientation statistics of the band near scale_rg, per window_rg window."""
    sigma = scale_rg / spacing
    band = blur(values, 0.25 * sigma) - blur(values, sigma)
    gx, gy = np.gradient(band)
    jxx, jyy, jxy = (blur(x, sigma) for x in (gx * gx, gy * gy, gx * gy))
    m = int(2 * sigma)
    jxx, jyy, jxy = (x[m:-m, m:-m] for x in (jxx, jyy, jxy))
    n = max(1, int(window_rg / spacing))
    rows = jxx.shape[0] // n
    windows = []
    for i in range(rows):
        for k in range(rows):
            sl = (slice(i * n, (i + 1) * n), slice(k * n, (k + 1) * n))
            sxx, syy, sxy = jxx[sl].sum(), jyy[sl].sum(), jxy[sl].sum()
            coherence = np.sqrt((sxx - syy) ** 2 + 4 * sxy ** 2) / max(sxx + syy, 1e-30)
            angle = 0.5 * np.degrees(np.arctan2(2 * sxy, sxx - syy))
            windows.append((angle, coherence, sxx + syy))
    angles, coherences, energy = (np.array(x) for x in zip(*windows))
    # Spread of the windows' dominant orientations (doubled-angle circular deviation).
    doubled = np.exp(2j * np.radians(angles))
    resultant = abs((doubled * energy).sum() / energy.sum())
    spread = np.degrees(0.5 * np.sqrt(-2 * np.log(max(resultant, 1e-9))))
    total = np.sqrt((jxx.sum() - jyy.sum()) ** 2 + 4 * jxy.sum() ** 2) / (jxx.sum() + jyy.sum())
    return {"coherence_patch": float(total),
            "window_orientation_spread_deg": float(spread),
            "window_tilt_deg_p10_p50_p90": np.percentile(angles, [10, 50, 90]).tolist(),
            "window_coherence_p10_p50": np.percentile(coherences, [10, 50]).tolist(),
            "share_windows_coherence_below_0.6": float((coherences < 0.6).mean())}


def patches(side=1024, size=3.0, names=CASES):
    ctx = context()
    spacing = size / side
    previous = OUT / "patches.json"
    result = json.loads(previous.read_text(encoding="utf-8")) if previous.exists() else {}
    for name in names:
        sampler = IndexedPatches(ctx, settings(name, 1024), side=side)
        entries = []
        for time in TIMES:
            for center in CENTERS:
                values = sampler.sample(center, size, time)
                entry = orientation(values, spacing)
                entry["bands"] = {k: v["variance"] ** 0.5 / 0.19 for k, v in band_fractions(values, spacing).items()}
                entries.append(entry)
                if time == 48.0:
                    OUT.mkdir(parents=True, exist_ok=True)
                    save_gray(OUT / f"{name}-r{int(center[0])}-t48.png", values, 0, 1)
        keys = [k for k in entries[0] if k != "bands" and not isinstance(entries[0][k], list)]
        result[name] = {k: float(np.mean([e[k] for e in entries])) for k in keys}
        result[name]["bands_sd_over_0.19"] = {k: float(np.mean([e["bands"][k] for e in entries]))
                                             for k in entries[0]["bands"]}
        result[name]["per_patch"] = entries
        sampler.release()
        print(name, {k: round(v, 3) for k, v in result[name].items() if isinstance(v, float)}, flush=True)
    ctx.release()
    (OUT / "patches.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    make_sheet()


def make_sheet(names=("O-fast", "O-B12", "O-Bm", "O-Bc", "O-B12m", "O-B12mc")):
    entries = [(f"{name} | r {r} | t 48", Image.open(OUT / f"{name}-r{r}-t48.png"))
               for r in (7, 10, 14) for name in names]
    sheet(OUT.parent / "morphology-patches.jpg", entries, columns=len(names), width=360)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("population", "patches", "sheet"))
    parser.add_argument("names", nargs="*")
    stage = parser.parse_args().stage
    if stage == "patches":
        import sys as _sys
        patches(names=tuple(_sys.argv[2:]) or ("O-Bm", "O-Bc", "O-B12m", "O-B12mc"))
    else:
        {"population": population, "sheet": make_sheet}[stage]()
