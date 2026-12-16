"""JOURNEY-01/04 section 4: the residual dots of the outer domains at native 8K (RTX 3050).

still    the film at 190, 150 and 60 r_g, 7680 x 3840, for every D3/D2 variant: the JOURNEY-01/03 crops again (compared pixel for pixel
         with its PNGs), the worst tile by the grid measure, the D2/D3 overlap from 150 r_g
motion PLACE VARIANT   consecutive 60 fps frames of the film at full 8K, crops kept losslessly
compare  (CPU) clips side by side and the grid measure over time
Grid measure: bilinear magnification of a texture makes the fine structure's variance periodic with the texel: largest at texel centres,
smallest between them. Each pixel of a crop is mapped to the disk plane by an independent float64 ray trace; h^2 (h: the luminance that
varies faster than 8 pixels, over the local mean) is folded at the texel period along the texture axes. Reported: the amplitude of
that fold over the mean, at the texel and, as a null, at four unrelated periods. It tests whether dots follow the projected grid; it is not
a quality score.
Output: renders/refinements/JOURNEY-01/04/d3/. Run: python tools/journey04_d3.py still | motion 190 fine | compare"""
import json
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from journey03_beads import box
from journey04_state import L, OUT, ROOT, Study, disk_points, save_json

PATH = OUT / "d3"
W, H = 7680, 3840
TEXEL = {"control": 1010.88 / 2048, "fine": 1010.88 / 4096, "crop": 1010.88 / 4096, "fine23": 1010.88 / 4096, "ultra": 1010.88 / 8192}
TEXEL2 = {"control": 336.96 / 2048, "fine": 336.96 / 2048, "crop": 336.96 / 2048, "fine23": 336.96 / 4096, "ultra": 336.96 / 2048}
NULLS = (0.71, 0.87, 1.17, 1.41)
VARIANTS = ("control", "fine", "crop", "fine23", "ultra")
SIZE = 600


def corner(yaw, pitch, size=SIZE):
    return int((yaw / 360 + 0.5) * W) - size // 2, int((0.5 - pitch / 180) * H) - size // 2


def mapping(radius, x0, y0, size=SIZE, n=76):
    """Disk coordinates at every pixel of a crop: traced on a coarse grid and interpolated (the map is smooth)."""
    q = np.linspace(0, size, n)
    gx, gy = np.meshgrid(x0 + q, y0 + q)
    rho, dx, dy = disk_points(radius, gx.ravel(), gy.ravel(), W, H)
    out = []
    p = (np.arange(size) + 0.5) / size * (n - 1)
    i = np.minimum(p.astype(int), n - 2)
    f = p - i
    for a in (rho, dx, dy):
        a = a.reshape(n, n)
        rows = a[i] * (1 - f)[:, None] + a[i + 1] * f[:, None]
        out.append(rows[:, i] * (1 - f) + rows[:, i + 1] * f)
    return out


def fine_part(crop):
    v = crop.astype(np.float32) @ L
    m = box(v, 9)
    return (v - m) / np.maximum(m, 1e-3), m


def fold(h, use, dx, dy, texel):
    """Amplitude of the h^2 fold at the texel period along both texture axes (mean of the two), and at the null periods."""
    e = (h[use] ** 2).astype(np.float64)
    amp = lambda p: 0.5 * sum(abs((e * np.exp(-2j * math.pi * c[use] / p)).sum()) / e.sum() for c in (dx, dy))
    return float(amp(texel)), [float(amp(texel * q)) for q in NULLS]


def domain_weights(rho):
    from cosmic_engine.disk_domains import DOMAINS, joins
    a, b = joins(DOMAINS, 0.25)[1]
    t = np.clip((np.log(rho) - math.log(a)) / math.log(b / a), 0, 1)
    return t * t * (3 - 2 * t)


def measure(crop, geo, variant):
    rho, dx, dy = geo
    h, m = fine_part(crop)
    w3 = domain_weights(rho)
    out = {"mean_code": float(m.mean()), "rho_min_max": [float(np.nanmin(rho)), float(np.nanmax(rho))], "d3_weight_mean": float(np.nanmean(w3)),
           "fine_contrast": float(np.sqrt((h[m > 3] ** 2).mean()))}
    for name, use, texel in (("d3", (w3 > 0.99) & (m > 3), TEXEL[variant]), ("d2", (w3 < 0.01) & (rho > 55) & (m > 3), TEXEL2[variant])):
        if use.sum() > 20000:
            a, n = fold(h, use, dx, dy, texel)
            q = {"pixels": int(use.sum()), "texel_rg": texel, "grid_fold": a, "null_folds": n}
            if name == "d3" and variant != "control":
                q["fold_at_control_texel"] = fold(h, use, dx, dy, TEXEL["control"])[0]
            out[name] = q
    return out


