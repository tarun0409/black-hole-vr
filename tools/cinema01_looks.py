"""CINEMA-01/01 sections 10-16, 19, 21: presentation studies on stored scene-linear frames (tools/cinema01_frames.py); no
physical value changes. Sheets and numbers go to looks/.
  glare     off, compact, restrained, strong and the legacy bloom: shadow level, halo and photon-image contrast
  tone      five curves at matched disk brightness: contrast, hue and saturation shifts, highlights, faint sky
  gamut     clipping against constant-luminance compression: luminance, hue, where
  palette   C0-C3, the legacy display, C4 (D0's own artistic source), and I5-C
  exposure  offsets and sky-to-disk ratios (the layers recombined)
  rear      the dark hemisphere: codes used, faint stars, a shadow toe
  cooler    a synthetic larger, cooler disk
Run: python tools/cinema01_looks.py [study ...]"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, spectral as S  # noqa: E402
from light01_sheets import grid  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01/01"
OUT = BASE / "looks"
L = S.SRGB_TO_XYZ[1]
FOV = 95.0                      # a headset-like field of view
STATES = ("distant", "intermediate", "cut-14rg", "close-disk", "strong-field", "photon-sphere", "horizon", "late", "interior", "end")


def layer(name):
    return np.load(BASE / f"frames/{name}.npy").astype(np.float32)


def frame(state, sky=1.0, disk=1.0):
    return disk * layer(f"4k-{state}-disk") + sky * layer(f"4k-{state}-sky")


class Legacy:
    """The accepted display on a stored frame."""

    def __init__(self, ctx):
        from importlib.resources import files
        from cosmic_engine.postprocess import CinematicDisplay
        self.ctx, self.vs = ctx, files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        self.d = CinematicDisplay(ctx, self.vs, 0.16, panorama=True, tone_curve=2, scene_dtype="f4")
        self.q = ctx.vertex_array(ctx.program(vertex_shader=self.vs, fragment_shader="#version 330\nout vec4 c; void main(){ c = vec4(0); }"), [])

    def __call__(self, x, bloom=0.16):
        h, w = x.shape[:2]
        fb = self.ctx.framebuffer(color_attachments=[self.ctx.texture((w, h), 4)])
        fb.use(); self.d.draw(self.q, (w, h))
        self.d.targets[0][1].write(np.concatenate([x[::-1], np.ones((h, w, 1), np.float32)], -1).astype(np.float32).tobytes())
        self.d.present["bloom_strength"].value = bloom
        self.d.present_scene(fb)
        out = np.frombuffer(fb.read(components=3, alignment=1), np.uint8).reshape(h, w, 3)[::-1].copy()
        fb.color_attachments[0].release(); fb.release()
        return out


def decode(code):
    c = code.astype(np.float64) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def uv(rgb):
    x = rgb @ S.SRGB_TO_XYZ.T
    d = np.maximum(x[..., 0] + 15 * x[..., 1] + 3 * x[..., 2], 1e-12)
    return np.stack([4 * x[..., 0] / d, 9 * x[..., 1] / d], -1)


def sheet(name, rows, title, size=460):
    """rows: list of (label, [images])."""
    ims = [Image.fromarray(i).resize((size, size), Image.LANCZOS) for _, r in rows for i in r]
    labels = [f"{l}" if k == 0 else "" for l, r in rows for k in range(len(r))]
    grid(ims, labels, len(rows[0][1]), title).save(OUT / f"{name}.png")


def glare(ctx, legacy):
    res, rows = {}, []
    states = (("cut-14rg", 0, 0), ("photon-sphere", 0, 0), ("end", 66, 5), ("distant", 0, 0))
    p = C.PostProcessor(C.Look(), context=ctx)
    out = {}
    for s, yaw, pitch in states:
        x = frame(s)
        disk = layer(f"4k-{s}-disk") @ L
        hole = (x @ L == 0)
        lat = np.cos((0.5 - (np.arange(1920) + 0.5) / 1920) * np.pi)[:, None] * np.ones(3840)
        p.load(x)
        for g in ("off", "compact", "restrained", "strong"):
            p.set(C.Look(glare=g, dither=False)); img = p.show(); out[s, g] = img
            y = decode(img) @ L
            q = dict(shadow_code_median=float(np.median(img[hole].max(-1))) if hole.any() else None, shadow_code_p99=float(np.percentile(img[hole].max(-1), 99)) if hole.any() else None,
                     mean_display_Y=float(np.average(y, weights=lat)), disk_display_Y=float(np.average(y[disk > 0.05], weights=lat[disk > 0.05])) if (disk > 0.05).any() else None)
            res[f"{s} {g}"] = q
        for lab, b in (("legacy bloom", 0.16), ("legacy, bloom off", 0.0)):
            img = legacy(x, b); out[s, lab] = img
            y = decode(img) @ L
            res[f"{s} {lab}"] = dict(shadow_code_median=float(np.median(img[hole].max(-1))) if hole.any() else None, shadow_code_p99=float(np.percentile(img[hole].max(-1), 99)) if hole.any() else None, mean_display_Y=float(np.average(y, weights=lat)))
        # photon image: contrast of the second and third orders against their surroundings (equatorial cut toward the hole)
        if (BASE / f"frames/4k-{s}-order-3.npy").exists():
            o2, o3 = layer(f"4k-{s}-order-2") @ L, layer(f"4k-{s}-order-3") @ L
            for lab, o in (("second", o2), ("third", o3)):
                m = o > 0.3 * np.percentile(o[o > 0], 99)
                near = np.zeros_like(m)
                for d in (6, 10, 14):
                    near |= np.roll(m, d, 1) | np.roll(m, -d, 1)
                near &= ~m & (np.roll(m, 3, 1) | True)
                for g in ("off", "compact", "restrained", "strong", "legacy bloom", "legacy, bloom off"):
                    y = decode(out[s, g]) @ L
                    a, b = y[m].mean(), np.percentile(y[near], 25)
                    res[f"{s} {g}"][f"{lab}-order image over its dark side"] = float(a / max(b, 1e-5))
    for g in ("off", "compact", "restrained", "strong", "legacy bloom"):
        rows.append((g, [C.view(out[s, g], yaw, pitch, FOV if s != "distant" else 40) for s, yaw, pitch in states]))
    sheet("glare", rows, "Glare at a 95-degree view (film start: 40): 14 r_g, photon sphere, film end, film start")
    p.close()
    return res


def match_disk(p, x, disk, look, target=0.36):
    """The exposure that gives the disk's median display luminance (linear) a common value."""
    m = disk > 0.25 * np.median(disk[disk > 0.05])
    lo, hi = -6.0, 6.0
    for _ in range(14):
        ev = 0.5 * (lo + hi)
        p.set(replace(look, exposure_ev=ev, dither=False))
        y = np.median((decode(p.show()) @ L)[m])
        lo, hi = (ev, hi) if y < target else (lo, ev)
    return ev, m


