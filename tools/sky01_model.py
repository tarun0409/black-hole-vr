"""SKY-01/01 experiments S1-S4 on the CPU: generate, validate and preview the population-model sky.

Variants (one catalogue and diffuse map each, renders/refinements/SKY-01/01/model/<variant>.npz):
  S1   the model's apparent-brightness distribution, colours and counts, with directions made isotropic
       (each star's direction redrawn uniformly; its V, Teff and A_V kept): brightness and colour alone
  S3   the galaxy model without dust (structure: thin/thick disk, halo, bulge)
  S3d  with the smooth dust layer only
  S4   with the clumpy dust field (the full model); the unresolved light is S4's diffuse map
Validation: whole-sky counts N(<V) against the anchors (about 5,000 at V < 6 and 380,000 at V < 10; Gaia DR3's
1.81e9 sources to G about 20.7 for the faint-end slope), log N slope, the naked-eye type mix, counts against
galactic latitude, colours (equivalent CCT), the resolved/unresolved split of the light.
Previews: equirectangular 4096 x 2048 in the renderer's frame (galactic frame rotated by GALACTIC_FRAME), stars
splatted flux-conservingly (bilinear point splat), diffuse map added, one exposure for all variants.
Run from the project venv: python tools/sky01_model.py [variant ...]
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_model as S  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/01/model"
V_LIM = 11.0
SEED = 7
W, H = 4096, 2048


def galactic_frame():
    """Rotation taking galactic vectors to the renderer's world frame: the galactic north pole is S0's band
    normal; the galactic centre lies in the plane 40 degrees from the black hole's direction (-z)."""
    north = np.array([0.28, 0.92, 0.18]); north /= np.linalg.norm(north)
    bh = np.array([0.0, 0.0, -1.0])
    c = bh - (bh @ north) * north; c /= np.linalg.norm(c)
    side = np.cross(north, c)
    a = np.radians(40.0)
    centre = np.cos(a) * c + np.sin(a) * side
    y = np.cross(north, centre)
    return np.stack([centre, y, north], 1)          # columns: galactic x, y, z in world coordinates


def world_to_equirect(d):
    """The renderer's equirectangular mapping (scene_ray inverse) for camera right +x, up +y, forward -z."""
    lon = np.arctan2(d[..., 0], -d[..., 2])
    lat = np.arcsin(np.clip(d[..., 1], -1, 1))
    return (lon / (2 * np.pi) + 0.5) * W, (0.5 - lat / np.pi) * H    # x right, y down (image rows)


def splat(directions, rgb):
    """Flux-conserving bilinear point splat into radiance (flux per pixel solid angle)."""
    x, y = world_to_equirect(directions)
    x0 = np.floor(x - 0.5).astype(int); y0 = np.floor(y - 0.5).astype(int)
    fx = x - 0.5 - x0; fy = y - 0.5 - y0
    img = np.zeros((H, W, 3))
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        xi = (x0 + dx) % W; yi = np.clip(y0 + dy, 0, H - 1)
        for c in range(3):
            np.add.at(img[:, :, c], (yi, xi), w * rgb[:, c])
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    sa = np.cos(lat) * (2 * np.pi / W) * (np.pi / H)
    return img / sa[:, None, None]


def diffuse_to_world(diffuse, frame):
    """Resample the galactic equirectangular diffuse map onto the renderer's equirectangular frame (bilinear)."""
    hd, wd, _ = diffuse.shape
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    world = np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)
    g = world @ frame                                  # galactic components
    b = np.arcsin(np.clip(g[..., 2], -1, 1)); l = np.arctan2(g[..., 1], g[..., 0]) % (2 * np.pi)
    u = l / (2 * np.pi) * wd - 0.5; v = (0.5 - b / np.pi) * hd - 0.5
    u0 = np.floor(u).astype(int); v0 = np.floor(v).astype(int); fu = (u - u0)[..., None]; fv = (v - v0)[..., None]
    v0c, v1c = np.clip(v0, 0, hd - 1), np.clip(v0 + 1, 0, hd - 1)
    u0w, u1w = u0 % wd, (u0 + 1) % wd
    return ((1 - fv) * ((1 - fu) * diffuse[v0c, u0w] + fu * diffuse[v0c, u1w]) + fv * ((1 - fu) * diffuse[v1c, u0w] + fu * diffuse[v1c, u1w]))


def tonemap(x, exposure):
    x = np.maximum(x * exposure, 0)
    return (np.clip((x / (1 + x)) ** (1 / 2.2), 0, 1) * 255).astype(np.uint8)


def cct(rgb):
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = rgb @ m.T; s = xyz.sum(1); x, y = xyz[:, 0] / s, xyz[:, 1] / s
    n = (x - 0.3320) / (0.1858 - y)
    return 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33


