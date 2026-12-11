"""CINEMA-01/02 sections 12-14: the selected glare on the rotated sphere, signed light, and headroom.
  rotation  fields of Gaussian spots (stars, a narrow arc, a surface, 3,000 stars) and a uniform sky, turned to nine
            orientations before processing; the halo against its closed form (each spot's width added to each component's),
            scattered and total light, and the displayed perspective view against the same view at the equator, beside the
            same comparison without glare (ordinary resampling)
  panorama  a real frame turned so that its bright part lies on a pole and on the seam
  signed    invalid negative luminance through the glare
  headroom  overlapping stars, arcs, polar sources and mixed fields: half float against float32
Run from the project venv: python tools/cinema02_sphere.py"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C  # noqa: E402
from cinema01_bloom import directions, solid_angle  # noqa: E402
from cinema01_looks import L, decode, frame, layer  # noqa: E402

OUT = ROOT / "renders/refinements/CINEMA-01/02/sphere"
W, H = 3840, 1920
R1 = C.LOOKS["R1"]
FRACTION, PSF = C.GLARE["compact"]
ORIENT = {"equator": (0, 0), "seam": (180, 0), "lat 45": (30, 45), "lat 80": (75, 80), "lat 85": (10, 85), "lat 89": (130, 89), "zenith": (0, 90), "nadir": (0, -90), "seam, lat -80": (180, -80)}
la, lo = directions(W, H)
DIRS = np.stack([np.cos(la)[:, None] * np.sin(lo), np.sin(la)[:, None] * np.ones(W), np.cos(la)[:, None] * np.cos(lo)], -1)
OM = np.broadcast_to(solid_angle(W, H)[:, None], (H, W))


def rotation(yaw, pitch):
    """World directions of the camera axes of cinema.view (right, up, forward)."""
    p, a = math.radians(pitch), math.radians(yaw)
    def turn(v):
        x, y, z = v
        y, z = y * math.cos(p) + z * math.sin(p), z * math.cos(p) - y * math.sin(p)
        return np.array([x * math.cos(a) + z * math.sin(a), y, z * math.cos(a) - x * math.sin(a)])
    return np.stack([turn(v) for v in np.eye(3)])


def spots(points, flux, sigma_deg, R, components=None):
    """Sum of normalised Gaussian spots (points in the camera frame) on the panorama; with components, their halo's closed form."""
    out = np.zeros((H, W))
    parts = [(sigma_deg, 1.0)] if components is None else [(math.hypot(s, sigma_deg), w) for s, w in components]
    world = points @ R
    for q, f in zip(world, flux):
        reach = 6.5 * max(s for s, _ in parts)
        lat = math.degrees(math.asin(np.clip(q[1], -1, 1)))
        rows = np.abs(np.degrees(la) - lat) < reach
        near = np.nonzero(rows)[0]
        d = DIRS[near[0]:near[-1] + 1]
        c = d @ q
        m = c > math.cos(math.radians(reach))
        th = 2 * np.degrees(np.arcsin(np.clip(np.linalg.norm(d[m] - q, axis=-1) / 2, 0, 1)))
        out[near[0]:near[-1] + 1][m] += f * C.halo(th, parts)
    return out


def sources():
    rng = np.random.default_rng(1)
    unit = lambda x, y: (lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True))(np.stack([np.tan(np.radians(x)), np.tan(np.radians(y)), np.ones_like(x)], -1))
    t = np.linspace(-6, 6, 241)
    g = np.stack(np.meshgrid(np.arange(-3, 3.01, 0.15), np.arange(-3, 3.01, 0.15)), -1).reshape(-1, 2); g = g[np.hypot(*g.T) < 3]
    r, a = 9 * np.sqrt(rng.random(3000)), 2 * np.pi * rng.random(3000)
    return {"stars": (unit(np.array([0.0, 1.2, -2.5]), np.array([0.0, 0.8, -1.5])), np.array([1.0, 0.4, 0.2]) * 1e-3, 0.08),
            "arc": (unit(8 * np.sin(np.radians(t * 6)), 8 * np.cos(np.radians(t * 6)) - 8), np.full(t.size, 4e-6), 0.07),
            "surface": (unit(*g.T), np.full(len(g), 1.2e-5), 0.12), "3,000 stars": (unit(r * np.cos(a), r * np.sin(a)), 1e-6 * rng.pareto(1.5, 3000).clip(0, 300), 0.07)}


