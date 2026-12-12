"""TEMPORAL-01/01 section 11: stellar temporal stability of the hybrid integration (docs/TEMPORAL-01-01.md).

  single    controlled one-star catalogues (sky_catalogue.assets_from_stars, the hybrid packing of sky02g) at native 8K:
            the production integration (cell probes, explicit bright walk, mean-map fallback) against the same star
            evaluated directly (sky_solo: the exact kernel at any size), instantaneous, at every film frame of one second in
            the strong field, at the photon sphere, at the horizon and inside it; plus a star at the longitude seam and one
            near the zenith. Per frame: flux, image count, centroids, production / reference per image. Geometric sky
            ("-geo": frequency factors off); the disk field is held at the window's centre (the stars view does not depend on it).
  capacity  the dense population (sky02g-geo, stars view) with the production 4,096 explicit stars against 16,384, on the
            photon-sphere ring crops over 30 consecutive frames: per-pixel and temporal differences.
Run from the project venv: python tools/temporal01_stars.py single|capacity [window]"""
from __future__ import annotations

import json
import sys
import time as clock
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01 as T1  # noqa: E402
from cosmic_engine import temporal as T  # noqa: E402

OUT = T1.OUT / "stars"
WINDOWS = {"strong-4.9": 13060, "photon-sphere": 13660, "horizon": 14370, "interior-1.0": 17400}
HOLE = np.array([0.0, 0.0, -1.0])


def pick_stars():
    """Explicit-set stars at chosen world angles from the black hole's direction, a rear star at the seam (+z, yaw 0) and
    one near the panorama's zenith (+y)."""
    from cosmic_engine import sky_catalogue as SC
    a = SC.build(SC.preset("sky02g"))
    rec, rgb = a.pos.reshape(-1, 4), a.rgb.reshape(-1, 4)
    ok = rec[:, 3] > 0
    lum = np.where(ok, rec[:, 3], 0)
    top = np.argsort(-lum)[:4096]                 # the explicit (bright) set
    d = rec[top, :3].astype(np.float64)
    out = {}
    def best(mask, name):
        idx = np.nonzero(mask)[0]
        if idx.size:
            i = top[idx[np.argmax(lum[top[idx]])]]
            out[name] = dict(direction=rec[i, :3].astype(float).tolist(), rgb=rgb[i, :3].astype(float).tolist(),
                             angle_from_hole_deg=float(np.degrees(np.arccos(np.clip(rec[i, :3] @ HOLE, -1, 1)))))
    ang = np.degrees(np.arccos(np.clip(d @ HOLE, -1, 1)))
    best((ang > 1.0) & (ang < 4.0), "behind-2deg")
    best((ang > 6.0) & (ang < 12.0), "behind-9deg")
    best((ang > 25.0) & (ang < 40.0), "side-30deg")
    best((d @ np.array([0.0, 0.0, 1.0])) > np.cos(np.radians(8.0)), "rear-seam")
    best((d @ np.array([0.0, 1.0, 0.0])) > np.cos(np.radians(8.0)), "zenith")
    return out


def sampler(sky="sky02g-geo"):
    s = T1.CropSampler(T1.config(sky_model=sky))
    return s


def set_sky(s, assets):
    s.r.view.sky.release()
    s.r.view.sky = assets.upload(s.r.ctx)