def run(variant):
    OUT.mkdir(parents=True, exist_ok=True)
    began = time.perf_counter()
    if variant in ("S1", "S4"):
        model = S.SkyModel(seed=SEED, clumpy_dust=True)
    elif variant == "S3":
        model = S.SkyModel(S.Galaxy(dust_av_per_kpc=0.0), seed=SEED, clumpy_dust=False)
    elif variant == "S3d":
        model = S.SkyModel(seed=SEED, clumpy_dust=False)
    cat, diffuse, extra = S.generate(model, v_lim=V_LIM, n_lat=256, n_lon=512, diffuse_shape=(512, 1024),
                                     progress=lambda m: print(variant, m, flush=True))
    gen_s = time.perf_counter() - began
    direction = cat.direction.copy()
    if variant == "S1":
        rng = np.random.default_rng(SEED + 100)
        z = rng.uniform(-1, 1, direction.shape[0]); phi = rng.uniform(0, 2 * np.pi, direction.shape[0])
        direction = np.stack([np.sqrt(1 - z * z) * np.cos(phi), np.sqrt(1 - z * z) * np.sin(phi), z], 1)
        diffuse = np.broadcast_to(diffuse.mean((0, 1), keepdims=True) if True else diffuse, diffuse.shape).copy()
        # isotropic: the unresolved light's all-sky mean (solid-angle weighted)
        lat = (0.5 - (np.arange(diffuse.shape[0]) + 0.5) / diffuse.shape[0]) * np.pi
        wgt = np.cos(lat)[:, None, None]
        diffuse = np.broadcast_to((diffuse * wgt).sum((0, 1)) / (wgt.sum() * diffuse.shape[1]), diffuse.shape).copy()
    frame = galactic_frame()
    world = direction @ frame.T
    np.savez_compressed(OUT / f"{variant}.npz", direction_world=world.astype(np.float32), v=cat.v.astype(np.float32),
                        mv=cat.mv.astype(np.float32), distance=cat.distance.astype(np.float32), teff=cat.teff.astype(np.float32),
                        av=cat.av.astype(np.float32), kind=cat.kind.astype(np.int8), rgb=cat.rgb.astype(np.float32),
                        diffuse_galactic=diffuse.astype(np.float32), dust_column_av=extra["dust_column_av"].astype(np.float32),
                        frame=frame)
    # Validation.
    lat_g = np.degrees(np.arcsin(np.clip(cat.direction[:, 2], -1, 1)))
    n_cum = {str(v): int((cat.v < v).sum()) for v in (2, 4, 6, 8, 10, 11)}
    sl = np.log10(n_cum["10"] / n_cum["6"]) / 4
    sl2 = np.log10((cat.v < 11).sum() / (cat.v < 9).sum()) / 2
    bright = cat.v < 6
    mix = {t.name: round(100 * float((bright & (cat.kind == i)).sum() / max(1, bright.sum())), 1) for i, t in enumerate(S.TYPES)}
    lat_bins = [(0, 5), (5, 10), (10, 20), (20, 40), (40, 60), (60, 90)]
    by_lat = {}
    for a, b in lat_bins:
        sel = (np.abs(lat_g) >= a) & (np.abs(lat_g) < b) & (cat.v < 10)
        sa = 2 * 2 * np.pi * (np.sin(np.radians(b)) - np.sin(np.radians(a))) * (180 / np.pi) ** 2
        by_lat[f"{a}-{b}"] = float(sel.sum() / sa)
    luma = np.array([0.2126, 0.7152, 0.0722])
    hd = diffuse.shape[0]
    lat_d = (0.5 - (np.arange(hd) + 0.5) / hd) * np.pi
    sa_d = (np.cos(lat_d) * (2 * np.pi / diffuse.shape[1]) * (np.pi / hd))[:, None]
    unresolved = float(((diffuse @ luma) * sa_d).sum())
    resolved = float((cat.rgb @ luma).sum())
    k = cct(cat.rgb[bright])
    stats = dict(variant=variant, seed=SEED, v_lim=V_LIM, stars=int(cat.v.size), generation_s=round(gen_s, 1),
                 cumulative_counts=n_cum, reference_counts={"6": "about 5,000", "10": "about 380,000"},
                 log_n_slope_6_10=round(float(sl), 3), log_n_slope_9_11=round(float(sl2), 3),
                 naked_eye_type_mix_percent=mix, v10_stars_per_sq_deg_by_galactic_latitude=by_lat,
                 light_resolved_fraction=resolved / (resolved + unresolved),
                 naked_eye_cct_K_p5_p50_p95=[float(x) for x in np.nanpercentile(k, [5, 50, 95])],
                 counts_by_type=extra["counts"],
                 dust_column_av_p50_p99=[float(x) for x in np.percentile(extra["dust_column_av"], [50, 99])])
    (OUT / f"{variant}.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats), flush=True)
    return cat, world, diffuse, frame


def preview(variant, scale):
    data = np.load(OUT / f"{variant}.npz")
    img = splat(data["direction_world"].astype(np.float64), data["rgb"].astype(np.float64))
    img += diffuse_to_world(data["diffuse_galactic"].astype(np.float64), data["frame"])
    img *= scale
    np.save(OUT / f"{variant}-equirect.npy", img.astype(np.float32))
    for exposure, tag in ((1.0, "e0"), (8.0, "e3")):
        Image.fromarray(tonemap(img, exposure)).resize((2048, 1024), Image.LANCZOS).save(OUT / f"{variant}-{tag}.png")
    return img


if __name__ == "__main__":
    variants = sys.argv[1:] or ["S4", "S3", "S3d", "S1"]
    for v in variants:
        if not (OUT / f"{v}.json").exists():
            run(v)
    # One presentation scale for all: the S4 sky's mean radiance matches S0's measured mean (0.00264 luminance).
    s4 = np.load(OUT / "S4.npz")
    luma = np.array([0.2126, 0.7152, 0.0722])
    d = s4["diffuse_galactic"].astype(np.float64)
    hd = d.shape[0]
    lat_d = (0.5 - (np.arange(hd) + 0.5) / hd) * np.pi
    sa_d = (np.cos(lat_d) * (2 * np.pi / d.shape[1]) * (np.pi / hd))[:, None]
    total = ((d @ luma) * sa_d).sum() + (s4["rgb"].astype(np.float64) @ luma).sum()
    scale = 0.00264 * 4 * np.pi / total
    (OUT / "presentation_scale.json").write_text(json.dumps(dict(scale=scale, matched_mean_luminance=0.00264,
                                                                  note="flux units -> scene radiance; S0's all-sky mean luminance")))
    for v in variants:
        preview(v, scale)
        print(v, "preview done", flush=True)