def halo_total(p, x):
    """The weighted halo on the full grid, through the pipeline's own magnification."""
    from cinema01_bloom import halo_of
    return halo_of(p, x)


def rotations(ctx):
    res = {}
    f32 = C.PostProcessor(replace(R1, dither=False), context=ctx, bits=32)
    off = replace(R1, glare="off", dither=False)
    for name, (pts, flux, sig) in sources().items():
        base = {}
        for o, (yaw, pitch) in ORIENT.items():
            R = rotation(yaw, pitch)
            x = spots(pts, flux, sig, R); x *= flux.sum() / (x * OM).sum()
            ref = spots(pts, flux, sig, R, PSF)
            f32.set(replace(R1, dither=False)); h = halo_total(f32, x)
            m = ref > 0.02 * ref.max() if name != "3,000 stars" else ref > 0.1 * ref.max()
            e = h[m] / ref[m] - 1
            row = dict(scattered_light=float((h * OM).sum() / flux.sum()), error_rms=float(np.sqrt(np.average(e ** 2, weights=OM[m]))), error_p99=float(np.percentile(np.abs(e), 99)))
            row["total_light"] = 1 - f32.display.fraction + f32.display.fraction * row["scattered_light"]
            scale = 0.5 / np.percentile(x[x > 0.05 * x.max()], 90)
            f32.load(np.repeat((x * scale)[..., None], 3, 2).astype(np.float32))
            for lab, look in (("glare", replace(R1, dither=False)), ("no glare", off)):
                f32.set(look); v = 255 * C.view(np.clip(f32.show(), 0, 1)[..., 1:2], yaw, pitch, 24 if name != "3,000 stars" else 20, 512)[..., 0]
                if o == "equator":
                    base[lab] = v
                d = np.abs(v - base[lab]); row[f"view difference, {lab} (codes: p99, max)"] = [float(np.percentile(d, 99)), float(d.max())]
            res[f"{name} | {o}"] = row
            print(name, "|", o, {k: (round(v, 4) if isinstance(v, float) else [round(q, 2) for q in v]) for k, v in row.items()}, flush=True)
    x = np.full((H, W), 1.0)
    f32.set(replace(R1, dither=False)); h = halo_total(f32, x)
    res["uniform sky"] = dict(min=float(h.min()), max=float(h.max())); print("uniform", res["uniform sky"])
    f32.close()
    return res


def panorama(ctx):
    res = {}
    x = frame("photon-sphere")
    p = C.PostProcessor(replace(R1, dither=False), context=ctx, bits=32)
    from cosmic_engine.cinema import view
    for o in ("seam", "zenith", "lat 85"):
        yaw, pitch = ORIENT[o]
        R = rotation(yaw, pitch) if o != "x" else None
        R0 = rotation(66, 5)                                  # the bright part of this frame
        d = DIRS @ R.T @ R0                                   # each output direction, in the original panorama
        u = (np.arctan2(d[..., 0], d[..., 2]) / (2 * math.pi) + 0.5) * W - 0.5
        v = np.clip((0.5 - np.arcsin(np.clip(d[..., 1], -1, 1)) / math.pi) * H - 0.5, 0, H - 1.001)
        i, j = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = (u - i)[..., None], (v - j)[..., None]
        y = ((1 - fv) * ((1 - fu) * x[j, i % W] + fu * x[j, (i + 1) % W]) + fv * ((1 - fu) * x[j + 1, i % W] + fu * x[j + 1, (i + 1) % W])).astype(np.float32)
        row = {}
        for lab, look in (("glare", replace(R1, dither=False)), ("no glare", replace(R1, glare="off", dither=False))):
            p.set(look); p.load(x); a = 255 * view(np.clip(p.show(), 0, 1), 66, 5, 60, 1024)
            p.load(y); b = 255 * view(np.clip(p.show(), 0, 1), yaw, pitch, 60, 1024)
            # compare after a 5-pixel mean: the resampling of single stars is not the glare's
            k = np.ones(5) / 5; s = lambda q: np.apply_along_axis(np.convolve, 1, np.apply_along_axis(np.convolve, 0, q[..., 1], k, "same"), k, "same")
            e = np.abs(s(a) - s(b)); row[lab] = dict(rms_codes=float(np.sqrt((e ** 2).mean())), p99=float(np.percentile(e, 99)))
        res[o] = row; print("panorama", o, row, flush=True)
    p.close()
    return res