def tone(ctx, legacy):
    from light02_analyse import box
    res, rows = {}, []
    p = C.PostProcessor(C.Look(glare="off"), context=ctx)
    for s in ("cut-14rg", "close-disk", "photon-sphere"):
        x = frame(s); disk = layer(f"4k-{s}-disk") @ L; sky = layer(f"4k-{s}-sky") @ L
        p.load(x)
        base = uv(np.maximum(x, 0))
        ims = []
        old = decode(legacy(x, 0.0)) @ L
        target = float(np.median(old[disk > 0.25 * np.median(disk[disk > 0.05])]))          # the legacy display's disk brightness
        for t in C.TONES[:5]:
            ev, m = match_disk(p, x, disk, C.Look(glare="off", tone=t), target)
            img = p.show(); lin = decode(img); y = lin @ L
            ly = np.log(np.maximum(y, 1e-5)); inner = box(m.astype(float), 33) > 0.999
            hi = m & (disk > np.percentile(disk[m], 99))
            mid = m & (disk > np.percentile(disk[m], 40)) & (disk < np.percentile(disk[m], 60))
            d = uv(lin) - base; white = np.array([0.1978, 0.4683])
            sat = lambda q: np.linalg.norm(q - white, axis=-1)
            hue = lambda q: np.degrees(np.arctan2(*(q - white).T[::-1]))
            dh = (hue(uv(lin)[hi]) - hue(base[hi]) + 180) % 360 - 180
            star = (disk < 1e-6) & (sky > 0)
            res[f"{s} {t}"] = dict(ev=ev, local_contrast=float((ly - box(ly, 33))[inner].std()), highlight_range_codes=float(np.percentile(img[hi].max(-1), 99) - np.percentile(img[m].max(-1), 50)), clipped=float((img[m].max(-1) >= 254).mean()),
                                   highlight_saturation_kept=float(np.median(sat(uv(lin)[hi]) / np.maximum(sat(base[hi]), 1e-6))), mid_saturation_kept=float(np.median(sat(uv(lin)[mid]) / np.maximum(sat(base[mid]), 1e-6))), highlight_hue_shift_deg=float(np.median(dh)),
                                   sky_pixels_at_zero=float((img[star].max(-1) == 0).mean()), sky_median_code=float(np.median(img[star].max(-1))))
            ims.append((t, C.view(img, 0, -15 if s != "close-disk" else -38, FOV if s != "close-disk" else 60)))
        img = legacy(x, 0.0); lin = decode(img); ly = np.log(np.maximum(lin @ L, 1e-5))
        res[f"{s} legacy display, bloom off"] = dict(local_contrast=float((ly - box(ly, 33))[inner].std()), disk_median_display_Y=float(np.median((lin @ L)[m])), highlight_saturation_kept=float(np.median(sat(uv(lin)[hi]) / np.maximum(sat(base[hi]), 1e-6))),
                                                     highlight_hue_shift_deg=float(np.median((hue(uv(lin)[hi]) - hue(base[hi]) + 180) % 360 - 180)), sky_pixels_at_zero=float((img[star].max(-1) == 0).mean()), sky_median_code=float(np.median(img[star].max(-1))))
        rows.append((s, [i for _, i in ims] + [C.view(img, 0, -15 if s != "close-disk" else -38, FOV if s != "close-disk" else 60)]))
    sheet("tone", rows, "Tone curves at matched disk brightness, glare off: accepted curve on the peak channel | on luminance | Hable | Khronos Neutral | balanced | legacy display")
    p.close()
    return res


