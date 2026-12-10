"""SKY-01/02 section 9: the neighbour galaxy along the actual observer trajectory.

States along the film: 60, 40, 30, 20, 14, 8 r_g, 4.9 r_g, the photon-sphere vicinity, the horizon, 1 r_g, the film end.
At each, the galaxy's lensed images alone: ring view "diffuse" (sky02-geo: geometry only, no frequency factors) with the
extended sources minus the same without them, equirectangular 2048 x 1024, economical configuration (so the disk's
occultation applies). Images are connected regions above 2% of the peak; per image: flux relative to the unlensed
galaxy (magnification; the unlensed flux from the same render of a distant observer's view is replaced by the analytic
integral of the source field on the sphere, computed from the harness), direction from the hole (deg), elongation (axis
ratio of the second moments, which for a lensed extended source is the stretch) and orientation of the long axis.
Normal-presentation views (sky02g, frequency factors on, 50-degree perspective centred on the brightest image) and the
equirectangular image maps form the sequence sheet.
Run from the project venv: python tools/sky02_galaxy_path.py
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/02/galaxy_path"
RADII = (60.0, 40.0, 30.0, 20.0, 14.0, 8.0, 4.9)
NAMED = ("photon-sphere", "horizon", "interior", "end")
LUMA = np.array([0.2126, 0.7152, 0.0722])
W, H = 2048, 1024


def film_time(state):
    from lens02_frames import states
    from cosmic_engine.offline import InfallTimeline, RadialInfall, film_time_at_radius
    if state == "end":
        return 300.0
    if state in NAMED:
        return states()[state]
    return film_time_at_radius(float(state), RadialInfall(60.0), InfallTimeline(300.0))


VARIANT = {}      # SkySettings overrides for the galaxy (alternative placements), set by --variant


def render(state, mode, out, yaw=0.0, pitch=0.0):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import sky_catalogue as SC
    t = film_time(state)
    if mode in ("with", "without"):
        cfg = replace(PRESETS["D09-S1-R3"], width=W, height=H, lens_footprint="point-strip", lens_disk="line-emission-exact",
                      sky_model="sky02-geo", shutter_degrees=0.0, field_reuse="exact", ring_view="diffuse")
    else:
        cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=1024, projection="perspective", fov=50.0, lens_footprint="point-strip",
                      lens_disk="line-emission-exact", sky_model="sky02g")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        if VARIANT:
            st = replace(SC.preset("sky02"), **VARIANT)
            m = SC.model_catalogue(st)
            r.view.sky.sources = tuple(SC.galaxy_sources_v2(st, SC.galactic_frame(st.centre_angle_deg), r.view.sky.scale, m["dust_column_av"]))
        if mode == "without":
            r.view.sky.sources = ()
        shot = Shot(str(state), t - 1.0, t + 1.0, yaw, pitch)
        rgb, _ = r.render(t, shot)
        if mode in ("with", "without"):
            np.save(out, (r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure)) @ LUMA)
            Path(str(out) + ".json").write_text(json.dumps(dict(observer_radius=float(r.state(t)["observer_radius"]))))
        else:
            Image.fromarray(rgb).save(out)
    finally:
        r.close()


def unlensed_flux():
    """The galaxy's flux on the sphere without lensing (scene units, luminance), from the harness at 4096 x 2048."""
    from cosmic_engine import sky_catalogue as SC
    import sky01_gpu as G
    a = SC.build(replace(SC.preset("sky02"), **VARIANT))
    sky = G.CatalogueSky(a, (4096, 2048), defines=G.SKY02_DEFINES)
    try:
        img, _ = sky.render(3)
    finally:
        sky.close()
    return float(((img @ LUMA) * G.equirect_solid_angle(4096, 2048)).sum()), [float(x) for x in a.sources[0]["centre"]]


def components(mask):
    lab = np.zeros(mask.shape, np.int32)
    n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, (x + dx) % mask.shape[1]
                if 0 <= yy < mask.shape[0] and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
    return lab, n


