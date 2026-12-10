"""SKY-01/01 section 15: point-star flux through the lens with the catalogue sky.

1. Statistical flux (integrated flux, caustic magnification, near-critical integration, the unresolved mean):
   stars-only lensed equirectangular views (ring view "stars", geometry only) of the catalogue against the same view
   with every pixel given the resolved stars' mean radiance (sky_force_mean, the converged field). Lensing conserves
   surface brightness, so the two agree statistically everywhere if the kernels carry mu F; binned by the angular
   distance from the critical curve (where magnification and the strata change), the ratio of their sums is the
   flux bias (Poisson scatter of the stars aside). 4096 x 2048, economical configuration, three states.
2. Sub-pixel stability of one bright star's lensed images: the camera yawed by quarter-pixel steps (1024-pixel,
   20-degree perspective view centred on the star's primary image), the flux in windows around each image.
3. Identity under lensing: the same solo star's images at 2048 and 4096 wide (same positions).
Run from the project venv: python tools/sky01_flux.py [state ...]
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/SKY-01/01/flux"
STATES = ("cut-14rg", "photon-sphere", "horizon")
LUMA = np.array([0.2126, 0.7152, 0.0722])


def render(name, w, h, projection, fov, yaw, pitch, force_mean, solo, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    t = states()[name]
    cfg = replace(PRESETS["D09-S1-R3"], width=w, height=h, projection=projection, fov=fov, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model="sky01-geo", shutter_degrees=0.0, field_reuse="exact", ring_view="stars")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        r.view.sky.force_mean = bool(force_mean)
        r.view.sky.solo = int(solo)
        shot = Shot(name, t - 1.0, t + 1.0, yaw, pitch)
        r.render(t, shot)
        np.save(out, r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure))
        state = r.state(t)
        Path(str(out) + ".json").write_text(json.dumps(dict(observer_radius=state["observer_radius"])))
    finally:
        r.close()


def run(*a):
    subprocess.run([sys.executable, __file__, "--render", *map(str, a)], check=True)


def critical_distance(w, h, radius):
    """Angular distance (deg) of each equirectangular pixel from the critical curve (yaw 0: the hole at -z)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import ring02_orbit as orb
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
    lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    lo, la = np.meshgrid(lon, lat)
    alpha = np.arccos(np.clip(-np.cos(lo) * np.cos(la), -1, 1))      # from the outward radial (away from the hole)
    return np.degrees(alpha - orb.critical_alpha(radius))           # > 0 toward the shadow's side? sign by geometry


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "flux.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    from cosmic_engine import sky_catalogue as SC
    assets = SC.build()
    rec = assets.pos.reshape(-1, 4)
    near = rec[:, :3] @ np.array([0.0, 0.0, -1.0]) > np.cos(np.radians(25.0))
    idx = np.nonzero(near)[0]
    solo = int(idx[np.argmax(rec[idx, 3])])
    for name in names or STATES:
        entry = {}
        files = {}
        for tag, fm in (("stars", 0), ("mean", 1)):
            p = OUT / f"{name}-{tag}.npy"
            if not p.exists():
                run(name, 4096, 2048, "equirectangular", 60.0, 0.0, 0.0, fm, -1, p)
            files[tag] = p
        a = np.load(files["stars"]) @ LUMA
        b = np.load(files["mean"]) @ LUMA
        radius = json.loads(Path(str(files["stars"]) + ".json").read_text())["observer_radius"]
        dist = critical_distance(4096, 2048, radius)
        lat = (0.5 - (np.arange(2048) + 0.5) / 2048) * np.pi
        sa = np.cos(lat)[:, None] * np.ones((1, 4096))
        bins = [(-90, -10), (-10, -2), (-2, -0.5), (-0.5, -0.1), (-0.1, 0.0), (0.0, 0.1), (0.1, 0.5), (0.5, 2), (2, 10), (10, 180)]
        rows = {}
        for lo, hi in bins:
            m = (dist >= lo) & (dist < hi)
            if not m.any() or (b[m] * sa[m]).sum() <= 0:
                continue
            rows[f"{lo}..{hi} deg"] = dict(ratio=float((a[m] * sa[m]).sum() / (b[m] * sa[m]).sum()), pixels=int(m.sum()))
        entry["stars_over_mean_by_critical_distance"] = rows
        entry["stars_over_mean_whole_sky"] = float((a * sa).sum() / (b * sa).sum())
        # Solo star: images at 2048 and 4096 (identity), then sub-pixel stability around its primary image.
        for w in (2048, 4096):
            p = OUT / f"{name}-solo-{w}.npy"
            if not p.exists():
                run(name, w, w // 2, "equirectangular", 60.0, 0.0, 0.0, 0, solo, p)
        s2 = np.load(OUT / f"{name}-solo-2048.npy") @ LUMA
        s4 = np.load(OUT / f"{name}-solo-4096.npy") @ LUMA
        lat2 = (0.5 - (np.arange(1024) + 0.5) / 1024) * np.pi
        f2 = float((s2 * np.cos(lat2)[:, None]).sum() * (2 * np.pi / 2048) * (np.pi / 1024))
        f4 = float((s4 * np.cos(lat)[:, None]).sum() * (2 * np.pi / 4096) * (np.pi / 2048))
        y4, x4 = np.unravel_index(np.argmax(s4), s4.shape)
        y2, x2 = np.unravel_index(np.argmax(s2), s2.shape)
        entry["solo"] = dict(record=solo, flux_rel_to_catalogue_2048=f2 / float(rec[solo, 3]), flux_rel_to_catalogue_4096=f4 / float(rec[solo, 3]),
                             brightest_image_px_4096=[int(y4), int(x4)], brightest_image_px_2048_scaled=[int(2 * y2), int(2 * x2)])
        lon = ((x4 + 0.5) / 4096 - 0.5) * 360.0
        latd = (0.5 - (y4 + 0.5) / 2048) * 180.0
        step = 20.0 / 1024 / 4                                      # a quarter pixel of the 20-degree view (deg)
        fluxes = []
        for k in range(5):
            p = OUT / f"{name}-solo-sub{k}.npy"
            if not p.exists():
                run(name, 1024, 1024, "perspective", 20.0, lon + k * step, latd, 0, solo, p)
            img = np.load(p) @ LUMA
            fluxes.append(float(img.sum()))
        fl = np.array(fluxes)
        entry["solo"]["subpixel_flux_rel_spread"] = float(fl.std() / fl.mean())
        result[name] = entry
        path.write_text(json.dumps(result, indent=1))
        print(name, json.dumps(entry), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], int(a[1]), int(a[2]), a[3], float(a[4]), float(a[5]), float(a[6]), int(a[7]), int(a[8]), a[9])
    else:
        main(sys.argv[1:])