def gamut(ctx, legacy):
    res = {}
    for s in STATES:
        x = frame(s).astype(np.float64)
        y = x @ L
        neg = x.min(-1) < 0
        clip = np.maximum(x, 0)
        k = np.where(neg & (y > 0), y / np.maximum(y - x.min(-1), 1e-30), 1.0)[..., None]
        comp = np.where((y > 0)[..., None], y[..., None] + k * (x - y[..., None]), 0)
        m = neg & (y > 1e-5)
        q = dict(negative_component=float(neg.mean()), negative_luminance=float((y <= 0)[x.any(-1)].mean()), negative_luminance_light=float(-y[y < 0].sum() / y.sum()))
        if m.any():
            q.update(visible_negative=float(m.mean()), clip_luminance_error_p99=float(np.percentile(np.abs(clip[m] @ L / y[m] - 1), 99)), clip_luminance_error_max=float(np.abs(clip[m] @ L / y[m] - 1).max()), compress_luminance_error_max=float(np.abs(comp[m] @ L / y[m] - 1).max()),
                     saturation_kept_p1=float(np.percentile(k[m], 1)), duv_clip_p99=float(np.percentile(np.linalg.norm(uv(clip[m]) - uv(comp[m]), axis=-1), 99)))
        res[s] = q
    return res


def palette(ctx, legacy):
    res = {}
    p = C.PostProcessor(C.Look(), context=ctx)
    views = (("cut-14rg", 0, -10, FOV), ("close-disk", 0, -38, 60), ("photon-sphere", 48, 4, FOV), ("distant", 0, 0, 40), ("end", 66, 5, FOV))
    rows = {}
    for s, yaw, pitch, fov in views:
        x = frame(s); disk = layer(f"4k-{s}-disk") @ L; sky = layer(f"4k-{s}-sky") @ L
        p.load(x)
        rows.setdefault("legacy display", []).append(C.view(legacy(x), yaw, pitch, fov))
        ev0 = None
        for c, look in C.LOOKS.items():
            p.set(replace(look, dither=False)); 
            img = p.show(); lin = decode(img)
            m = disk > 0.05; k = (disk < 1e-6) & (sky > np.percentile(sky[sky > 0], 99))
            mean = lambda q: S.chromaticity(lin[q].mean(0) @ S.SRGB_TO_XYZ.T).tolist() if q.any() else None
            res[f"{s} {c}"] = dict(disk_xy=mean(m), bright_sky_xy=mean(k), disk_display_Y=float(np.median((lin @ L)[m])) if m.any() else None)
            rows.setdefault(c, []).append(C.view(img, yaw, pitch, fov))
    names = {"legacy display": "legacy display (its own split tone)", "C0": "C0 D65, physical colour", "C1": "C1 half-way white balance", "C2": "C2 disk-neutral", "C3": "C3 warm grade (ARTISTIC)"}
    sheet("palette", [(names[k], v) for k, v in rows.items()], "Palettes, compact glare, one tone curve: 14 r_g | close disk | photon sphere | film start | film end")
    p.close()
    return res


