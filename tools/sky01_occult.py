"""SKY-01/01 section 17: sky/disk compositing against a per-ray reference.

The sky light that reaches the observer through the disk (ring view "sky": diffuse and stars after the disk's
transmission) is rendered in a 20-degree perspective field at the 8K pitch (425 x 425) by the production
configuration, and at 8x finer pitch (3400 x 3400) box-filtered back to 425 x 425 as the reference. At the fine
pitch every sub-pixel's disk transmission is nearly binary and its sky nearly a point value, so the reference
integrates sky x transmission correctly; the production pixel multiplies a footprint-filtered sky by a
footprint-filtered transmission (and, in the graded band, the parent footprint's sky by the sub-samples' mean
transmission). Fields (chosen automatically from a low-resolution disk view):
  inner   the disk-image edge nearest the top of the shadow (critical curve, inner boundary, higher orders)
  outer   the primary image's outer edge near 45 degrees azimuth (stars crossing the edge, the soft outer ramp)
Configurations: economical (point-strip + line-emission-exact) and development (+ line-emission-xgt-exact), both
with the SKY-01 catalogue sky, D09-S1-R3 (2 x 2 spatial samples), shutter 0, exact field.
Metrics: field flux bias of the transmitted sky (missing or leaked light; the point-spread shape conserves flux),
pixel errors at disk-edge pixels (within 2 px of a disk-light boundary) and elsewhere (the latter measures only
the coarse/fine kernel-shape difference), leakage where the reference is dark behind the disk.
Run from the project venv: python tools/sky01_occult.py [state ...]
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/SKY-01/01/occult"
STATES = ("cut-14rg", "photon-sphere", "horizon")
CONFIGS = {"economical": "line-emission-exact", "development": "line-emission-xgt-exact"}
N, K, FOV = 425, 8, 20.0
LUMA = np.array([0.2126, 0.7152, 0.0722])


def film_time(name):
    from lens02_frames import states
    return states()[name]


def render(name, config, view, yaw, pitch, size, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = film_time(name)
    cfg = replace(PRESETS["D09-S1-R3"], width=size, height=size, projection="perspective", fov=FOV, lens_footprint="point-strip",
                  lens_disk=CONFIGS[config], sky_model="sky01", shutter_degrees=0.0, field_reuse="exact", ring_view=view)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot(name, t - 1.0, t + 1.0, yaw, pitch)
        r.render(t, shot)
        np.save(out, r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure))
    finally:
        r.close()


def fields(name):
    """Field centres (yaw, pitch degrees) from a 1024 x 512 equirectangular disk-light view."""
    path = OUT / f"{name}-locate.npy"
    if not path.exists():
        from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
        t = film_time(name)
        cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=512, lens_footprint="point-strip", lens_disk="line-emission-exact",
                      sky_model="sky01", shutter_degrees=0.0, field_reuse="exact", ring_view="disk", spatial_samples=1)
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            r.render(t, Shot(name, t - 1, t + 1, 0.0, 0.0))
            np.save(path, r.scene_linear(t, Shot(name, t - 1, t + 1, 0.0, 0.0)))
        finally:
            r.close()
    lum = np.load(path) @ LUMA
    on = lum > 0.02 * np.percentile(lum[lum > 0], 90)
    edge = on & ~(np.roll(on, 1, 0) & np.roll(on, -1, 0) & np.roll(on, 1, 1) & np.roll(on, -1, 1))
    ys, xs = np.nonzero(edge)
    lon = ((xs + 0.5) / 1024 - 0.5) * 360.0
    lat = (0.5 - (ys + 0.5) / 512) * 180.0
    top = np.argmin(np.hypot(lon, lat - 25.0) + 100 * (lat < 0))        # above the shadow
    side = np.argmin(np.hypot(np.abs(lon) - 45.0, lat - 5.0))
    return {"inner": (float(lon[top]), float(lat[top])), "outer": (float(lon[side]), float(lat[side]))}


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "occult.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    for name in names or STATES:
        if not (OUT / f"{name}-locate.npy").exists():
            subprocess.run([sys.executable, __file__, "--locate", name], check=True)
        f = fields(name)
        entry = {"fields": f}
        for field, (yaw, pitch) in f.items():
            for config in CONFIGS:
                files = {}
                for tag, size, view in (("diffuse", N, "diffuse"), ("refdiffuse", N * K, "diffuse"), ("stars", N, "stars"),
                                        ("refstars", N * K, "stars"), ("refdisk", N * K, "disk")):
                    p = OUT / f"{name}-{field}-{config}-{tag}.npy"
                    if not p.exists():
                        subprocess.run([sys.executable, __file__, "--render", name, config, view, str(yaw), str(pitch), str(size), str(p)],
                                       check=True)
                    files[tag] = p
                load = lambda k: np.load(files[k]) @ LUMA
                down = lambda a: a.reshape(N, K, N, K).mean((1, 3))
                disk = load("refdisk").reshape(N, K, N, K)
                cover = (disk > 1e-6).mean((1, 3))
                edge = (cover > 0.02) & (cover < 0.98)
                grown = edge.copy()
                for _ in range(2):
                    grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
                e = {}
                # Diffuse light: smooth, so per-pixel errors measure compositing directly.
                pd, rd = load("diffuse"), down(load("refdiffuse"))
                lit = rd > 0.02 * np.percentile(rd, 99)
                rel = (pd - rd) / np.maximum(rd, 1e-30)
                e["diffuse_field_flux_bias"] = float(pd.sum() / rd.sum() - 1)
                e["diffuse_edge_flux_bias"] = float(pd[grown].sum() / rd[grown].sum() - 1)
                e["diffuse_edge_rel_p50_p95_p99"] = [float(x) for x in np.percentile(np.abs(rel[grown & lit]), [50, 95, 99])]
                e["diffuse_other_rel_p50_p95_p99"] = [float(x) for x in np.percentile(np.abs(rel[~grown & lit]), [50, 95, 99])]
                e["diffuse_edge_leak_where_reference_dark"] = float(pd[grown & (rd < 1e-3 * rd.max())].sum() / max(rd[grown].sum(), 1e-30))
                # Stars: flux over regions (the kernel shape conserves flux).
                ps, rs = load("stars"), down(load("refstars"))
                e["stars_field_flux_bias"] = float(ps.sum() / rs.sum() - 1)
                e["stars_edge_flux_bias"] = float(ps[grown].sum() / max(rs[grown].sum(), 1e-30) - 1)
                e["edge_pixels"] = int(grown.sum())
                e["covered_fraction"] = float(cover.mean())
                entry[f"{field} {config}"] = e
                print(name, field, config, json.dumps({k: (round(v, 4) if isinstance(v, float) else ([round(x, 4) for x in v] if isinstance(v, list) else v)) for k, v in e.items()}), flush=True)
        result[name] = entry
        path.write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], a[1], a[2], float(a[3]), float(a[4]), int(a[5]), a[6])
    elif len(sys.argv) > 1 and sys.argv[1] == "--locate":
        fields(sys.argv[2])
    else:
        main(sys.argv[1:])
