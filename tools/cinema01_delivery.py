"""CINEMA-01/01 sections 17, 19, 20, 22-24.
  encode    8- and 10-bit HEVC of held 4K panoramas against the unquantised display values, by region
  quest     the headset comparison: 8K monoscopic HEVC, four states, four looks each (quest/)
  crops     native 8K crops and headset-like views
  crossing  order 5+ under each look: display codes if removed or 20% wrong
  motion    0.5 s clips (1920 x 960 panoramas), legacy against I6-DEV, per-pixel variation; a star crossing pixels
  bench     8K frames with both displays, one process each
Run: python tools/cinema01_delivery.py <study> ..."""
import json
import math
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, media, spectral as S  # noqa: E402
from cinema01_looks import BASE, FOV, Legacy, decode, frame, layer  # noqa: E402

L = S.SRGB_TO_XYZ[1]
LOOKS = (("A", "legacy display"), ("B", "C0"), ("C", "C1"), ("D", "C3"))


def context():
    import moderngl
    return moderngl.create_standalone_context(require=330)


def decode_yuv(f, frame_index, w=3840, h=1920):
    """A decoded frame as R'G'B' (0-1), converted here from the limited-range BT.709 planes (bilinear chroma)."""
    deep = media.probe(f)["pix_fmt"].endswith("10le")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"select=eq(n\\,{frame_index})", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint16 if deep else np.uint8).astype(np.float32) / (4 if deep else 1)
    y = a[:w * h].reshape(h, w)
    u, v = (a[w * h + k * w * h // 4: w * h + (k + 1) * w * h // 4].reshape(h // 2, w // 2) for k in (0, 1))

    def up(c):                                     # chroma samples lie between luma rows and on even columns (left siting)
        r = np.repeat(c, 2, 0)
        r = np.where((np.arange(h) % 2 == 0)[:, None], 0.75 * r + 0.25 * np.roll(r, 1, 0), 0.75 * r + 0.25 * np.roll(r, -1, 0))
        out = np.empty((h, w), np.float32); out[:, ::2] = r; out[:, 1::2] = 0.5 * (r + np.roll(r, -1, 1))
        return out
    y, u, v = (y - 16) / 219, (up(u) - 128) / 224, (up(v) - 128) / 224
    r, b = y + 1.5748 * v, y + 1.8556 * u
    return np.clip(np.stack([r, (y - 0.2126 * r - 0.0722 * b) / 0.7152, b], -1), 0, 1).astype(np.float64)


def encode():
    out = BASE / "encode"; out.mkdir(parents=True, exist_ok=True)
    ctx, res = context(), {}
    look = C.LOOKS["C1"]
    for s in ("distant", "cut-14rg", "end"):
        x = frame(s); disk = layer(f"4k-{s}-disk") @ L; sky = layer(f"4k-{s}-sky") @ L
        p = C.PostProcessor(replace(look, dither=False), context=ctx, bits=32); p.load(x); ref = np.clip(p.show(), 0, 1).astype(np.float64); p.close()
        src = {}
        for lab, bits, dither in (("8-bit", 8, False), ("8-bit dithered", 8, True), ("10-bit dithered", 10, True)):
            q = C.PostProcessor(replace(look, dither=dither), context=ctx, bits=bits); q.load(x); v = q.show(); q.close()
            src[lab] = v if bits == 8 else np.round(np.clip(v, 0, 1) * 65535).astype(np.uint16)
        y = ref.max(-1)
        bg = np.abs(np.gradient(y)[0]) + np.abs(np.gradient(y)[1])
        from light02_analyse import box
        smooth = (box(bg, 9) < 0.002) & (y > 2 / 255) & (y < 40 / 255)
        regions = {"disk": disk > 0.05, "faint sky": (disk < 1e-6) & (y > 1 / 255) & (y < 20 / 255), "stars": (disk < 1e-6) & (sky > np.percentile(sky[sky > 0], 99.7)), "smooth dark": smooth, "black": x.max(-1) <= 0}
        for lab, codec, rate in (("8-bit", "hevc-master", None), ("8-bit dithered", "hevc-master", None), ("10-bit dithered", "hevc-master10", None), ("8-bit dithered", "hevc-master", 60), ("10-bit dithered", "hevc-master10", 60)):
            name = f"{s}-{lab.replace(' ', '-')}-{'crf16' if rate is None else '60Mbps-8K-share'}"
            f = out / f"{name}.mp4"
            saved = media.CODECS[codec]
            if rate:                        # the 4K frame's share of a 60 Mbit/s 8K stream
                a = [v for v in saved[1]]; i = a.index("-crf"); a[i:i + 2] = ["-b:v", "15M", "-maxrate", "15M", "-bufsize", "15M"]
                media.CODECS[codec] = (saved[0], a)
            try:
                e = media.Encoder(f, (3840, 1920), 60, codec, None, True)
                for _ in range(24):
                    e.write(src[lab])
                e.close()
            finally:
                media.CODECS[codec] = saved
            d = decode_yuv(f, 20)
            row = dict(bitrate_mbps=float(media.probe(f)["bit_rate"]) / 1e6, pix_fmt=media.probe(f)["pix_fmt"], color=media.probe(f)["color"], boxes=len(media.probe(f)["spherical_boxes"]))
            for r, m in regions.items():
                if m.sum() > 100:
                    err = 255 * (d[m] - ref[m])
                    row[r] = dict(rms_codes=float(np.sqrt((err ** 2).mean())), mean_codes=float(err.mean()))
            if smooth.sum() > 100:
                k = box(d[..., 1], 5)[smooth] - box(ref[..., 1], 5)[smooth]           # what remains after the eye averages 5 x 5 pixels: banding
                row["banding_rms_codes"] = float(255 * k.std())
            m = regions["stars"]
            row["star_peak_kept"] = float(np.median(d[m].max(-1) / ref[m].max(-1)))
            res[name] = row; print(name, json.dumps(row), flush=True)
    (out / "encode.json").write_text(json.dumps(res, indent=1))


def presented(ctx, legacy, state):
    x = layer(f"8k-{state}")
    p = C.PostProcessor(C.LOOKS["C1"], context=ctx)
    p.load(x)
    out = {}
    for k, name in LOOKS:
        if name.startswith("legacy"):
            out[k] = legacy(x)
        else:
            p.set(C.LOOKS[name]); out[k] = p.show()
    p.close()
    return out


def label(img, text):
    """A small letter 48 degrees below the forward direction, drawn upright in the panorama."""
    h, w = img.shape[:2]
    scale = int(w / 360 * 5)
    t = Image.new("L", (scale * 2, scale * 2)); d = ImageDraw.Draw(t)
    try:
        font = ImageFont.truetype("segoeui.ttf", scale)
    except OSError:
        font = ImageFont.load_default(scale)
    d.text((scale, scale), text, fill=170, font=font, anchor="mm")
    t = np.asarray(t.resize((int(scale * 2 / math.cos(math.radians(48))), scale * 2)))
    y0, x0 = int(h * (0.5 + 48 / 180)) - t.shape[0] // 2, w // 2 - t.shape[1] // 2
    out = img.copy()
    q = out[y0:y0 + t.shape[0], x0:x0 + t.shape[1]]
    q[...] = np.maximum(q * (1 - t[..., None] / 255.0), t[..., None]).astype(np.uint8)
    return out


def quest():
    out = BASE / "quest"; out.mkdir(parents=True, exist_ok=True)
    ctx = context(); legacy = Legacy(ctx)
    f = out / "cinema-01-01-comparison-8k-mono-360.mp4"
    e = media.Encoder(f, (7680, 3840), 30, "hevc-master", None, True)
    order, n, t0 = [], 0, time.time()
    for s in ("distant", "cut-14rg", "photon-sphere", "end"):
        im = presented(ctx, legacy, s)
        for k, name in LOOKS:
            v = label(im[k], k)
            for _ in range(120):
                e.write(v)
            order.append(dict(seconds=[n / 30, (n + 120) / 30], state=s, letter=k, look=name)); n += 120
            print(s, k, round(time.time() - t0), "s", flush=True)
    r = e.close()
    (out / "quest.json").write_text(json.dumps(dict(order=order, file=media.probe(f), encode_s=time.time() - t0), indent=1))
    print(json.dumps(media.probe(f)))


def crops():
    out = BASE / "native"; out.mkdir(parents=True, exist_ok=True)
    ctx = context(); legacy = Legacy(ctx)
    for s, (u, v), views in (("distant", (0.5, 0.5), ((0, 0, 50),)), ("cut-14rg", (0.44, 0.60), ((0, -10, FOV), (110, 10, FOV))), ("photon-sphere", (0.63, 0.48), ((48, 4, FOV), (180, 0, FOV))), ("end", (0.69, 0.47), ((66, 5, FOV), (180, 0, FOV)))):
        im = presented(ctx, legacy, s)
        cx, cy = int(u * 7680), int(v * 3840)
        for k, name in LOOKS:
            Image.fromarray(im[k][cy - 512:cy + 512, cx - 512:cx + 512]).save(out / f"{s}-{k}-{name.split()[0]}-native.png")
            for yaw, pitch, fov in views:
                Image.fromarray(C.view(im[k], yaw, pitch, fov, 1440)).resize((960, 960), Image.LANCZOS).save(out / f"{s}-{k}-{name.split()[0]}-view{yaw}.png")
            if k in "AC":
                Image.fromarray(im[k]).resize((1920, 960), Image.LANCZOS).save(out / f"{s}-{k}-{name.split()[0]}-sphere.png")
    for s, n in (("seam", (180, 0)), ("zenith", (0, 90)), ("nadir", (0, -90))):
        Image.fromarray(C.view(presented(ctx, legacy, "cut-14rg")["C"], *n, FOV, 1440)).resize((960, 960), Image.LANCZOS).save(out / f"cut-14rg-C-{s}.png")


def crossing():
    ctx, res = context(), {}
    legacy = Legacy(ctx)
    for s in ("horizon", "end"):
        x, o = frame(s), layer(f"4k-{s}-order-5")
        p = C.PostProcessor(replace(C.LOOKS["C1"], dither=False), context=ctx)
        for k, name in LOOKS:
            def show(q):
                if name.startswith("legacy"):
                    return legacy(q).astype(int)
                p.set(replace(C.LOOKS[name], dither=False)); p.load(q); return p.show().astype(int)
            a = show(x)
            res[f"{s} {name}"] = {lab: dict(max_codes=int((d := np.abs(show(x + f * o) - a)).max()), pixels_over_2=int((d.max(-1) > 2).sum())) for lab, f in (("removed", -1.0), ("20% too bright", 0.2))}
            print(s, name, res[f"{s} {name}"])
        p.close()
    (BASE / "crossing.json").write_text(json.dumps(res, indent=1))


def motion_job(clip, kind):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    d = BASE / "motion" / clip / kind; d.mkdir(parents=True, exist_ok=True)
    start = 239.75 if clip == "horizon" else F.film_states()[clip][0]
    start = min(start, 299.5)
    r = OfflineRenderer(replace(PRESETS["I6-DEV" if kind == "cinema" else "I5-B"], width=1920, height=960), "RTX 3050")
    shot = Shot(clip, start, start + 0.5, 0.0, 0.0)
    v = []
    for k in range(30):
        rgb, _ = r.render(start + k / 60, shot)
        Image.fromarray(rgb).save(d / f"{k:03d}.png"); v.append((decode(rgb) @ L).astype(np.float32))
    r.close()
    v = np.stack(v); m = v.mean(0) > 2e-3
    d2 = np.abs(v[:-2] - 2 * v[1:-1] + v[2:])[:, m] / (4 * v.mean(0)[m])
    lat = np.cos((0.5 - (np.arange(960) + 0.5) / 960) * np.pi)[:, None] * np.ones(1920)
    mean = np.array([np.average(q, weights=lat) for q in v])
    (d / "stats.json").write_text(json.dumps(dict(second_difference=dict(zip(("p50", "p95", "p99"), map(float, np.percentile(d2, (50, 95, 99))))), frame_mean_step_max=float(np.abs(np.diff(mean) / mean[:-1]).max()), mean=[float(mean[0]), float(mean[-1])])))


def motion():
    import cinema01_bloom as B
    res = {}
    for clip in ("distant", "close-disk", "horizon", "end"):
        for kind in ("legacy", "cinema"):
            p = BASE / "motion" / clip / kind / "stats.json"
            if not p.exists():
                q = subprocess.run([sys.executable, __file__, "job", "motion", clip, kind], capture_output=True, text=True)
                if not p.exists():
                    print("FAILED", clip, kind, q.stderr[-1500:]); continue
            res[f"{clip} {kind}"] = json.loads(p.read_text()); print(clip, kind, res[f"{clip} {kind}"], flush=True)
        b = BASE / "motion" / clip
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "60", "-i", str(b / "legacy/%03d.png"), "-framerate", "60", "-i", str(b / "cinema/%03d.png"), "-filter_complex", "vstack=inputs=2", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(BASE / "motion" / f"{clip}.mp4")], check=True)
    # one star drifting 2 pixels in 16 steps at the 8K pitch: the light in its halo beyond 0.25 degrees
    ctx = context(); p = C.PostProcessor(C.Look(glare="compact"), context=ctx)
    w, h = 7680, 3840; om = B.solid_angle(w, h)[:, None]; la, lo = B.directions(w, h)
    old, new = [], []
    for k in range(16):
        lon = math.radians(360 / w * (k / 8)); s, _ = B.star(w, h, 0.0, lon, 1e-4, 0.03)
        rgb = np.repeat(s[..., None], 3, 2).astype(np.float32)
        p.load(rgb); lv = p.scattered()[1]
        g = lv[1][..., 0]; hh, ww = g.shape
        new.append(float(g[hh // 2, ww // 2 + 4]))                # a fixed direction beside the star, 0.8 degrees away
        b = B.legacy_bloom(ctx, rgb)
        old.append(float(b[h // 4, w // 4 + 2]))
    res["drifting star"] = dict(legacy_smoothness=float(np.abs(np.diff(old, 2)).max() / np.mean(old)), cinema_smoothness=float(np.abs(np.diff(new, 2)).max() / np.mean(new)), legacy=old, cinema=new)
    print("drifting star", {k: v for k, v in res["drifting star"].items() if "smooth" in k})
    (BASE / "motion/motion.json").write_text(json.dumps(res, indent=1))


def bench_job(state, kind, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_hdr import Sampler, gpu_memory_mib
    import light01_frequency as F
    base = gpu_memory_mib(); s = Sampler(); s.start()
    c = {"legacy": PRESETS["I5-B"], "cinema": PRESETS["I6-DEV"], "cinema-10bit": replace(PRESETS["I6-DEV"], output_bits=10), "legacy-again": PRESETS["I5-B"]}[kind]
    r = OfflineRenderer(c, "RTX 3050", profile=True)
    t = F.film_states()[state][0]; shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot); w = []
    for _ in range(2):
        b = time.perf_counter(); _, m = r.render(t, shot); w.append((time.perf_counter() - b, m["timing"]["display_s"], m["timing"]["readback_s"]))
    a = min(w)
    Path(out).write_text(json.dumps(dict(state=state, display=kind, warm_s=a[0], display_s=a[1], readback_s=a[2], glare_mib=getattr(r.view.display, "nbytes", 0) / 2 ** 20, gpu_increase_mib=s.peak - base, renderer=r.renderer)))
    s.running = False; r.close()


def bench():
    out, rows = BASE / "bench", []; out.mkdir(parents=True, exist_ok=True)
    for st in ("cut-14rg", "photon-sphere"):
        for k in ("legacy", "cinema", "cinema-10bit", "legacy-again"):
            p = out / f"{st}-{k}.json"
            if not p.exists():
                q = subprocess.run([sys.executable, __file__, "job", "bench", st, k, str(p)], capture_output=True, text=True)
                if not p.exists():
                    print("FAILED", st, k, q.stderr[-1500:]); continue
            rows.append(json.loads(p.read_text())); print(rows[-1], flush=True)
    (out / "bench.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "job":
        {"motion": motion_job, "bench": bench_job}[sys.argv[2]](*sys.argv[3:])
    else:
        for a in sys.argv[1:]:
            globals()[a]()
