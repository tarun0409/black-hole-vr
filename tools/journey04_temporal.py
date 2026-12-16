"""JOURNEY-01/04 section 6: the temporal sample schedule on real consecutive frames, and the residual it leaves (RTX 3050).

log      (CPU) the sample count of every stored frame from the renderer's own rule: the frames where it changes, and its radii
windows  consecutive stored frames on both sides of each change, plus a lateral interior view, against 64 temporal samples with the same spatial samples
         and exposure: residual over the sphere and in named regions, its first and second differences in time, and the step of the
         residual across the change
outer    the worst outer tile (tools/journey04_d3.py) at native 8K, 4 against 64 temporal samples, three consecutive frames
Small spatial sizes are diagnostics (4096 x 2048); full spatial convergence and the boundary pass's time reuse stay open for I10.
Output: renders/refinements/JOURNEY-01/04/temporal/. Run: python tools/journey04_temporal.py log|windows|outer"""
import json
import sys

import numpy as np

from journey04_state import L, OUT, Study, save_json

PATH = OUT / "temporal"


def log():
    with Study("crop", width=512) as s:
        n = np.array([s.r.samples_at(k / 60) for k in range(s.last_frame + 1)])
        change = np.nonzero(np.diff(n))[0] + 1
        out = {"strong_time_s": s.r.strong_time, "ramp_s": s.cfg.ramp_seconds, "changes": [{"last_frame_before": int(k - 1), "first_frame_after": int(k), "t": k / 60, "radius": s.r.state(k / 60)["observer_radius"], "from": int(n[k - 1]), "to": int(n[k])} for k in change],
               "frames_at": {str(v): int((n == v).sum()) for v in np.unique(n)}, "frame_at_5rg": s.at_radius(5.0)["frames"],
               "boundary_samples": {str(v): int(v * max(1, s.cfg.boundary_total // v)) for v in np.unique(n)}}
    print(json.dumps(out, indent=1))
    save_json(PATH / "log.json", out)


def stats(a, b, w=None):
    """Residual of a against b over frames (n, h, w) in display codes."""
    e = a - b
    w = np.ones(a.shape[1:]) if w is None else np.broadcast_to(w, a.shape[1:]) / w.mean()
    rms = lambda x: float(np.sqrt((x ** 2 * w).mean()))
    return {"rms": rms(e), "p999": float(np.percentile(np.abs(e), 99.9)), "max": float(np.abs(e).max()), "rms_per_frame": [rms(x) for x in e], "first_difference_rms": rms(np.diff(e, axis=0)), "second_difference_rms": rms(np.diff(e, 2, axis=0)) if len(e) > 2 else None,
            "mean_code_residual_per_frame": [float((x * w).mean()) for x in e], "real_first_difference_rms": rms(np.diff(b, axis=0))}


def run(times, width, dense, cut=None, variant="crop"):
    ch = dict(temporal_samples=64, strong_samples=64, boundary_total=64) if dense else {}
    out, n = [], []
    with Study(variant, width=width, **ch) as s:
        for t in times:
            img, meta = s.eight(t)
            if cut:
                img = img[cut[1]:cut[1] + 600, cut[0]:cut[0] + 600]
            out.append(img.astype(np.float32) @ L)
            n.append([meta["temporal_samples"], meta["timing"].get("refine_samples")])
    return np.stack(out), n


def windows():
    changes = json.loads((PATH / "log.json").read_text())["changes"]
    W, H = 4096, 2048
    sets = {f"{c['from']} to {c['to']} samples": [k / 60 for k in range(c["first_frame_after"] - 3, c["first_frame_after"] + 3)] for c in changes}
    with Study("crop", width=512) as s:
        k5, k1 = s.at_radius(5.0)["frames"][1], s.at_radius(1.25)["frames"][0]
    sets["across 5 r_g"] = [k / 60 for k in range(k5 - 2, k5 + 2)]
    sets["interior 1.25 r_g"] = [k / 60 for k in range(k1, k1 + 3)]
    weight = np.cos((0.5 - (np.arange(H) + 0.5) / H) * np.pi)[:, None]
    column = lambda yaw: int((yaw / 360 + 0.5) * W)
    regions = {"lateral 90 deg view, right": np.s_[:, H // 4:3 * H // 4, column(45):column(135)], "disk below": np.s_[:, int(0.7 * H):int(0.95 * H), column(-45):column(45)],
               "ring and edge, forward": np.s_[:, H // 4:3 * H // 4, column(-50):column(50)]}
    res = {}
    for name, times in sets.items():
        a, n = run(times, W, False)
        b, _ = run(times, W, True)
        res[name] = {"frames": [round(t * 60) for t in times], "samples_base_and_boundary": n, "sphere": stats(a, b, weight), **{r: stats(a[q], b[q]) for r, q in regions.items()}}
        print(name, n, {r: {k: round(v, 4) if isinstance(v, float) else [round(x, 4) for x in v] for k, v in q.items() if v is not None} for r, q in res[name].items() if isinstance(q, dict)}, flush=True)
        save_json(PATH / "windows.json", res)


def outer():
    worst = json.loads((OUT / "d3/still.json").read_text())["worst_tiles_190"][0]
    cut = (worst["x0"], worst["y0"])
    with Study("crop", width=512) as s:
        k = s.at_radius(190.0)["frames"][0]
    times = [q / 60 for q in range(k, k + 3)]
    a, n = run(times, 7680, False, cut)
    b, m = run(times, 7680, True, cut)
    out = {"tile": cut, "frames": [round(t * 60) for t in times], "samples": n, "reference": m, **stats(a, b)}
    print(out)
    save_json(PATH / "outer.json", out)


if __name__ == "__main__":
    {"log": log, "windows": windows, "outer": outer}[sys.argv[1]]()