def scan(img, radius):
    """The tile with the strongest D3 grid fold, over the part of the sphere that shows D3."""
    best = []
    for y0 in range(H // 2 - 200, H - SIZE, 300):
        for x0 in range(0, W - SIZE, 300):
            geo = mapping(radius, x0, y0, n=16)
            if not np.isfinite(geo[0]).all() or domain_weights(geo[0]).min() < 0.99 or geo[0].max() > 198:
                continue
            crop = img[y0:y0 + SIZE, x0:x0 + SIZE]
            h, m = fine_part(crop)
            if m.mean() < 4:
                continue
            geo = mapping(radius, x0, y0, n=51)
            a, n = fold(h, m > 3, *geo[1:], TEXEL["control"])
            best.append((a * float(np.sqrt((h ** 2).mean())), a, max(n), x0, y0, float(m.mean())))
    return sorted(best, reverse=True)


def tag(im, text, big=1):
    im = Image.fromarray(im)
    ImageDraw.Draw(im).text((6, 4), text, fill=(255, 255, 0))
    return np.asarray(im)


def still(*names):
    PATH.mkdir(parents=True, exist_ok=True)
    file = PATH / "still.json"
    res = json.loads(file.read_text()) if file.exists() else {"crops": {}, "states": {}, "repro": {}}
    old = {"control": "working-4096_2048_2048-p0.7", "fine": "D3-4096", "fine23": "D2-and-D3-4096"}
    for v in names or VARIANTS:
        with Study(v, width=W) as s:
            for R in (190.0, 150.0, 60.0):
                t = s.at_radius(R)["t"]
                img, meta = s.eight(t)
                res["states"][f"{v} {R:g}"] = s.record(t, meta)
                if R == 190.0 and v == "control":
                    ranked = scan(img, R)
                    res["worst_tiles_190"] = [dict(zip(("score", "grid_fold", "largest_null", "x0", "y0", "mean_code"), b)) for b in ranked[:8]]
                    print("worst", res["worst_tiles_190"][:3], flush=True)
                views = {190.0: {"old": corner(46, -32), "worst": (res["worst_tiles_190"][0]["x0"], res["worst_tiles_190"][0]["y0"])} if "worst_tiles_190" in res else {"old": corner(46, -32)},
                         60.0: {"old": corner(46, -32)}, 150.0: {"overlap": (2700 - SIZE // 2, 3200 - SIZE // 2)}}[R]
                for name, (x0, y0) in views.items():
                    crop = img[y0:y0 + SIZE, x0:x0 + SIZE]
                    Image.fromarray(crop).save(PATH / f"{R:g}rg-{name}-{v}.png")
                    q = measure(crop, mapping(R, x0, y0), v)
                    q.update(x0=x0, y0=y0, size=SIZE, yaw_deg=(x0 + SIZE / 2) / W * 360 - 180, pitch_deg=90 - (y0 + SIZE / 2) / H * 180, deg_per_pixel=360 / W, t=t, frame=t * 60, seed=s.cfg.flow_seed)
                    res["crops"][f"{R:g} {name} {v}"] = q
                    if name == "old" and v in old:
                        was = np.asarray(Image.open(ROOT / f"renders/refinements/JOURNEY-01/03/beads/{R:g}rg-{old[v]}.png"))
                        res["repro"][f"{R:g} {v}"] = {"identical_to_journey03": bool((was == crop).all()), "max_code_difference": int(np.abs(was.astype(int) - crop).max())}
                    print(v, R, name, {k: q[k] for k in ("mean_code", "rho_min_max", "d3_weight_mean", "fine_contrast", "d3", "d2") if k in q}, res["repro"].get(f"{R:g} {v}") if name == "old" else "", flush=True)
                save_json(file, res)


def motion(place, variant, frames="90"):
    """Consecutive stored frames of the film around 190 r_g (D3's worst tile) or 60 r_g (D2), full 8K renders, crops kept."""
    R, n = float(place), int(frames)
    worst = json.loads((PATH / "still.json").read_text())["worst_tiles_190"][0]
    x0, y0 = (worst["x0"], worst["y0"]) if R == 190 else corner(46, -32)
    keep, rows = [], []
    with Study(variant, width=W) as s:
        k0 = s.at_radius(R)["frames"][0] - n // 2
        for k in range(k0, k0 + n):
            img, meta = s.eight(k / 60)
            keep.append(img[y0:y0 + SIZE, x0:x0 + SIZE])
            rows.append([k, s.r.state(k / 60)["observer_radius"], s.r.state(k / 60)["proper_time"], s.r.flow.time])
            if k == k0:
                rec = s.record(k / 60, meta)
    np.savez_compressed(PATH / f"motion-{place}-{variant}.npz", crops=np.stack(keep), rows=np.array(rows), x0=x0, y0=y0, record=json.dumps(rec))
    print("motion", place, variant, rows[0], rows[-1], flush=True)


def compare(place="190", names="control,fine"):
    names = names.split(",")
    data = {v: np.load(PATH / f"motion-{place}-{v}.npz") for v in names}
    res, clips = {}, {v: d["crops"] for v, d in data.items()}
    rows = data[names[0]]["rows"]
    x0, y0 = int(data[names[0]]["x0"]), int(data[names[0]]["y0"])
    geo = [mapping(rows[k][1], x0, y0, n=31) for k in range(0, len(rows), 10)]
    for v, c in clips.items():
        y = c.astype(np.float32) @ L
        m = np.stack([box(f, 9) for f in y])
        h = (y - m) / np.maximum(m, 1e-3)
        per = [measure(c[k], g, v) for k, g in zip(range(0, len(rows), 10), geo)]
        key = "d3" if place == "190" else "d2"
        d1, d2 = np.diff(y, axis=0), y[2:] - 2 * y[1:-1] + y[:-2]
        res[v] = {"grid_fold_mean": float(np.mean([p[key]["grid_fold"] for p in per if key in p])), "largest_null_mean": float(np.mean([max(p[key]["null_folds"]) for p in per if key in p])),
                  "fine_contrast": float(np.mean([p["fine_contrast"] for p in per])), "mean_code": float(y.mean()), "mean_code_max_step": float(np.abs(np.diff(y.mean((1, 2)))).max()),
                  "first_difference_rms": float(np.sqrt((d1 ** 2).mean())), "second_difference_rms": float(np.sqrt((d2 ** 2).mean())), "second_over_first": float(np.sqrt((d2 ** 2).mean() / (d1 ** 2).mean())),
                  "second_difference_p999": float(np.percentile(np.abs(d2), 99.9)), "sharpness_gradient_rms": float(np.sqrt((np.diff(y, axis=2) ** 2).mean()))}
        print(place, v, {a: round(b, 4) for a, b in res[v].items()}, flush=True)
    # how far filaments move against the texture between frames
    rho = float(np.nanmedian(geo[0][0]))
    step = float(np.diff(rows[:, 2]).mean())
    res["filament_motion"] = {"median_rho": rho, "proper_time_per_frame_M": step, "rg_per_frame": rho ** -0.5 * step, **{f"{v}_texels_per_frame": rho ** -0.5 * step / (TEXEL if place == "190" else TEXEL2)[v] for v in names}}
    print(res["filament_motion"], flush=True)
    save_json(PATH / f"motion-{place}.json", {"frames": [int(rows[0][0]), int(rows[-1][0])], "x0": x0, "y0": y0, "size": SIZE, **res})
    w = SIZE * len(names)
    for suffix, gain in (("", 1.0),) + ((("-x2-diagnostic", 2.0),) if place == "190" else ()):
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{SIZE}", "-framerate", "60", "-i", "-", "-vf", "scale=iw*2:ih*2:flags=neighbor" if len(names) < 3 else "null",
                               "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv444p", str(PATH / f"motion-{place}rg{suffix}.mp4")], stdin=subprocess.PIPE)
        for k in range(len(rows)):
            f = [tag(np.clip(clips[v][k] * gain, 0, 255).astype(np.uint8), f"{place} r_g {v}  frame {int(rows[k][0])}" + ("  DISPLAY x2" if gain > 1 else "")) for v in names]
            ff.stdin.write(np.concatenate(f, 1).tobytes())
        ff.stdin.close()
        ff.wait()


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"still": still, "motion": motion, "compare": compare}[cmd](*a)
