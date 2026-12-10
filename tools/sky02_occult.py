"""SKY-01/02 section 17: deliberately difficult bright-source occultation, against a per-ray reference.

Method (as SKY-01/01's tools/sky01_occult.py): the sky light reaching the observer through the disk (ring view "sky":
sky radiance after the disk's transmission) in a 20-degree perspective field at the 8K pitch (425 x 425), against the
same field at 8x finer pitch (3400 x 3400) box-filtered back. At the fine pitch every sub-pixel's transmission is nearly
binary and its sky nearly a point value, so the reference integrates sky x transmission; the production pixel multiplies
a footprint-filtered sky by a footprint-filtered transmission.

Synthetic, controlled sources (cosmic_engine.sky_catalogue.assets_from_stars, packed exactly like the catalogue):
  bright   4,096 stars of equal flux, uniform on the sphere, all in the sky02 hybrid's explicit bright set: every image
           is a significant point source, many fall on the disk's inner edge, outer ramp, higher-order images and the
           critical curve in the fields below
  faint    60,000 stars, log-uniform over three decades of flux, with the hybrid disabled (bright_n = 0): the kernel and
           mean-map paths
  galaxy   the sky02 structured galaxy on the south side (SKY-01/01's placement), at the observer radius where its image
           is partly occulted by the disk (found by a scan), with no stars: a compact luminous core and structured disk
Fields: "inner" (the disk-image edge above the shadow: inner edge, higher orders, critical curve) and "outer" (the
primary image's outer ramp) from SKY-01/01's locator, at 14 r_g, the photon sphere and the horizon; the galaxy's own
field at its partial-occultation radius. Configurations: economical (point-strip + line-emission-exact) and development
(+ line-emission-xgt-exact), sky02 shaders, D09-S1-R3, shutter 0, exact field.
Metrics: field and edge-band (within 2 px of a disk boundary) flux bias of the transmitted sky, leakage where the
reference is dark behind the disk, and the consequence in the complete image: |production - reference| sky error over
the field's p99.5 complete radiance (disk + transmitted sky; the brightest disk light) at edge pixels (p50, p99, max).
Run from the project venv: python tools/sky02_occult.py
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/02/occult"
LOCATE = ROOT / "renders/refinements/SKY-01/01/occult"
STATES = ("cut-14rg", "photon-sphere", "horizon")
CONFIGS = {"economical": "line-emission-exact", "development": "line-emission-xgt-exact"}
N, K, FOV = 425, 8, 20.0
LUMA = np.array([0.2126, 0.7152, 0.0722])
SCAN = (28.0, 26.0, 25.0, 24.5, 24.0, 22.0)


def film_time(state):
    from lens02_frames import states
    from cosmic_engine.offline import InfallTimeline, RadialInfall, film_time_at_radius
    if state.startswith("t"):                    # an explicit film time (temporal tests)
        return float(state[1:])
    if state.startswith("r"):
        return film_time_at_radius(float(state[1:]), RadialInfall(60.0), InfallTimeline(300.0))
    return states()[state]


def case_assets(case, scale):
    from cosmic_engine import sky_catalogue as SC
    st = SC.preset("sky02")
    rng = np.random.default_rng(11 if case == "bright" else 12)
    if case == "galaxy":
        m = SC.model_catalogue(st)
        south = replace(st, gal_side=1.0, gal_offset_deg=18.0)      # SKY-01/01's placement
        src = SC.galaxy_sources_v2(south, SC.galactic_frame(st.centre_angle_deg), scale, m["dust_column_av"])
        return SC.assets_from_stars([[0.0, 1.0, 0.0]], [[0.0, 0.0, 0.0]], settings=st, sources=tuple(src))
    n = 4096 if case == "bright" else 60000
    d = rng.standard_normal((n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    # Realistic fluxes (the brightest real star after the presentation scale is about 3e-4): far brighter synthetic
    # stars overflow the half-float scene target at the reference's 8x finer pitch (peak radiance grows as 1/pitch^2).
    lum = np.full(n, 1e-5) if case == "bright" else 1e-5 * 10 ** rng.uniform(-3, 0, n)
    rgb = np.asarray(SC.chroma(5800.0))[None, :] * lum[:, None]
    return SC.assets_from_stars(d, rgb, settings=st if case == "bright" else replace(st, bright_n=0))


def render(state, config, view, yaw, pitch, size, case, out, projection="perspective", fov=FOV):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = film_time(state)
    cfg = replace(PRESETS["D09-S1-R3"], width=size, height=size if projection == "perspective" else size // 2, projection=projection,
                  fov=float(fov), lens_footprint="point-strip", lens_disk=CONFIGS[config], sky_model="sky02", shutter_degrees=0.0,
                  field_reuse="exact", ring_view=view)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        if case.split(":")[0] in ("star", "kstar"):  # one synthetic star (x,y,z,luminance): hybrid, or kernel path (kstar)
            from cosmic_engine import sky_catalogue as SC
            x, y, z, l = map(float, case.split(":")[1].split(","))
            st = SC.preset("sky02") if case.startswith("star") else replace(SC.preset("sky02"), bright_n=0)
            a = SC.assets_from_stars([[x, y, z]], [np.asarray(SC.chroma(5800.0)) * l], settings=st)
            r.view.sky.release()
            r.view.sky = a.upload(r.ctx)
        elif case != "catalogue":
            a = case_assets(case, r.view.sky.scale)
            r.view.sky.release()
            r.view.sky = a.upload(r.ctx)
        shot = Shot(state, t - 1.0, t + 1.0, yaw, pitch)
        r.render(t, shot)
        np.save(out, r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure))
    finally:
        r.close()


def run(*args):
    subprocess.run([sys.executable, __file__, "--render", *map(str, args)], check=True)


def star_fields(state):
    import sky01_occult as O
    O.OUT = LOCATE
    return O.fields(state)


def galaxy_field():
    """The radius at which the south-side galaxy is about half occulted, and its image direction there."""
    lat = (0.5 - (np.arange(512) + 0.5) / 512) * np.pi
    lon = ((np.arange(1024) + 0.5) / 1024 - 0.5) * 2 * np.pi
    lo, la = np.meshgrid(lon, lat)
    sa = np.cos(la) * (2 * np.pi / 1024) * (np.pi / 512)
    scan = {}
    for rad in (30.0,) + SCAN:
        p = OUT / f"scan-r{rad:g}.npy"
        if not p.exists():
            run(f"r{rad:g}", "economical", "sky", 0.0, 0.0, 1024, "galaxy", p, "equirectangular")
        g = np.load(p)[::-1] @ LUMA          # saved bottom-up by render(); rows top-down here
        f = float((g * sa).sum())
        w = g * sa
        v = np.array([(np.cos(la) * np.sin(lo) * w).sum(), (np.sin(la) * w).sum(), (-np.cos(la) * np.cos(lo) * w).sum()])
        scan[rad] = (f, v / max(np.linalg.norm(v), 1e-30))
    f30 = scan[30.0][0]
    rad = min(SCAN, key=lambda r: abs(scan[r][0] / f30 - 0.5))
    v = scan[rad][1]
    return rad, {r: s[0] / f30 for r, s in scan.items()}, (float(np.degrees(np.arctan2(v[0], -v[2]))), float(np.degrees(np.arcsin(v[1]))))


def metrics(files):
    load = lambda k: np.load(files[k]) @ LUMA
    down = lambda a: a.reshape(N, K, N, K).mean((1, 3))
    disk = load("refdisk")
    cover = (disk.reshape(N, K, N, K) > 1e-6).mean((1, 3))
    edge = (cover > 0.02) & (cover < 0.98)
    grown = edge.copy()
    for _ in range(2):
        grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
    p, r = load("prod"), down(load("ref"))
    complete = down(disk) + r
    # Relative to the field's bright complete radiance (p99.5: disk light), so dark pixels do not inflate it.
    err = np.abs(p - r) / max(np.percentile(complete, 99.5), 1e-30)
    lit = complete > 0
    e = dict(field_flux_bias=float(p.sum() / max(r.sum(), 1e-30) - 1),
             edge_flux_bias=float(p[grown].sum() / max(r[grown].sum(), 1e-30) - 1),
             edge_share_of_sky_flux=float(r[grown].sum() / max(r.sum(), 1e-30)),
             leak_where_reference_dark=float(p[grown & (r < 1e-4 * max(r.max(), 1e-30))].sum() / max(r[grown].sum(), 1e-30)),
             complete_image_edge_error_over_p995_p50_p99_max=[float(x) for x in np.percentile(err[grown & lit], [50, 99, 100])] if (grown & lit).any() else None,
             edge_pixels=int(grown.sum()), covered_fraction=float(cover.mean()))
    return e, p, r, down(disk)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "occult.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    jobs = []
    for state in STATES:
        for field, (yaw, pitch) in star_fields(state).items():
            jobs += [(state, field, yaw, pitch, case) for case in ("bright", "faint")]
    rad, scan, (gy, gp) = galaxy_field()
    result["galaxy_scan_relative_to_30rg"] = {f"{r:g}": v for r, v in scan.items()}
    result["galaxy_radius"] = rad
    jobs.append((f"r{rad:g}", "galaxy", gy, gp, "galaxy"))
    sheet = []
    for state, field, yaw, pitch, case in jobs:
        for config in CONFIGS:
            files = {}
            for tag, size, view, c in (("prod", N, "sky", case), ("ref", N * K, "sky", case), ("refdisk", N * K, "disk", "catalogue")):
                name = f"{state}-{field}-{config}-{'disk' if tag == 'refdisk' else case + '-' + tag}.npy"
                p = OUT / name
                if not p.exists():
                    run(state, config, view, yaw, pitch, size, c, p)
                files[tag] = p
            e, prod, ref, disk = metrics(files)
            result[f"{state} {field} {case} {config}"] = e
            print(state, field, case, config, json.dumps({k: (round(v, 4) if isinstance(v, float) else ([round(x, 4) for x in v] if isinstance(v, list) else v)) for k, v in e.items()}), flush=True)
            if config == "economical":
                sheet.append((f"{state} {field} {case}", prod, ref, disk))
            path.write_text(json.dumps(result, indent=1))
    contact(sheet)


def contact(rows):
    from PIL import Image, ImageDraw
    tiles = []
    for label, prod, ref, disk in rows:
        s = max(np.percentile(ref + disk, 99.5), 1e-30)
        enc = lambda a: (np.clip(a / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
        diff = np.abs(prod - ref) / s
        row = [enc(prod + disk), enc(ref + disk), (np.clip(diff * 4, 0, 1) ** 0.5 * 255).astype(np.uint8)]
        t = Image.new("L", (3 * 212 + 8, 230), 30)
        for k, a in enumerate(row):
            t.paste(Image.fromarray(a).resize((212, 212), Image.LANCZOS), (k * 214, 18))
        ImageDraw.Draw(t).text((3, 2), f"{label}: production | reference | |error| x4 (complete-image scale)", fill=230)
        tiles.append(t)
    s = Image.new("L", (tiles[0].width, len(tiles) * 232), 10)
    for k, t in enumerate(tiles):
        s.paste(t, (0, k * 232))
    s.save(OUT / "occult-sheet.png")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], a[1], a[2], float(a[3]), float(a[4]), int(a[5]), a[6], a[7], *(a[8:10]))
    else:
        main()
