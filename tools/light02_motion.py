"""LIGHT-01/02 section 25: motion with per-pixel metrics.

Clips of 0.5 s at 60 FPS on the film clock (960 x 540, 65 degrees, the full D09-S1-R3 sample schedule, float32): ordinary
approach (14 r_g), close material view (8 r_g), photon sphere, horizon crossing, interior rear sky, film end. Configurations:
01 (sky02gs + D2) and the refined candidate (sky02ga, D5 with limb law, per-part g and radiance filtering, 29,225 K).
Per clip, on pixels brighter than 1e-3:
  second difference  |L(t-1) - 2 L(t) + L(t+1)| / (4 mean L): smooth motion cancels, flicker does not;
  chromaticity       the same on u'v';
  reference          five consecutive frames with 4 x the spatial samples: the production frames' error against them, and
                     its frame-to-frame change (numerical variation, with the genuine motion removed).
Run from the project venv: python tools/light02_motion.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/motion"
CLIPS = {"approach": ("cut-14rg", 0.0, 0.0), "close": ("close-disk", 0.0, -38.0), "photon-sphere": ("photon-sphere", 48.0, 4.0), "horizon": (239.75, 66.0, 5.0),
         "interior-rear": ("interior", 180.0, 0.0), "end": (299.5, 66.0, 5.0)}
CONFIGS = {"01": "01-D2-29k", "refined": "D5r-29k"}
LUMA = np.array([0.2126, 0.7152, 0.0722])
N, REF = 30, range(12, 17)


def uv(x):
    from cosmic_engine import spectral as S
    v = x @ S.SRGB_TO_XYZ.T
    d = np.maximum(v[..., 0] + 15 * v[..., 1] + 3 * v[..., 2], 1e-12)
    return np.stack([4 * v[..., 0] / d, 9 * v[..., 1] / d], -1)


def job(clip, cfg):
    from PIL import Image
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light02_render import CONFIGS as RC
    import light01_frequency as F
    s, yaw, pitch = CLIPS[clip]
    start = s if isinstance(s, float) else F.film_states()[s][0]
    base = dict(width=960, height=540, projection="perspective", fov=65.0, lens_footprint="point-strip", lens_disk="line-emission-exact", **RC[CONFIGS[cfg]])
    d = OUT / clip / cfg
    d.mkdir(parents=True, exist_ok=True)
    shot = Shot(clip, start, start + N / 60, yaw, pitch)

    def run(frames, **kw):
        r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], **base, **kw), "RTX 3050")
        out = []
        for k in frames:
            rgb, _ = r.render(start + k / 60, shot)
            if not kw:
                Image.fromarray(rgb).save(d / f"{k:03d}.png")
            out.append(r.scene_linear(start + k / 60, shot).astype(np.float32))
        r.close()
        return np.stack(out)
    x = run(range(N))
    y = x @ LUMA.astype(np.float32)
    m = y.mean(0) > 1e-3
    d2 = np.abs(y[:-2] - 2 * y[1:-1] + y[2:])[:, m] / (4 * y.mean(0)[m])
    c = uv(x)
    c2 = np.linalg.norm(c[:-2] - 2 * c[1:-1] + c[2:], axis=-1)[:, m] / 4
    f = y.mean((1, 2))
    res = dict(finite=bool(np.isfinite(x).all()), pixels=int(m.sum()), frame_mean=[float(f[0]), float(f[-1])], frame_step_max=float(np.abs(np.diff(f) / f[:-1]).max()) if f.min() > 0 else None,
               second_difference={k: float(np.percentile(d2, q)) for k, q in (("p50", 50), ("p95", 95), ("p99", 99))}, chroma_second_difference={k: float(np.percentile(c2, q)) for k, q in (("p50", 50), ("p95", 95), ("p99", 99))})
    z = run(REF, spatial_samples=4)
    yr = z @ LUMA.astype(np.float32)
    lit = m                                             # (of the whole clip); the reference needs pixels lit in its own frames
    m = lit & (yr.mean(0) > 1e-3)
    e = (y[list(REF)] - yr)[:, m] / yr.mean(0)[m]
    rd = np.abs(yr[:-2] - 2 * yr[1:-1] + yr[2:])[:, m] / (4 * yr.mean(0)[m])
    res["reference"] = dict(error_rms_median=float(np.median(np.sqrt((e ** 2).mean(0)))), error_p95=float(np.percentile(np.abs(e), 95)), error_mean=float(e.mean()),
                            error_change_p50=float(np.median(np.abs(np.diff(e, axis=0)))), error_change_p95=float(np.percentile(np.abs(np.diff(e, axis=0)), 95)),
                            reference_second_difference_p95=float(np.percentile(rd, 95)), production_second_difference_p95_same_frames=float(np.percentile(d2[list(REF)[0]: list(REF)[0] + 3][:, m[lit]], 95)))
    (d / "stats.json").write_text(json.dumps(res, indent=1))


def main():
    res = {}
    for clip in CLIPS:
        for cfg in CONFIGS:
            p = OUT / clip / cfg / "stats.json"
            if not p.exists():
                q = subprocess.run([sys.executable, __file__, "job", clip, cfg], capture_output=True, text=True)
                if not p.exists():
                    print("FAILED", clip, cfg, q.stderr[-1500:], flush=True); continue
            res[f"{clip} {cfg}"] = json.loads(p.read_text())
            print(clip, cfg, json.dumps(res[f"{clip} {cfg}"]), flush=True)
        a, b = (OUT / clip / c for c in CONFIGS)
        if (a / "029.png").exists() and (b / "029.png").exists():
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "60", "-i", str(a / "%03d.png"), "-framerate", "60", "-i", str(b / "%03d.png"),
                            "-filter_complex", "hstack=inputs=2", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(OUT / f"{clip}.mp4")], check=True)
    (OUT / "motion.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    job(*sys.argv[2:]) if len(sys.argv) > 1 else main()
