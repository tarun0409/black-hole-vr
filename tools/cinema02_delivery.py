"""CINEMA-01/02 sections 16-19, 22: the SDR delivery pipeline, measured.
  chart    a calibration chart through every encode, decoded from its YCbCr planes here and by FFmpeg
  players  what our code values become under each plausible display interpretation
  dither   fixed, frame-varying and no dither, 8 and 10 bits: size, banding, flicker
  rear     where the rear sky's light is lost, stage by stage
  chroma   bright stars: bit depth, 4:2:0, chroma siting and compression apart
  moving   30 real frames of the close disk and the film start: encoded quality and temporal noise
Run from the project venv: python tools/cinema02_delivery.py [study ...]"""
import json
import math
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, spectral as S  # noqa: E402
from cinema01_looks import L, decode, frame, layer  # noqa: E402
from light02_analyse import box  # noqa: E402

OUT = ROOT / "renders/refinements/CINEMA-01/02/delivery"
R1 = C.LOOKS["R1"]
srgb = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-12) ** (1 / 2.4) - 0.055)
srgb_inv = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
TAGS = "setparams=color_primaries=bt709:color_trc={trc}:colorspace=bt709:range=tv"
X265 = ["-c:v", "libx265", "-preset", "medium", "-tag:v", "hvc1"]


def encode(frames, name, bits, fmt="yuv420p", rate=("-crf", "16"), trc="bt709", flags="", fps=60, extra="", full_scale=65280):
    """frames: iterable of display-encoded float arrays (0-1) or integer arrays of the given depth; returns the file."""
    f = OUT / "video" / f"{name}.mp4"; f.parent.mkdir(parents=True, exist_ok=True)
    it = iter(frames); first = next(it); h, w = first.shape[:2]
    pix = "rgb24" if bits == 8 else "rgb48le"
    lossless = rate == "lossless"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{w}x{h}", "-framerate", str(fps), "-i", "-", "-vf", f"scale=out_color_matrix=bt709:out_range=tv{flags},{TAGS.format(trc=trc)}", *X265,
           "-x265-params", "log-level=error" + (":lossless=1" if lossless else "") + extra, *(() if lossless else rate), "-pix_fmt", fmt + ("10le" if bits == 10 else ""), str(f)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    def put(a):
        a = a if a.dtype in (np.uint8, np.uint16) else np.round(np.clip(a, 0, 1) * (255 if bits == 8 else 65535)).astype(np.uint8 if bits == 8 else np.uint16)
        if a.dtype == np.uint16 and full_scale != 65535:
            a = np.round(a * (full_scale / 65535.0)).astype(np.uint16)        # media.Encoder's correction
        p.stdin.write(np.ascontiguousarray(a).tobytes())
    put(first)
    for a in it:
        put(a)
    p.stdin.close()
    assert p.wait() == 0
    return f


def info(f):
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(f)], capture_output=True, text=True, check=True).stdout)
    s = r["streams"][0]
    return dict(size=(s["width"], s["height"]), pix=s["pix_fmt"], tags=[s.get(k) for k in ("color_range", "color_space", "color_primaries", "color_transfer", "chroma_location")], mbps=float(r["format"]["bit_rate"]) / 1e6, bytes=int(r["format"]["size"]))


