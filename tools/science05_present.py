"""SCIENCE-01/05 section 4: what survives on screen. Thin against raised, through the film's own presentation (RTX 3050 display pass; CPU metrics).

Base: the steady GPU frame (tools/science05_layers.py STEADY: I8-DEV with untextured Page-Thorne rings, 2 x 2 offsets, 4/8/16 + 32 times).
Its disk agrees with the float64 thin reference (tools/science05_pixels.py) times one constant K per state, fitted on fully covered pixels
away from edges (the agreement is reported). The raised candidate replaces the thin disk by the raised one on every pixel and removes the sky
the slab newly hides, both from the reference on the same pixels:
    candidate = base + K (D_k - D_0) - sky (C_k - C_0)        D: reference disk light (visible band, limb, tapered opacity), C: its cover,
                                                              sky: the base's sky layer (full - disk)
so texture, shutter and filter enter both sides identically and only the surface differs. Both sides then go through the same display
(cosmic_engine.cinema.PostProcessor with the I8-DEV look I6, exposure B at the frame's radius, srgb-bt709, 10-bit as 16-bit codes); the
base's own GPU frame is compared with its PostProcessor copy as a check of the presentation path.
Metrics (solid-angle weights, the whole sphere and the six 90 degree faces): max-channel |code difference| / 257 over 3 and 10, mean |dL*| and
mean CIELAB dE76 (display codes decoded with the sRGB curve, D65: a guide, not a calibrated appearance model); linear light: disk Y by face of
the disk and image order, sky Y, absolute and relative changes; the solid angle whose first radius moves by more than 20%, changes image or
face, or is newly covered; light-weighted angular displacement of each face's disk image.
Images (lossless PNG, 8-bit from the 16-bit codes): rectilinear views at fixed angular bounds (yaw, pitch, fov) of base, candidate, |difference| x 10
and maps of first radius, g, mu and delay change. Run: python tools/science05_present.py STATE [STATE ...]"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science05_pixels as P  # noqa: E402

BASE = ROOT / "renders/refinements/SCIENCE-01/05"
OUT = BASE / "present"
LUM = np.array([0.2126, 0.7152, 0.0722])
KS = (1.0, 4.0, 7.0)
VIEWS = {"forward": (0.0, 0.0, 100.0), "down": (0.0, -60.0, 100.0), "up": (0.0, 60.0, 100.0), "left": (-90.0, 0.0, 100.0), "right": (90.0, 0.0, 100.0),
         "back": (180.0, 0.0, 100.0)}


def solid_angle(h, w):
    c = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)
    return np.broadcast_to((c / c.mean())[:, None], (h, w))


def decode(code16):
    v = code16.astype(np.float64) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lab(code16):
    from cosmic_engine import spectral as S
    xyz = decode(code16) @ np.linalg.inv(S.XYZ_TO_SRGB).T
    wp = np.array([0.95047, 1.0, 1.08883])
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)  # noqa: E731
    fx, fy, fz = (f(xyz[..., i] / wp[i]) for i in range(3))
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def faces(h, w):
    from journey03_present import FACES, face_of
    return FACES, face_of(h, w)


def look_for(R):
    from dataclasses import replace
    from cosmic_engine.cinema import LOOKS
    from cosmic_engine.delivery import DELIVERY
    from cosmic_engine.journey import exposure_path
    return replace(LOOKS["I6"], transfer=DELIVERY["srgb-bt709"].transfer, exposure_ev=exposure_path(R))


def show(pp, lin, R):
    pp.load(lin)
    pp.set(look_for(R))
    f = pp.show()
    return np.round(np.clip(f.astype(np.float16).astype(np.float32), 0, 1) * 65535).astype(np.uint16)


def calibrate(ref, gpu_disk):
    m = ref["k0_cover"] > 0.999
    e = m.copy()
    for ax in (0, 1):
        for sh in (1, 2, -1, -2):
            e &= np.roll(m, sh, ax)
    yc, yg = ref["k0_rgb"].astype(np.float64) @ LUM, gpu_disk @ LUM
    e &= (yc > 0) & (yg > 0)
    rat = yg[e] / yc[e]
    K = float(np.median(rat))
    return K, {"pixels": int(e.sum()), "K": K, "p1_p99_over_K": [float(v) for v in np.percentile(rat / K, [1, 99])],
               "chroma_p99": float(np.percentile(np.abs(gpu_disk[e] / gpu_disk[e].sum(1, keepdims=True) - ref["k0_rgb"][e] / ref["k0_rgb"][e].sum(1, keepdims=True)).max(1), 99))}


def centroid(light, w, dirs):
    s = (light * w).sum()
    if s <= 0:
        return None
    v = (dirs * (light * w)[..., None]).sum((0, 1))
    return v / np.linalg.norm(v)


def write_views(name, imgs, folder):
    from PIL import Image
    from cosmic_engine.cinema import view
    folder.mkdir(parents=True, exist_ok=True)
    for vname, (yaw, pitch, fov) in VIEWS.items():
        for tag, img in imgs.items():
            v = view(img, yaw, pitch, fov, size=768)
            Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)).save(folder / f"{name}-{vname}-{tag}.png")


def colour_map(x, lo, hi):
    t = np.clip((np.nan_to_num(x, nan=lo) - lo) / (hi - lo), 0, 1)
    out = np.stack([np.clip(1.5 * t, 0, 1), np.clip(1.5 * t - 0.5, 0, 1) * 0.9, np.clip(1 - 2 * t, 0, 1) * 0.8 + 0.2 * t], -1)
    return np.where(np.isfinite(x)[..., None], (out * 255).astype(np.uint8), 0).astype(np.uint8)


def state(pp, spec):
    """spec: STATE (the 2K reference) or STATE@REF, REF a pixels file suffix such as 1024 or 1024-s2 (the base box-filtered to its size):
    the sampling bridge between point rays and 2 x 2 sub-pixel points."""
    s, _, refname = spec.partition("@")
    refname = refname or "2048"
    lay = json.loads((BASE / "layers/STEADY.json").read_text())["states"][s]
    R = lay["observer_radius"]
    g = np.load(BASE / f"layers/STEADY-{s}.npz")
    full, sky, gfinal = g["full"].astype(np.float64), g["sky"].astype(np.float64), g["final"]
    ref = np.load(BASE / f"pixels/{s}-{refname}.npz")
    # sub-pixel files keep light and cover only: the per-ray maps (kind, image, rho, g, mu, delay) come from the point file of the same size
    geo = ref if "k0_kind" in ref.files else np.load(BASE / f"pixels/{s}-{refname.split('-')[0]}.npz")
    old_label = "image_label" not in json.loads((BASE / f"pixels/{s}-{refname}.json").read_text())   # slabs stored completed crossings
    f = full.shape[1] // ref["k0_cover"].shape[1]
    if f > 1:
        full, sky = P.box(full, f), P.box(sky, f)
    disk = full - sky
    h, w = full.shape[:2]
    W = solid_angle(h, w)
    FACES, fidx = faces(h, w)
    K, cal = calibrate(ref, disk)
    base = show(pp, full, R)
    if f > 1:
        gfinal = base                       # no GPU frame at this size: the presentation check is made at 2K
    rec = {"state": s, "reference": refname, "frame": lay["frame"], "observer_radius": R, "calibration": cal,
           "presentation_check": {"max_code_vs_gpu_final": float(np.abs(base.astype(np.int64) - gfinal.astype(np.int64)).max() / 257),
                                  "share_over_1_code": float(((np.abs(base.astype(np.int64) - gfinal.astype(np.int64)).max(-1) / 257 > 1) * W).mean())},
           "base": {"disk_Y": float(((disk @ LUM) * W).mean()), "sky_Y": float(((sky @ LUM) * W).mean())}, "k": {}}
    d0 = ref["k0_rgb"].astype(np.float64)
    c0 = ref["k0_cover"].astype(np.float64)
    lab0 = lab(base)
    x = (np.arange(w) + 0.5) / w
    y = (h - 1 - np.arange(h) + 0.5) / h
    lon, lat = np.meshgrid((x - 0.5) * 2 * np.pi, (y - 0.5) * np.pi)
    dirs = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), -np.cos(lon) * np.cos(lat)], -1)
    imgs = {"base": (base >> 8).astype(np.uint8)}
    for k in KS:
        t = f"k{k:g}"
        dk, ck = ref[f"{t}_rgb"].astype(np.float64), ref[f"{t}_cover"].astype(np.float64)
        dsky = -sky * np.clip(ck - c0, 0, 1)[..., None]
        cand_lin = full + K * (dk - d0) + dsky
        cand = show(pp, cand_lin, R)
        dc = np.abs(cand.astype(np.int64) - base.astype(np.int64)).max(-1) / 257.0
        labk = lab(cand)
        Yd0, Ydk = (K * d0) @ LUM, (K * dk) @ LUM
        kind0, kindk = geo["k0_kind"], geo[f"{t}_kind"]
        o0, ok_ = geo["k0_order"], geo[f"{t}_order"] + (1 if old_label else 0)
        r0, rk = geo["k0_rho"], geo[f"{t}_rho"]
        face0, facek = np.isin(kind0, (1, -1)), np.isin(kindk, (1, -1))
        same = face0 & facek & (kind0 == kindk) & (o0 == ok_)
        mv = np.abs(rk - r0) / r0
        m = lambda a: float((a * W).mean())  # noqa: E731
        by = {}
        for fname, kv in (("top", 1), ("bottom", -1)):
            for o in (1, 2, 3):
                a0 = Yd0 * ((kind0 == kv) & (o0 == o))
                ak = Ydk * ((kindk == kv) & (ok_ == o))
                if m(a0) > 0 or m(ak) > 0:
                    c_0, c_k = centroid(a0, W, dirs), centroid(ak, W, dirs)
                    by[f"{fname} order {o}"] = {"thin_Y": m(a0), "raised_Y": m(ak),
                                                "centroid_shift_deg": float(np.degrees(np.arccos(np.clip(c_0 @ c_k, -1, 1)))) if c_0 is not None and c_k is not None else None}
        rk_rec = {"over_3_codes": m(dc > 3), "over_10_codes": m(dc > 10), "max_code": float(dc.max()), "mean_abs_dLstar": m(np.abs(labk[..., 0] - lab0[..., 0])),
                  "mean_dE76": m(np.linalg.norm(labk - lab0, axis=-1)),
                  "faces": {f: {"over_3_codes": float(((dc > 3) * W)[fidx == i].sum() / W[fidx == i].sum()), "over_10_codes": float(((dc > 10) * W)[fidx == i].sum() / W[fidx == i].sum()),
                                "disk_Y_change": float((((Ydk - Yd0) * W)[fidx == i]).sum() / W[fidx == i].sum())} for i, f in enumerate(FACES)},
                  "light": {"disk_Y_thin": m(Yd0), "disk_Y_raised": m(Ydk), "disk_Y_change_share": m(Ydk - Yd0) / m(Yd0), "sky_Y_removed": m(-(dsky @ LUM)),
                            "sky_Y_removed_share": m(-(dsky @ LUM)) / max(m(sky @ LUM), 1e-300),
                            "total_change_share": (m(Ydk - Yd0) + m(dsky @ LUM)) / (m(disk @ LUM) + m(sky @ LUM)), "by_face_and_order": by},
                  "geometry": {"newly_covered": m(np.clip(ck - c0, 0, 1)), "moved_over_20pct": m(same & (mv > 0.2)), "image_or_face_changed": m(face0 & facek & ~same),
                               "sharp_cover_thin": m(ref["k0_sharp"]), "sharp_cover_raised": m(ref[f"{t}_sharp"])}}
        # decomposition: a uniform brightness scale of the base disk with the same disk light change (what an exposure could absorb), the
        # residual against it (geometry: silhouette, displaced images, newly hidden sky), and the linear light split by cause
        ratio = m(Ydk) / m(Yd0)
        uni = show(pp, full + (ratio - 1) * disk, R)
        du = np.abs(uni.astype(np.int64) - base.astype(np.int64)).max(-1) / 257.0
        dr = np.abs(cand.astype(np.int64) - uni.astype(np.int64)).max(-1) / 257.0
        newc = np.clip(ck - c0, 0, 1)
        rk_rec["decomposition"] = {"uniform_scale": ratio, "uniform_over_3": m(du > 3), "uniform_over_10": m(du > 10), "residual_over_3": m(dr > 3), "residual_over_10": m(dr > 10),
                                   "light_same_image": m((Ydk - Yd0) * same) / m(Yd0), "light_newly_covered_rays": m(Ydk * (newc > 0) * ~face0) / m(Yd0),
                                   "light_image_or_face_changed": m((Ydk - Yd0) * (face0 & facek & ~same)) / m(Yd0),
                                   "light_other": (m(Ydk - Yd0) - m((Ydk - Yd0) * same) - m(Ydk * (newc > 0) * ~face0) - m((Ydk - Yd0) * (face0 & facek & ~same))) / m(Yd0),
                                   "sky_removed_over_total": m(-(dsky @ LUM)) / (m(disk @ LUM) + m(sky @ LUM))}
        rec["k"][t] = rk_rec
        imgs[f"{t}"] = (cand >> 8).astype(np.uint8)
        imgs[f"{t}-diff10"] = np.clip(dc * 10, 0, 255).astype(np.uint8)[..., None].repeat(3, -1)
        if k == 4.0 and f == 1:
            imgs["k4-rho-ratio"] = colour_map(np.where(same, rk / r0, np.nan), 0.8, 1.2)
            imgs["k4-dg"] = colour_map(np.where(same, ref[f"{t}_g"] / ref["k0_g"], np.nan), 0.9, 1.1)
            imgs["k4-mu"] = colour_map(ref[f"{t}_mu"], 0.0, 1.0)
            imgs["k0-mu"] = colour_map(ref["k0_mu"], 0.0, 1.0)
            imgs["k4-ddelay"] = colour_map(np.where(same, ref[f"{t}_delay"] - ref["k0_delay"], np.nan), -2.0, 2.0)
            lin = np.abs(K * (dk - d0) + dsky) @ LUM
            imgs["k4-linear-diff"] = colour_map(np.log10(np.maximum(lin, 1e-12)), -6, -1)
        print(s, t, {q: round(v, 5) for q, v in rk_rec.items() if isinstance(v, float)}, "dY", round(rk_rec["light"]["disk_Y_change_share"], 4), flush=True)
    if f > 1:
        return rec
    write_views(s, imgs, OUT / "views")
    np.savez_compressed(OUT / f"{s}-codes.npz", base=base, **{f"k{k:g}": show(pp, full + K * (ref[f'k{k:g}_rgb'] - d0) - sky * np.clip(ref[f'k{k:g}_cover'] - c0, 0, 1)[..., None], R) for k in (4.0,)})
    return rec


def main(names):
    from cosmic_engine.cinema import PostProcessor
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "present.json"
    res = json.loads(path.read_text()) if path.exists() else {}
    pp = PostProcessor(look_for(300.0), bits=10)
    try:
        res.setdefault("renderer", pp.ctx.info["GL_RENDERER"])
        for s in names:
            res[s] = state(pp, s)
            pp.close()
            pp = PostProcessor(look_for(300.0), bits=10)
            path.write_text(json.dumps(res, indent=1))
    finally:
        pp.close()


if __name__ == "__main__":
    main(sys.argv[1:])