def main():
    global OUT
    if VARIANT:
        OUT = OUT.parent / ("galaxy_path-" + "-".join(f"{k}{v:g}" for k, v in VARIANT.items()))
    OUT.mkdir(parents=True, exist_ok=True)
    f0, centre = unlensed_flux()
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    sa = (np.cos(lat) * (2 * np.pi / W) * (np.pi / H))[:, None]
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi
    lo, la = np.meshgrid(lon, lat)
    dirs = np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)
    result = dict(unlensed_flux=f0, source_angle_from_hole_deg=float(np.degrees(np.arccos(-centre[2]))))
    states = [f"{r:g}" for r in RADII] + list(NAMED)
    tiles = []
    for state in states:
        files = {}
        for mode in ("with", "without"):
            p = OUT / f"{state}-{mode}.npy"
            if not p.exists():
                subprocess.run([sys.executable, __file__, *VARIANT_ARGS, "--render", state, mode, str(p)], check=True)
            files[mode] = np.load(p)[::-1]      # saved bottom-up (render() flips scene_linear); rows top-down here
        radius = json.loads(Path(str(OUT / f"{state}-with.npy") + ".json").read_text())["observer_radius"]
        gal = np.maximum(files["with"] - files["without"], 0.0)
        images = []
        if gal.max() > 0:
            lab, n = components(gal > 0.02 * gal.max())
            for k in range(1, n + 1):
                m = lab == k
                f = float((gal * sa)[m].sum())
                if f < 1e-3 * f0:
                    continue
                w = (gal * sa)[m]
                v = (dirs[m] * w[:, None]).sum(0); v /= np.linalg.norm(v)
                # Second moments in the image's tangent plane.
                e1 = np.cross(v, [0.0, 1.0, 0.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(v, e1)
                x, y = dirs[m] @ e1, dirs[m] @ e2
                cxx, cyy, cxy = (w * x * x).sum() / w.sum(), (w * y * y).sum() / w.sum(), (w * x * y).sum() / w.sum()
                cxx -= ((w * x).sum() / w.sum()) ** 2; cyy -= ((w * y).sum() / w.sum()) ** 2; cxy -= (w * x).sum() * (w * y).sum() / w.sum() ** 2
                ev = np.linalg.eigvalsh(np.array([[cxx, cxy], [cxy, cyy]]))
                images.append(dict(magnification=f / f0, deg_from_hole=float(np.degrees(np.arccos(np.clip(-v[2], -1, 1)))),
                                   direction=v.tolist(), elongation=float(np.sqrt(max(ev[1], 1e-30) / max(ev[0], 1e-30))),
                                   orientation_deg=float(np.degrees(0.5 * np.arctan2(2 * cxy, cxx - cyy))), pixels=int(m.sum())))
        images.sort(key=lambda e: -e["magnification"])
        result[state] = dict(observer_radius=radius, total_magnification=float((gal * sa).sum() / f0), images=images[:4])
        print(state, f"r={radius:.2f}", "total %.3f" % result[state]["total_magnification"],
              [(round(i["magnification"], 3), round(i["deg_from_hole"], 1), round(i["elongation"], 2)) for i in images[:3]], flush=True)
        # Normal presentation view centred on the brightest image.
        if images:
            v = images[0]["direction"]
            yaw, pitch = float(np.degrees(np.arctan2(v[0], -v[2]))), float(np.degrees(np.arcsin(v[1])))
            p = OUT / f"{state}-view.png"
            if not p.exists():
                subprocess.run([sys.executable, __file__, *VARIANT_ARGS, "--render", state, "view", str(p), str(yaw), str(pitch)], check=True)
            view = Image.open(p).convert("RGB").resize((384, 384), Image.LANCZOS)
        else:
            view = Image.new("RGB", (384, 384))
        amap = (np.clip(gal / max(gal.max(), 1e-30), 0, 1) ** 0.4 * 255).astype(np.uint8)
        amap = Image.fromarray(np.stack([amap] * 3, -1)).resize((768, 384), Image.LANCZOS)
        tile = Image.new("RGB", (768 + 384 + 6, 384), (40, 40, 40))
        tile.paste(amap, (0, 0)); tile.paste(view, (774, 0))
        ImageDraw.Draw(tile).text((4, 4), f"{state}: r = {radius:.2f}, total magnification {result[state]['total_magnification']:.2f}", fill=(240, 240, 240))
        tiles.append(tile)
    sheet = Image.new("RGB", (tiles[0].width, len(tiles) * 390), (20, 20, 20))
    for k, t in enumerate(tiles):
        sheet.paste(t, (0, k * 390))
    sheet.save(OUT / "galaxy-path.jpg", quality=88)
    (OUT / "galaxy_path.json").write_text(json.dumps(result, indent=1))


VARIANT_ARGS = []
if __name__ == "__main__":
    while len(sys.argv) > 2 and sys.argv[1] == "--variant":
        k, v = sys.argv[2].split("=")
        VARIANT[k] = float(v)
        VARIANT_ARGS += ["--variant", sys.argv[2]]
        del sys.argv[1:3]
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], a[1], a[2], *(float(x) for x in a[3:5]))
    else:
        main()