def decoded(f, start=0, count=1, siting="left"):
    """Frames as R'G'B' floats, converted here from the limited-range BT.709 planes."""
    i = info(f); w, h = i["size"]; deep = "10" in i["pix"]; full = "444" in i["pix"]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"select=between(n\\,{start}\\,{start + count - 1})", "-fps_mode", "passthrough", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint16 if deep else np.uint8).astype(np.float32) / (4 if deep else 1)
    n = w * h * 3 if full else w * h * 3 // 2
    out = []
    for q in a.reshape(-1, n):
        y = q[:w * h].reshape(h, w)
        if full:
            u, v = q[w * h:2 * w * h].reshape(h, w), q[2 * w * h:].reshape(h, w)
        else:
            def up(c):
                r = np.repeat(c, 2, 0); r = np.where((np.arange(h) % 2 == 0)[:, None], 0.75 * r + 0.25 * np.roll(r, 1, 0), 0.75 * r + 0.25 * np.roll(r, -1, 0))
                o = np.empty((h, w), np.float32)
                if siting == "left":
                    o[:, ::2] = r; o[:, 1::2] = 0.5 * (r + np.roll(r, -1, 1))
                else:
                    o[:, ::2] = 0.75 * r + 0.25 * np.roll(r, 1, 1); o[:, 1::2] = 0.75 * r + 0.25 * np.roll(r, -1, 1)
                return o
            u, v = (up(q[w * h + k * w * h // 4: w * h + (k + 1) * w * h // 4].reshape(h // 2, w // 2)) for k in (0, 1))
        y, u, v = (y - 16) / 219, (u - 128) / 224, (v - 128) / 224
        r, b = y + 1.5748 * v, y + 1.8556 * u
        out.append(np.stack([r, (y - 0.2126 * r - 0.0722 * b) / 0.7152, b], -1))
    return np.stack(out).astype(np.float64)


def context():
    import moderngl
    return moderngl.create_standalone_context(require=330)


# ------------------------------------------------------------------------------------------------ studies
def chart_image():
    """1920 x 960: patches of 64 pixels (display-encoded values), gradients, and the names and regions of the patches."""
    img = np.zeros((960, 1920, 3)); regions = {}
    def row(y, name, cols):
        for i, c in enumerate(cols):
            img[y:y + 64, 64 * i:64 * (i + 1)] = c; regions[f"{name} {i}"] = (y + 16, 64 * i + 16)
    row(0, "grey", [[v] * 3 for v in np.linspace(0, 1, 30)])
    row(64, "near black", [[v / 255] * 3 for v in range(30)])
    prim = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 1, 1), (1, 0, 1), (1, 1, 0)]
    row(128, "saturated", [np.array(p) * v for v in (1.0, 0.5, 0.25, 0.75) for p in prim])
    lam = S.grid(2.0)
    bb = lambda t: (lambda c: np.maximum(c, 0) / np.maximum(c, 0).max())(S.to_srgb(S.xyz(lam, S.planck_lam(lam, float(t)))))
    row(192, "star", [srgb(v * bb(t)) for v in (0.9, 0.2) for t in (2800, 3600, 4700, 5800, 7500, 10000, 15000, 30000)])
    m = C.adaptation(R1.white_xy, R1.white_strength)
    hot = lambda t, y: (lambda c: srgb(np.clip(c * y / (c @ L), 0, 1)))(m @ bb(t))
    row(256, "disk", [hot(t, y) for y in (0.05, 0.22, 0.5, 0.75) for t in (12000, 20000, 29000, 50000)])
    g = np.linspace(0, 1, 1920)
    img[320:480] = g[None, :, None]; img[480:640] = (0.12 * g)[None, :, None]                       # full and dark gradients
    img[640:800] = srgb(0.02 * g)[None, :, None] * np.array([1.0, 0.75, 0.5])                          # a warm dark gradient
    return img, regions


def chart(ctx):
    img, reg = chart_image()
    Image.fromarray(np.round(img * 255).astype(np.uint8)).save(OUT / "chart.png")
    res = {}
    cases = {"8-bit 4:2:0 CRF 16 (current)": dict(bits=8), "8-bit 4:2:0 lossless": dict(bits=8, rate="lossless"), "10-bit 4:2:0 CRF 16": dict(bits=10), "10-bit 4:2:0 lossless": dict(bits=10, rate="lossless"), "10-bit 4:4:4 lossless": dict(bits=10, rate="lossless", fmt="yuv444p"),
             "10-bit 4:2:0 CRF 16, uncorrected (CINEMA-01/01)": dict(bits=10, full_scale=65535)}
    for lab, k in cases.items():
        f = encode([img] * 4, "chart-" + lab.split(" (")[0].replace(" ", "-").replace(":", "").replace(",", ""), **k); d = decoded(f, 2)[0]
        row = dict(info(f))
        for group in ("grey", "near black", "saturated", "star", "disk"):
            e = np.array([255 * (d[y:y + 32, x:x + 32].mean((0, 1)) - img[y + 8, x + 8]) for n, (y, x) in reg.items() if n.startswith(group)])
            row[group] = dict(rms=float(np.sqrt((e ** 2).mean())), worst=float(np.abs(e).max()), mean=float(e.mean()))
        for lab2, y in (("full gradient", 400), ("dark gradient", 560), ("warm dark gradient", 720)):
            q = d[y - 40:y + 40, :, 1].mean(0); s = np.convolve(q, np.ones(9) / 9, "same")[20:-20]; row[lab2] = dict(steps=int(np.unique(np.round(q * 1023)).size), falls=int((np.diff(s) < -1e-5).sum()))
        res[lab] = row; print(lab, json.dumps(row))
    return res


def players(ctx):
    """Our pipeline: display-linear light v -> sRGB code. A player may decode with any of these."""
    v = np.array([0.0005, 0.002, 0.01, 0.05, 0.18, 0.5, 0.9])
    bt709_inv = lambda c: np.where(c < 0.081, c / 4.5, ((c + 0.099) / 1.099) ** (1 / 0.45))
    disp = {"sRGB (piecewise)": srgb_inv, "power 2.2": lambda c: c ** 2.2, "BT.1886, 2.4, ideal black": lambda c: c ** 2.4, "inverse BT.709 camera curve": bt709_inv}
    enc = {"sRGB code (ours)": srgb, "power 1/2.4 code": lambda x: x ** (1 / 2.4), "power 1/2.2 code": lambda x: x ** (1 / 2.2), "BT.709 camera curve": lambda x: np.where(x < 0.018, 4.5 * x, 1.099 * x ** 0.45 - 0.099)}
    res = {}
    for a, f in enc.items():
        for b, g in disp.items():
            out = g(f(v)); res[f"{a} -> {b}"] = dict(light=dict(zip(map(str, v), map(float, np.round(out, 5)))), error_stops=dict(zip(map(str, v), np.round(np.log2(np.maximum(out, 1e-9) / v), 2).tolist())), contrast_exponent_midtones=float(np.log(g(f(np.array(0.5))) / g(f(np.array(0.05)))) / math.log(10)))
            print(a, "->", b, res[f"{a} -> {b}"]["error_stops"], round(res[f"{a} -> {b}"]["contrast_exponent_midtones"], 3))
    return res


def show(ctx, x, look, bits, seed=0):
    p = C.PostProcessor(look, context=ctx, bits=bits); p.load(x); p.display.seed = seed; a = p.show(); p.close()
    return a


def clip_frames(name):
    """30 scene-linear frames at 1920 x 960 (production schedule), rendered once."""
    d = OUT.parent / "frames" / f"clip-{name}"
    if not (d / "029.npy").exists():
        q = subprocess.run([sys.executable, __file__, "job", name], capture_output=True, text=True); assert (d / "029.npy").exists(), q.stderr[-1500:]
    return [np.load(d / f"{k:03d}.npy").astype(np.float32) for k in range(30)]


def job(name):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    d = OUT.parent / "frames" / f"clip-{name}"; d.mkdir(parents=True, exist_ok=True)
    t = min(F.film_states()[name][0], 299.5) if name != "horizon" else 239.75
    r = OfflineRenderer(replace(PRESETS["I6-R1"], width=1920, height=960), "RTX 3050"); shot = Shot(name, t, t + 0.5, 0.0, 0.0)
    for k in range(30):
        r.render(t + k / 60, shot); np.save(d / f"{k:03d}.npy", r.scene_linear(t + k / 60, shot).astype(np.float16))
    r.close()


def dither(ctx):
    res = {}
    for s in ("distant", "close-disk"):
        x = frame(s); ref = np.clip(show(ctx, x, replace(R1, dither=False), 32), 0, 1).astype(np.float64)
        y = ref.max(-1); g = np.abs(np.gradient(y)[0]) + np.abs(np.gradient(y)[1]); sm = (box(g, 9) < 0.002) & (y > 2 / 255) & (y < 60 / 255)
        band = lambda a: float(255 * (box(a[..., 1], 5)[sm] - box(ref[..., 1], 5)[sm]).std())
        for bits in (8, 10):
            q = 255 if bits == 8 else 65535
            for lab, frames in (("none", [show(ctx, x, replace(R1, dither=False), bits)] * 16), ("fixed", [show(ctx, x, R1, bits)] * 16), ("varying", [show(ctx, x, R1, bits, seed=k) for k in range(16)])):
                src = [a if a.dtype == np.uint8 else np.round(np.round(np.clip(a, 0, 1) * 1023) / 1023 * 65535).astype(np.uint16) for a in frames]
                for rl, rate in (("crf16", ("-crf", "16")), ("15 Mbit/s", ("-b:v", "15M", "-maxrate", "15M", "-bufsize", "15M"))):
                    f = encode(src, f"dither-{s}-{bits}-{lab}-{rl.replace(' ', '').replace('/', '')}", bits, rate=rate); d = decoded(f, 10, 4)
                    res[f"{s} {bits}-bit {lab} {rl}"] = dict(mbps=info(f)["mbps"], banding_before=band(src[10] / q), banding_decoded=band(d[0]), frame_to_frame_codes=float(255 * np.sqrt((np.diff(d[..., 1], axis=0) ** 2)[:, sm].mean())), smooth_pixels=int(sm.sum()))
                    print(s, bits, lab, rl, res[f"{s} {bits}-bit {lab} {rl}"], flush=True)
    return res


def rear(ctx):
    res = {}
    for s in ("cut-14rg", "photon-sphere", "horizon", "end"):
        x = frame(s); w = x.shape[1]; back = np.zeros(x.shape[:2], bool); back[:, : w // 4] = back[:, 3 * w // 4:] = True
        y = (x @ L)[back]; f = np.clip(show(ctx, x, replace(R1, dither=False), 32), 0, 1)
        e8, e10 = show(ctx, x, R1, 8), np.round(np.clip(show(ctx, x, R1, 10), 0, 1) * 1023)
        a = decoded(encode([e8] * 6, f"rear-{s}-8", 8), 4)[0]; b = decoded(encode([np.round(e10 / 1023 * 65535).astype(np.uint16)] * 6, f"rear-{s}-10", 10), 4)[0]
        lin = srgb_inv(f[back].astype(float)) @ L
        low = f[back].max(-1) * 255
        res[s] = dict(scene_luminance=dict(zip(("median", "p90", "p99", "p99.9"), map(float, np.percentile(y, (50, 90, 99, 99.9))))), no_light_at_all=float((y <= 0).mean()), display_linear_median=float(np.median(lin)),
                      below_half_8bit_step=float((low < 0.5).mean()), below_half_10bit_step=float((low < 0.125).mean()), zero_8bit=float((e8[back].max(-1) == 0).mean()), zero_10bit=float((e10[back].max(-1) == 0).mean()),
                      decoded_error_rms_codes=dict(eight=float(255 * np.sqrt(((a - f)[back] ** 2).mean())), ten=float(255 * np.sqrt(((b - f)[back] ** 2).mean()))),
                      light_kept=dict(eight_bit=float((srgb_inv(e8[back] / 255.0) @ L).sum() / lin.sum()), eight_bit_decoded=float((srgb_inv(np.clip(a[back], 0, 1)) @ L).sum() / lin.sum()), ten_bit_decoded=float((srgb_inv(np.clip(b[back], 0, 1)) @ L).sum() / lin.sum())))
        print(s, json.dumps(res[s]), flush=True)
    return res


def chroma(ctx):
    res = {}
    x = frame("distant")
    src = {b: show(ctx, x, replace(R1, dither=False), b if b == 8 else 32) for b in (8, 10)}
    ref = np.clip(src[10], 0, 1).astype(np.float64)
    k, d = layer("4k-distant-sky") @ L, layer("4k-distant-disk") @ L
    sat = ref.max(-1) - ref.min(-1)
    star = (d < 1e-6) & (k > np.percentile(k[k > 0], 99.7)); col = star & (sat > np.percentile(sat[star], 70))
    cases = {"8-bit RGB, no video": None, "10-bit 4:4:4 lossless": dict(bits=10, fmt="yuv444p", rate="lossless"), "8-bit 4:4:4 lossless": dict(bits=8, fmt="yuv444p", rate="lossless"), "10-bit 4:2:0 lossless": dict(bits=10, rate="lossless"), "8-bit 4:2:0 lossless": dict(bits=8, rate="lossless"),
             "10-bit 4:4:4 CRF 16": dict(bits=10, fmt="yuv444p"), "10-bit 4:2:0 CRF 16": dict(bits=10), "10-bit 4:2:0 lossless, read with the wrong siting": dict(bits=10, rate="lossless")}
    for lab, c in cases.items():
        if c is None:
            q = src[8] / 255.0
        else:
            f = encode([src[c["bits"]] if c["bits"] == 8 else ref] * 3, "chroma-" + lab.replace(" ", "-").replace(":", "").replace(",", ""), **c); q = np.clip(decoded(f, 1, siting="centre" if "wrong" in lab else "left")[0], 0, 1)
        e = 255 * (q - ref); lum = e @ L; chrom = e - lum[..., None]
        res[lab] = dict(star_rms=float(np.sqrt((e[star] ** 2).mean())), brightness_rms=float(np.sqrt((lum[star] ** 2).mean())), colour_rms=float(np.sqrt((chrom[star] ** 2).mean())), coloured_star_colour_rms=float(np.sqrt((chrom[col] ** 2).mean())), saturation_kept=float((q[col].max(-1) - q[col].min(-1)).mean() / sat[col].mean()))
        print(lab, json.dumps(res[lab]), flush=True)
    # angular size: the same stars at a smaller output
    return res


def moving(ctx):
    res = {}
    for s in ("close-disk", "distant"):
        xs = clip_frames(s)
        p = C.PostProcessor(replace(R1, dither=False), context=ctx, bits=32); ref = []
        for x in xs:
            p.load(x); ref.append(np.clip(p.show(), 0, 1))
        p.close()
        ref = np.stack(ref).astype(np.float32); lin = srgb_inv(ref) @ L
        dk = lin.mean(0) > 0.05
        d2 = lambda v: float(np.percentile(np.abs(v[:-2] - 2 * v[1:-1] + v[2:])[:, dk] / (4 * v.mean(0)[dk]), 99))
        res[f"{s} display, no dither"] = dict(second_difference_p99=d2(lin))
        for bits, seed in ((8, "fixed"), (8, "varying"), (10, "fixed"), (10, "varying")):
            q = C.PostProcessor(R1, context=ctx, bits=bits); src = []
            for k, x in enumerate(xs):
                q.load(x); q.display.seed = 0 if seed == "fixed" else k; a = q.show(); src.append(a if bits == 8 else np.round(np.round(np.clip(a, 0, 1) * 1023) / 1023 * 65535).astype(np.uint16))
            q.close()
            for rl, rate in (("crf16", ("-crf", "16")), ("4 Mbit/s (60 at 8K)", ("-b:v", "3750k", "-maxrate", "3750k", "-bufsize", "3750k")), ("11 Mbit/s (180 at 8K)", ("-b:v", "11250k", "-maxrate", "11250k", "-bufsize", "11250k"))):
                f = encode(src, f"moving-{s}-{bits}-{seed}-{rl.split()[0]}", bits, rate=rate); d = np.clip(decoded(f, 0, 30), 0, 1)
                e = 255 * (d - ref); black = (ref.max(-1) < 1 / 255).all(0)
                res[f"{s} {bits}-bit {seed} {rl}"] = dict(mbps=info(f)["mbps"], disk_rms=float(np.sqrt((e[:, dk] ** 2).mean())), rest_rms=float(np.sqrt((e[:, ~dk] ** 2).mean())), second_difference_p99=d2(srgb_inv(d) @ L), flicker_in_black_codes=float(255 * np.sqrt((np.diff(d[..., 1], axis=0)[:, black] ** 2).mean())) if black.sum() > 100 else None)
                print(s, bits, seed, rl, json.dumps(res[f"{s} {bits}-bit {seed} {rl}"]), flush=True)
    return res


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "job":
        job(sys.argv[2])
    else:
        ctx = context()
        for n in sys.argv[1:] or ("chart", "players", "dither", "rear", "chroma", "moving"):
            print("==", n, flush=True); r = globals()[n](ctx); (OUT / f"{n}.json").write_text(json.dumps(r, indent=1))
