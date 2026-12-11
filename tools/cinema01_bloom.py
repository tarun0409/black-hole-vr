"""CINEMA-01/01 sections 6-9, 11: the bloom defect and the corrected glare, on controlled scenes.

  B0 the legacy bloom (postprocess.py);  B1 its intended kernel at full resolution, no skipping (CPU reference);
  B2 a 2 x 2 box prefilter, then the legacy half-resolution blur without bilinear column skipping (CPU);
  B3 the spherical glare (cinema.py), against its analytic profile.
  defect     impulses over 16 sub-pixel phases, a line, close stars, a disk, a thin arc, the seam and a pole
  sphere     equal sources at 0, 30, 60, 80, 89 and 90 degrees: light, roundness, centroid and profile on the sphere
  resolution 1920, 3840 and 7680 wide: the halo in degrees
  buffers    half float against float32: maxima, underflow of faint halos, overflow with sources up to 10^6
Run from the project venv: python tools/cinema01_bloom.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import cinema as C  # noqa: E402

OUT = ROOT / "renders/refinements/CINEMA-01/01/bloom"
W, H = 3840, 1920
KERNEL = np.array([0.0162162, 0.054054, 0.1216216, 0.1945946, 0.227027, 0.1945946, 0.1216216, 0.054054, 0.0162162])


def directions(w, h):
    lat = (0.5 - (np.arange(h) + 0.5) / h) * math.pi
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * math.pi
    return lat, lon


def solid_angle(w, h):
    e = np.linspace(math.pi / 2, -math.pi / 2, h + 1)
    return (np.sin(e[:-1]) - np.sin(e[1:])) * 2 * math.pi / w


def legacy_bloom(ctx, scene):
    """The legacy bloom texture (half resolution), for a top-down scene."""
    import moderngl
    from importlib.resources import files
    from cosmic_engine.postprocess import CinematicDisplay
    vs = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
    h, w = scene.shape[:2]
    d = CinematicDisplay(ctx, vs, 0.16, panorama=True, tone_curve=2, scene_dtype="f4")
    fb = ctx.framebuffer(color_attachments=[ctx.texture((w, h), 4)])
    black = ctx.program(vertex_shader=vs, fragment_shader="#version 330\nout vec4 c; void main(){ c = vec4(0); }")
    fb.use(); d.draw(ctx.vertex_array(black, []), (w, h))
    d.targets[0][1].write(np.concatenate([scene[::-1], np.ones((h, w, 1))], -1).astype(np.float32).tobytes())
    d.present_scene(fb)
    t = d.targets[2][1]
    return np.frombuffer(t.read(), np.float16).reshape(t.size[1], t.size[0], 4)[::-1, :, 0].astype(float)


def blur(a, spacing):
    """The legacy kernel, texel spacing `spacing`, both axes (planar, periodic in x)."""
    out = sum(k * np.roll(a, (i - 4) * spacing, 1) for i, k in enumerate(KERNEL))
    return sum(k * np.roll(out, (i - 4) * spacing, 0) for i, k in enumerate(KERNEL))


def b1(scene):                                   # full resolution: each half-texel tap is the mean of two pixels
    a = 0.25 * (scene + np.roll(scene, -1, 1) + np.roll(scene, -1, 0) + np.roll(scene, (-1, -1), (0, 1)))
    return blur(a, 2)


def b2(scene):
    h, w = scene.shape
    return blur(scene.reshape(h // 2, 2, w // 2, 2).mean((1, 3)), 1)


def profile_stats(p):
    c = int(np.argmax(p))
    half = p / max(p.max(), 1e-30)
    x = np.arange(p.size)
    mean = (x * p).sum() / p.sum()
    inner = lambda q: int(sum(q[i + 1] > q[i] + 1e-3 * q.max() for i in range(len(q) - 1)))
    m = int(round(mean))
    return dict(width_rms=float(math.sqrt(((x - mean) ** 2 * p).sum() / p.sum())), rises_outward=inner(p[m:]) + inner(p[:m + 1][::-1]), centre_over_peak=float(half[min(m, p.size - 1)]), peak_index=c)


def defect(ctx):
    res = {}
    R = 24
    yc, xc = H // 2, W // 2
    rows = {}
    for dy in range(4):
        for dx in range(4):
            s = np.zeros((H, W)); s[yc + dy, xc + dx] = 400.0
            leg = legacy_bloom(ctx, np.repeat(s[..., None], 3, 2))
            two = b2(s)
            full = b1(s)[0::2, 0::2]
            for lab, b in (("B0", leg), ("B1", full), ("B2", two)):
                c = b[yc // 2 - R:yc // 2 + R + 4, xc // 2 - R:xc // 2 + R + 4]
                yy, xx = np.mgrid[:c.shape[0], :c.shape[1]]
                hx, hy = c.sum(0), c.sum(1)
                off = ((xx * c).sum() / c.sum() - R - (dx - 0.5) / 2, (yy * c).sum() / c.sum() - R - (dy - 0.5) / 2)
                rows.setdefault(lab, []).append(dict(total=float(4 * c.sum() / 400), peak=float(c.max()), centroid_x=float(off[0]), centroid_y=float(off[1]), h=profile_stats(hx), v=profile_stats(hy)))
                if dx == 1 and dy == 1:
                    res[f"profile {lab} horizontal"] = (hx[R - 8:R + 10] / hx.sum()).tolist()
                    res[f"profile {lab} vertical"] = (hy[R - 8:R + 10] / hy.sum()).tolist()
    for lab, r in rows.items():
        g = lambda f: [float(min(f(q) for q in r)), float(max(f(q) for q in r))]
        res[lab] = dict(total=g(lambda q: q["total"]), peak_over_mean_peak=[v / float(np.mean([q["peak"] for q in r])) for v in g(lambda q: q["peak"])], centroid_x=g(lambda q: q["centroid_x"]), centroid_y=g(lambda q: q["centroid_y"]),
                        width_h=g(lambda q: q["h"]["width_rms"]), width_v=g(lambda q: q["v"]["width_rms"]), outward_rises_h=g(lambda q: q["h"]["rises_outward"]), outward_rises_v=g(lambda q: q["v"]["rises_outward"]), centre_over_peak_h=g(lambda q: q["h"]["centre_over_peak"]))
        print(lab, json.dumps(res[lab]))
    # threshold: a star crossing it
    t = []
    for amp in (0.5, 0.9, 1.2, 1.5, 2.0, 4.0):
        s = np.zeros((H, W)); s[yc:yc + 2, xc:xc + 2] = amp
        t.append((amp, float(4 * legacy_bloom(ctx, np.repeat(s[..., None], 3, 2)).sum() / (4 * amp))))
    res["legacy: bloomed share of a star's light against its brightness"] = t
    print("threshold", t)
    return res


def star(w, h, lat, lon, flux=1.0, sigma_deg=0.06):
    """A small round star of given flux (radiance x sr) on the sphere."""
    la, lo = directions(w, h)
    d0 = np.array([math.cos(lat) * math.sin(lon), math.sin(lat), math.cos(lat) * math.cos(lon)])
    s = max(sigma_deg, 360 / w * 0.6)
    near = np.abs(la - lat) < math.radians(6 * s)
    out = np.zeros((h, w))
    c = np.cos(la[near])[:, None]
    dot = np.clip(c * np.sin(lo) * d0[0] + np.sin(la[near])[:, None] * d0[1] + c * np.cos(lo) * d0[2], -1, 1)
    out[near] = np.exp(-0.5 * (np.degrees(np.arccos(dot)) / s) ** 2)
    return out * flux / (out * solid_angle(w, h)[:, None]).sum(), d0


def halo_of(p, scene):
    """The scattered halo of the pipeline on the full-resolution grid: (display with scene removed) via fraction = 1."""
    p.load(np.repeat(scene[..., None], 3, 2).astype(np.float32))
    return halo_read(p)


def halo_read(p):
    d = p.display
    look, frac = d.look, d.fraction
    d.fraction, d.look = 1.0, C.replace(look, tone="linear", dither=False, exposure_ev=0.0, white_xy=None)
    # a float target without display encoding: invert the sRGB curve after scaling into range
    top = max(float(x[..., 0].max()) * lv["weight"] for lv, x in p.scattered()) * len(d.levels) + 1e-30
    d.look = C.replace(d.look, exposure_ev=math.log2(0.5 / top))
    code = p.show().astype(np.float64)[..., 1]
    lin = np.where(code <= 0.04045, code / 12.92, ((np.maximum(code, 0) + 0.055) / 1.055) ** 2.4)
    d.fraction, d.look = frac, look
    return lin * 2 * top


def sphere(ctx):
    res = {}
    p = C.PostProcessor(C.Look(glare="strong"), context=ctx, bits=32)
    psf = C.GLARE["strong"][1]
    om = solid_angle(W, H)[:, None]
    la, lo = directions(W, H)
    for lat in (0, 30, 60, 80, 89, 90):
        for lon in (0, 180) if lat in (0, 60) else (0,):
            s, d0 = star(W, H, math.radians(lat), math.radians(lon))
            h = halo_of(p, s)
            c = np.cos(la)[:, None]
            X, Y, Z = c * np.sin(lo), np.sin(la)[:, None] * np.ones(W), c * np.cos(lo)
            th = np.degrees(np.arccos(np.clip(X * d0[0] + Y * d0[1] + Z * d0[2], -1, 1)))
            flux = h * om
            cen = np.array([(flux * X).sum(), (flux * Y).sum(), (flux * Z).sum()])
            cen /= np.linalg.norm(cen)
            north = np.array([0, 1, 0]) - d0[1] * d0 if lat < 90 else np.array([0, 0, 1.0]); north /= np.linalg.norm(north)
            east = np.cross(north, d0)
            az = np.arctan2(X * east[0] + Y * east[1] + Z * east[2], X * north[0] + Y * north[1] + Z * north[2])
            rows, model = {}, C.halo(th, [(math.hypot(a, 0.06), b) for a, b in psf])       # the test star's own width included
            for t in (0.2, 0.4, 1.0, 2.0, 5.0, 10.0):
                m = np.abs(th - t) < max(0.06, 0.03 * t)
                sect = [(h / model)[m & (np.abs((az - a + math.pi) % (2 * math.pi) - math.pi) < math.pi / 8)].mean() for a in np.arange(8) * math.pi / 4]
                ref = np.average(model[m], weights=np.broadcast_to(om, h.shape)[m])
                rows[str(t)] = dict(over_analytic=float(np.average(h[m], weights=np.broadcast_to(om, h.shape)[m]) / ref), azimuthal_spread=float(np.ptp(sect) / np.mean(sect)))
            res[f"lat {lat} lon {lon}"] = dict(light=float(flux.sum()), centroid_offset_deg=float(np.degrees(np.arccos(np.clip(cen @ d0, -1, 1)))), at=rows)
            print("sphere", lat, lon, json.dumps(res[f"lat {lat} lon {lon}"]))
    # legacy on the same sources: light of the bloom and its shape on the sphere
    for lat in (0, 60, 80, 89):
        s, d0 = star(W, H, math.radians(lat), 0.0, sigma_deg=0.12)
        s *= 100 / s.max()
        b = legacy_bloom(ctx, np.repeat(s[..., None], 3, 2))
        lb, ob = directions(W // 2, H // 2)
        m = b * solid_angle(W // 2, H // 2)[:, None]
        dx = np.degrees(((ob + math.pi) % (2 * math.pi) - math.pi)) * np.cos(lb)[:, None]
        dy = np.degrees(lb - math.radians(lat))[:, None] * np.ones(W // 2)
        res[f"legacy lat {lat}"] = dict(bloom_over_source=float(m.sum() / (s * om).sum()), rms_width_east_deg=float(math.sqrt((m * dx ** 2).sum() / m.sum())), rms_width_north_deg=float(math.sqrt((m * dy ** 2).sum() / m.sum())))
        print("legacy", lat, res[f"legacy lat {lat}"])
    p.close()
    return res


def resolution(ctx):
    res = {}
    for w in (1920, 3840, 7680):
        p = C.PostProcessor(C.Look(glare="strong"), context=ctx, bits=32)
        s, d0 = star(w, w // 2, math.radians(25), 0.3, sigma_deg=0.12)
        h = halo_of(p, s)
        la, lo = directions(w, w // 2)
        c = np.cos(la)[:, None]
        th = np.degrees(np.arccos(np.clip(c * np.sin(lo) * d0[0] + np.sin(la)[:, None] * d0[1] + c * np.cos(lo) * d0[2], -1, 1)))
        om = np.broadcast_to(solid_angle(w, w // 2)[:, None], h.shape)
        res[str(w)] = dict(light=float((h * om).sum()), **{f"{t} deg": float(np.average(h[m], weights=om[m])) for t in (0.5, 1.0, 2.0, 5.0, 10.0, 20.0) for m in [np.abs(th - t) < max(0.1, 0.04 * t)]})
        b = legacy_bloom(ctx, np.repeat((s * 100 / s.max())[..., None], 3, 2))
        lb, _ = directions(w // 2, w // 4)
        m = b * solid_angle(w // 2, w // 4)[:, None]
        res[str(w)]["legacy_rms_north_deg"] = float(math.sqrt((m * np.degrees(lb - math.radians(25))[:, None] ** 2).sum() / m.sum()))
        print("resolution", w, res[str(w)])
        p.close()
    return res


def scenes(ctx):
    """Lines, close stars, a disk, an arc, the seam and a pole: pictures of B0 and B3, and the light both keep."""
    from PIL import Image
    la, lo = directions(W, H)
    c = np.cos(la)[:, None]
    X, Y, Z = c * np.sin(lo), np.sin(la)[:, None] * np.ones(W), c * np.cos(lo)
    ang = lambda lat, lon: np.degrees(np.arccos(np.clip(X * math.cos(lat) * math.sin(lon) + Y * math.sin(lat) + Z * math.cos(lat) * math.cos(lon), -1, 1)))
    r = math.radians
    items = {
        "line": (np.abs(ang(0, r(90)) - 90) < 0.05) * (np.abs(np.degrees(la))[:, None] < 8) * 20.0, "stars": sum(star(W, H, r(a), r(b), 2e-5)[0] for a, b in ((0, 0), (0.5, 0.4), (-0.3, 0.7), (0.1, -0.8))),
        "disk": (ang(0, 0) < 4) * 2.0, "arc": (np.abs(ang(0, 0) - 5) < 0.04) * 10.0, "seam": star(W, H, 0, r(180), 4e-5)[0], "pole": star(W, H, r(90), 0, 4e-5)[0]}
    res, tiles = {}, []
    from cosmic_engine.postprocess import CinematicDisplay  # noqa: F401
    p = C.PostProcessor(C.Look(glare="restrained", tone="legacy-curve", dither=False), context=ctx)
    om = solid_angle(W, H)[:, None]
    for n, s in items.items():
        rgb = np.repeat(np.asarray(s, float)[..., None], 3, 2).astype(np.float32)
        p.load(rgb)
        new = p.show()
        b = legacy_bloom(ctx, rgb)
        old = rgb[..., 0] + 0.16 * np.kron(b, np.ones((2, 2)))
        x = old * 0.82
        sh = 0.12 + 0.23 * np.log(1 + np.maximum(0, np.minimum(x, 4) - 0.12) / 0.23)
        m = np.where(x <= 0.12, x, np.minimum(sh, 1))
        oi = np.repeat((255 * np.where(m <= 0.0031308, 12.92 * m, 1.055 * m ** (1 / 2.4) - 0.055))[..., None], 3, 2).astype(np.uint8)
        yaw, pitch = (180, 0) if n == "seam" else ((0, 90) if n == "pole" else (0, 0))
        fov = 14 if n in ("disk", "arc", "line") else 6
        tiles.append((n, C.view(oi, yaw, pitch, fov, 420), C.view(new, yaw, pitch, fov, 420)))
        res[n] = dict(legacy_added_light=float(0.16 * (b * solid_angle(W // 2, H // 2)[:, None]).sum() / (np.asarray(s) * om).sum()))
    sheet = np.concatenate([np.concatenate([t[k] for t in tiles], 1) for k in (1, 2)], 0)
    Image.fromarray(sheet).save(OUT / "scenes.png")
    p.close()
    print("scenes", res)
    return res


def buffers(ctx):
    res = {}
    for amp in (1e-4, 1.0, 1.8067e4, 1e5, 1e6):
        s = np.zeros((H, W)); s[H // 3, W // 3] = amp
        row = {}
        for buf in ("f2", "f4"):
            p = C.PostProcessor(C.Look(glare="strong"), context=ctx, buffer=buf)
            p.load(np.repeat(s[..., None], 3, 2).astype(np.float32))
            row[buf] = p.scattered()
            peak = max(np.abs(np.frombuffer(p.display.scratch[k, f][1].read(), np.float16 if buf == "f2" else np.float32)).max() for k, f in p.display.scratch if k == "a" or f == 1)
            row["stored max " + buf] = float(peak)
            p.close()
        tot = lambda q: [float((x[..., 0] * solid_angle(x.shape[1], x.shape[0])[:, None]).sum()) for _, x in q]
        a, b = tot(row["f2"]), tot(row["f4"])
        res[str(amp)] = dict(stored_max_half=row["stored max f2"], finite=bool(all(np.isfinite(x).all() for _, x in row["f2"])), light_half_over_float=[x / y if y else None for x, y in zip(a, b)])
        print("buffers", amp, res[str(amp)])
    return res


if __name__ == "__main__":
    import moderngl
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = moderngl.create_standalone_context(require=330)
    out = {"renderer": ctx.info["GL_RENDERER"], "defect": defect(ctx), "sphere": sphere(ctx), "resolution": resolution(ctx), "scenes": scenes(ctx), "buffers": buffers(ctx)}
    (OUT / "bloom.json").write_text(json.dumps(out, indent=1))