def exposure(ctx, legacy):
    res, rows = {}, []
    p = C.PostProcessor(C.Look(), context=ctx)
    for s, yaw, pitch in (("cut-14rg", 0, -10), ("horizon", 66, 5)):
        disk, sky = layer(f"4k-{s}-disk"), layer(f"4k-{s}-sky")
        a = []
        for ev in (0.0, -0.32, -0.5, -1.0):
            p.load(disk + sky); p.set(replace(C.LOOKS["C1"], exposure_ev=ev, dither=False)); img = p.show()
            m = (disk @ L) > 0.05
            res[f"{s} EV {ev}"] = dict(disk_median_code=float(np.median(img[m].max(-1))), disk_p99_code=float(np.percentile(img[m].max(-1), 99)), disk_p5_p95_codes=float(np.ptp(np.percentile(img[m].max(-1), (5, 95)))), sky_median_code=float(np.median(img[~m].max(-1))))
            a.append(C.view(img, yaw, pitch, FOV))
        rows.append((f"{s}: exposure 0, -0.32, -0.5, -1 EV", a))
        a = []
        for g in (0.5, 1.0, 2.0, 4.0):
            p.load(disk + g * sky); p.set(replace(C.LOOKS["C1"], exposure_ev=-0.5, dither=False)); img = p.show()
            res[f"{s} sky x {g}"] = dict(sky_median_code=float(np.median(img[~m].max(-1))), sky_over_80_codes=float((img[~m].max(-1) > 80).mean()))
            a.append(C.view(img, yaw, pitch, FOV))
        rows.append((f"{s}: sky x 0.5, 1, 2, 4 at -0.5 EV", a))
    sheet("exposure", rows, "Exposure and sky-to-disk presentation ratio (C1, compact glare)")
    p.close()
    return res


def rear(ctx, legacy):
    res, rows = {}, []
    p = C.PostProcessor(C.Look(), context=ctx)
    for s in ("photon-sphere", "horizon", "interior", "end"):
        x = frame(s); p.load(x)
        w = x.shape[1]; back = np.zeros(x.shape[:2], bool); back[:, : w // 4] = back[:, 3 * w // 4:] = True
        y = (x @ L)[back]
        row = []
        for lab, look in (("plain", C.LOOKS["C1"]), ("toe 0.8", replace(C.LOOKS["C1"], toe=0.8)), ("toe 0.6", replace(C.LOOKS["C1"], toe=0.6)), ("no dither", replace(C.LOOKS["C1"], dither=False))):
            p.set(look); img = p.show(); b = img[back].max(-1)
            res[f"{s} {lab}"] = dict(scene_median=float(np.median(y)), scene_p999=float(np.percentile(y, 99.9)), median_code=float(np.median(b)), zero=float((b == 0).mean()), codes_used=int(np.unique(b).size), p99_code=float(np.percentile(b, 99)))
            if lab != "no dither":
                row.append(C.view(img, 180, 0, FOV))
        img = legacy(x); b = img[back].max(-1)
        res[f"{s} legacy"] = dict(median_code=float(np.median(b)), zero=float((b == 0).mean()), codes_used=int(np.unique(b).size), p99_code=float(np.percentile(b, 99)))
        row.append(C.view(img, 180, 0, FOV))
        rows.append((s, row))
    sheet("rear", rows, "The rear hemisphere: plain | toe 0.8 | toe 0.6 | legacy display")
    p.close()
    return res


def cooler(ctx, legacy):
    p = C.PostProcessor(C.Look(), context=ctx)
    rows, res = [], {}
    for s in ("distant", "cut-14rg"):
        x = layer(f"4k-{s}-cooler"); p.load(x); a = []
        for c, look in C.LOOKS.items():
            p.set(look); img = p.show(); a.append(C.view(img, 0, -10 if s != "distant" else 0, FOV if s != "distant" else 60))
            y = x @ L; m = y > 0.05
            res[f"{s} {c}"] = dict(clipped=float((img[m].max(-1) >= 254).mean()), median_code=float(np.median(img[m].max(-1))), xy=S.chromaticity(decode(img)[m].mean(0) @ S.SRGB_TO_XYZ.T).tolist())
        rows.append((s, a))
    sheet("cooler", rows, "Synthetic I8 case (9,000 K peak, 40 r_g, not a physical scenario): C0 | C1 | C2 | C3 with whites chosen for I5-B")
    p.close()
    return res


STUDIES = dict(glare=glare, tone=tone, gamut=gamut, palette=palette, exposure=exposure, rear=rear, cooler=cooler)
if __name__ == "__main__":
    import moderngl
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = moderngl.create_standalone_context(require=330)
    legacy = Legacy(ctx)
    for n in sys.argv[1:] or STUDIES:
        r = STUDIES[n](ctx, legacy)
        (OUT / f"{n}.json").write_text(json.dumps(r, indent=1))
        print("==", n)
        for k, v in r.items():
            print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