def signed(ctx):
    res = {}
    p = C.PostProcessor(replace(R1, dither=False), context=ctx, bits=32, buffer="f4")
    for s in ("cut-14rg", "horizon", "interior", "end"):
        x = frame(s).astype(np.float64); y = x @ L
        bad = y < 0
        fixed = x.copy(); fixed[bad] = 0
        p.load(x.astype(np.float32)); a = p.show().astype(float); p.load(fixed.astype(np.float32)); b = p.show().astype(float)
        res[s] = dict(pixels=int(bad.sum()), most_negative=float(y.min()), share_of_light=float(-y[bad].sum() / y.sum()), largest_display_change_codes_10bit=float(1023 * np.abs(a - b).max()), valid_negative_component_pixels=int(((x.min(-1) < 0) & ~bad).sum()))
        print("signed", s, res[s])
    # a worst case: a negative spot as strong as the whole sky's residue beside a faint positive one
    z = np.full((H, W, 3), 1e-3); z[H // 2, W // 2] = -5.0
    p.load(z.astype(np.float32)); a = p.show(); near = a[H // 2 - 6:H // 2 + 7, W // 2 - 6:W // 2 + 7]
    res["synthetic: one pixel of -5 in a sky of 0.001"] = dict(finite=bool(np.isfinite(a).all()), black_pixels_around=int((near.max(-1) == 0).sum()))
    print(res["synthetic: one pixel of -5 in a sky of 0.001"])
    p.close()
    return res


def headroom(ctx):
    rng = np.random.default_rng(2)
    base = np.full((H, W), 1e-3)
    def case(n):
        x = base.copy()
        if n == "40 overlapping stars of 18,067":
            j, i = 900 + rng.integers(0, 12, 40), 1900 + rng.integers(0, 12, 40); np.add.at(x, (j, i), 18067.0)
        elif n == "arc of 20,000, 2 pixels wide":
            x[700:702, 1000:2400] = 2e4
        elif n == "polar star of 200,000":
            x[2, 100] = 2e5
        elif n == "single 500,000":
            x[900, 1900] = 5e5
        elif n == "single 5,000,000":
            x[900, 1900] = 5e6
        elif n == "mixed 10^-4 to 10^5":
            x[:] = 1e-4; x[rng.integers(0, H, 400), rng.integers(0, W, 400)] = 10 ** rng.uniform(-3, 5, 400)
        return x
    res = {}
    for n in ("40 overlapping stars of 18,067", "arc of 20,000, 2 pixels wide", "polar star of 200,000", "single 500,000", "single 5,000,000", "mixed 10^-4 to 10^5"):
        x = np.repeat(case(n)[..., None], 3, 2).astype(np.float32); img, row = {}, {}
        for lab, buf, hr in (("float32", "f4", 8.0), ("half, headroom 8", "f2", 8.0), ("half, headroom 64", "f2", 64.0)):
            p = C.PostProcessor(replace(R1, dither=False), context=ctx, bits=32, buffer=buf, headroom=hr); p.load(x); img[lab] = p.show().astype(float)
            if buf == "f2":
                row[lab] = dict(stored_over_limit=p.display.glare_peak(), largest_error_codes_10bit=float(1023 * np.abs(img[lab] - img["float32"]).max()))
            p.close()
        res[n] = row; print("headroom", n, row, flush=True)
    return res


if __name__ == "__main__":
    import moderngl
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = moderngl.create_standalone_context(require=330)
    names = sys.argv[1:] or ["rotations", "panorama", "signed", "headroom"]
    f = OUT / "sphere.json"; out = json.loads(f.read_text()) if f.exists() else {}
    for n in names:
        out[n] = globals()[n](ctx)
        f.write_text(json.dumps(out, indent=1))