def locate(s, t, field_t):
    """Where the current one-star sky's images lie: full-frame 8K, one spatial sample, max-pooled 8 x 8 (solo reference)."""
    s.set_state(t, field_t=field_t, view="stars")
    r, p = s.r, s.program
    p["footprint_scale"].value = 1.0
    p["pixel_offset"].value = (0.0, 0.0)
    r.scene.use()
    pooled = np.zeros((T1.H // 8, T1.W // 8))
    for y0 in range(0, T1.H, 256):
        r.scene.scissor = (0, y0, T1.W, 256)
        r.view.triangle.render(mode=T1.O.moderngl.TRIANGLES, vertices=3)
        r.ctx.finish()
        band = np.frombuffer(r.scene.read(viewport=(0, y0, T1.W, 256), components=3, dtype="f4", alignment=1), np.float32)
        y = (band.reshape(256, T1.W, 3) @ T.LUMA.astype(np.float32))[::-1]
        rows = slice((T1.H - y0 - 256) // 8, (T1.H - y0) // 8)
        pooled[rows] = np.maximum(pooled[rows], y.reshape(32, 8, T1.W // 8, 8).max(axis=(1, 3)))
    r.scene.scissor = None
    return pooled


def crops_from(pooled_list, margin=48, cap=1536):
    """Native crops covering every pooled pixel above 1e-3 of the window's peak (rolled when the images cross the seam)."""
    m = np.zeros_like(pooled_list[0], bool)
    peak = max(p.max() for p in pooled_list)
    for p in pooled_list:
        m |= p > 1e-3 * peak
    ys, xs = np.nonzero(m)
    if ys.size == 0:
        return []
    w8 = m.shape[1]
    roll = 0
    if xs.min() == 0 or xs.max() == w8 - 1 or (xs.max() - xs.min()) > w8 // 2:
        roll = w8 // 2
        xs = (xs + roll) % w8
    y0, y1 = max(0, ys.min() * 8 - margin), min(T1.H, (ys.max() + 1) * 8 + margin)
    x0, x1 = xs.min() * 8 - margin, (xs.max() + 1) * 8 + margin
    if x1 - x0 > cap:
        c = (x0 + x1) // 2
        x0, x1 = c - cap // 2, c + cap // 2
    if y1 - y0 > cap:
        c = (y0 + y1) // 2
        y0, y1 = max(0, c - cap // 2), min(T1.H, c + cap // 2)
    y0, y1 = y0 // 2 * 2, (y1 + 1) // 2 * 2
    x0, x1 = x0 // 2 * 2, (x1 + 1) // 2 * 2
    width = min(x1 - x0, T1.W)
    x0 = (x0 - roll * 8) % T1.W
    if x0 + width <= T1.W:
        return [(x0, y0, width, y1 - y0)]
    return [(x0, y0, T1.W - x0, y1 - y0), (0, y0, x0 + width - T1.W, y1 - y0)]


def solid_angle(crop_rows, height=T1.H, width=T1.W):
    lat = (0.5 - (np.arange(height) + 0.5) / height) * np.pi
    return (np.cos(lat) * (2 * np.pi / width) * (np.pi / height))[crop_rows]


def segment(y, thresh):
    from sky02_bright import components
    return components(y > thresh)


def single(argv):
    from cosmic_engine import sky_catalogue as SC
    OUT.mkdir(parents=True, exist_ok=True)
    picks = pick_stars()
    (OUT / "picks.json").write_text(json.dumps(picks, indent=1))
    settings = SC.preset("sky02g")
    windows = [argv[0]] if argv else list(WINDOWS)
    s = sampler()
    result = json.loads((OUT / "single.json").read_text()) if (OUT / "single.json").exists() else {}
    try:
        for wname in windows:
            first = WINDOWS[wname]
            frames = list(range(first, first + 30))
            field_t = frames[15] / 60.0
            for sname, star in picks.items():
                key = f"{wname} {sname}"
                if key in result:
                    continue
                assets = SC.assets_from_stars([star["direction"]], [star["rgb"]], settings=settings)
                assets.solo = 0
                set_sky(s, assets)
                pooled = [locate(s, f / 60.0, field_t) for f in frames[::6] + [frames[-1]]]
                crops = [tuple(int(v) for v in c) for c in crops_from(pooled)]
                if not crops:
                    result[key] = {"visible": False}
                    continue
                rows = slice(crops[0][1], crops[0][1] + crops[0][3])
                sa = solid_angle(rows)[:, None]
                series = []
                began = clock.perf_counter()
                keep = {}
                for f in frames:
                    out = {}
                    for tag, solo in (("ref", 0), ("prod", -1)):
                        s.r.view.sky.solo = solo
                        img = np.concatenate(s.instant(f / 60.0, crops, field_t=field_t, view="stars"), axis=1)
                        out[tag] = T.luminance(img)
                    ref, prod = out["ref"], out["prod"]
                    lab, n = segment(ref, 0.01 * max(ref.max(), 1e-30))
                    images = []
                    for k in range(1, n + 1):
                        m = lab == k
                        grown = m.copy()
                        for _ in range(3):
                            grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
                        fr, fp = float((ref * sa)[grown].sum()), float((prod * sa)[grown].sum())
                        yy, xx = np.nonzero(grown)
                        wr = ref[yy, xx]
                        images.append({"ref_flux": fr, "ratio": fp / fr if fr > 0 else None, "pixels": int(m.sum()),
                                       "centroid": [float((wr * yy).sum() / wr.sum()), float((wr * xx).sum() / wr.sum())] if wr.sum() > 0 else None,
                                       "peak_ratio": float(prod[grown].max() / ref[grown].max()) if ref[grown].max() > 0 else None})
                    images.sort(key=lambda e: -e["ref_flux"])
                    series.append({"frame": f, "ref_flux": float((ref * sa).sum()), "prod_flux": float((prod * sa).sum()),
                                   "images": images[:4], "n_images": n})
                    if f in (frames[0], frames[15], frames[-1]):
                        keep[f] = (ref.astype(np.float32), prod.astype(np.float32))
                for f, (a_, b_) in keep.items():
                    np.save(OUT / f"{wname}-{sname}-{f}-ref.npy", a_)
                    np.save(OUT / f"{wname}-{sname}-{f}-prod.npy", b_)
                rf = np.array([x["ref_flux"] for x in series])
                pf = np.array([x["prod_flux"] for x in series])
                ratio = pf / np.maximum(rf, 1e-30)
                d2 = lambda v: v[:-2] - 2 * v[1:-1] + v[2:]
                result[key] = {"visible": True, "crops": crops, "angle_from_hole_deg": star["angle_from_hole_deg"],
                               "wall_s": clock.perf_counter() - began, "series": series,
                               "summary": {"ratio_min": float(ratio.min()), "ratio_max": float(ratio.max()),
                                           "ratio_frame_jump_max": float(np.abs(np.diff(ratio)).max()),
                                           "ref_d2_rel_max": float(np.abs(d2(rf)).max() / rf.mean()),
                                           "prod_d2_rel_max": float(np.abs(d2(pf)).max() / pf.mean()),
                                           "excess_d2_rel_max": float(np.abs(d2(pf - rf)).max() / rf.mean()),
                                           "image_count_changes_ref": int((np.diff([x["n_images"] for x in series]) != 0).sum())}}
                print(key, crops, json.dumps(result[key]["summary"]), flush=True)
                (OUT / "single.json").write_text(json.dumps(result, indent=1))
    finally:
        s.close()


def capacity(argv):
    from cosmic_engine import sky_catalogue as SC
    OUT.mkdir(parents=True, exist_ok=True)
    first = 13665
    frames = list(range(first, first + 30))
    s = sampler()
    res = {}
    try:
        radius = s.r.state(frames[15] / 60.0, s.shot)["observer_radius"]
        crops = T1.ring_crops(radius)
        series = {}
        for n in (4096, 16384):
            began = clock.perf_counter()
            set_sky(s, SC.build(replace(SC.preset("sky02g"), bright_n=n)))
            imgs = []
            for f in frames:
                imgs.append(np.concatenate(s.instant(f / 60.0, crops, field_t=frames[15] / 60.0, view="stars"), axis=1).astype(np.float32))
            series[n] = np.stack(imgs)
            res[f"build_render_s_{n}"] = clock.perf_counter() - began
        a, b = series[4096].astype(np.float64), series[16384].astype(np.float64)
        ya, yb = a @ T.LUMA, b @ T.LUMA
        e = ya - yb
        floor = T1.FLOOR
        rel = e / np.maximum(yb, floor)
        d1 = np.diff(e, axis=0) / np.maximum(yb[1:], floor)
        d2 = (e[:-2] - 2 * e[1:-1] + e[2:]) / np.maximum(yb[1:-1], floor)
        own2 = (yb[:-2] - 2 * yb[1:-1] + yb[2:]) / np.maximum(yb[1:-1], floor)
        res.update({"frames": frames, "crops": crops, "radius": radius,
                    "total_flux_ratio": (ya.sum((1, 2)) / yb.sum((1, 2))).tolist(),
                    "rel": T.stats(rel), "d1_rel": T.stats(d1), "d2_rel": T.stats(d2), "reference_own_d2_rel": T.stats(own2)})
        np.save(OUT / "capacity-4096.npy", series[4096][15])
        np.save(OUT / "capacity-16384.npy", series[16384][15])
        (OUT / "capacity.json").write_text(json.dumps(res, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k not in ("total_flux_ratio",)}, indent=1))
    finally:
        s.close()


if __name__ == "__main__":
    globals()[sys.argv[1]](sys.argv[2:])
