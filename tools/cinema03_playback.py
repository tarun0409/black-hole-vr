"""CINEMA-01/03 sections 8-10: playback diagnostics. Nothing here uploads anything.
  calibrate   calibration-*.mp4: a response panel (the same code values for everyone), then the same display-linear pictures
              through three codes: P sRGB, Q power 1/2.2, R power 1/2.4 (BT.1886 with ideal black). 10-bit 7680 x 3840,
              8-bit 7200 x 3600, the 10-bit file again with an sRGB transfer tag (identical samples), a 4K copy
  youtube     youtube-test-*.mp4: a short 10-bit source for an eventual unlisted upload: panel, chart, stars, rear view (held), and
              two real moving 8K shots (film start and 14 r_g)
  lines       lines-*.mp4: the line-matching rows alone, in two thicknesses, with the matches expected from each kind of player
  check       the files decoded again: levels, and what the panel's matches would read on each display
Run from the project venv: python tools/cinema03_playback.py calibrate|youtube|lines|check"""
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
from cosmic_engine import cinema as C, delivery as D, media, spectral as S  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01"
OUT = BASE / "03/playback"
I6 = replace(C.LOOKS["I6"], dither=False)
L = np.array([0.2126, 0.7152, 0.0722])
CODES = {"P": ("srgb", "sRGB code"), "Q": ("power 2.2", "1/2.2 code"), "R": ("power 2.4", "1/2.4 code (BT.1886, ideal black)")}
NEAR_BLACK = (0, 2, 4, 6, 8, 10, 13, 16, 20, 24, 28, 32)
DARK, DARK_SET = 48, (30, 31, 32, 33, 34, 35, 36, 37, 38)                      # lines of code 48 and 0, half and half
BRIGHT, BRIGHT_SET = 255, (128, 131, 134, 137, 140, 143, 146, 149, 152)        # one line in four at 255
FPS = 30


def text(img, at, s, size, code=90):
    """Text at pixel (x, y) in an 8-bit-code float image."""
    box = Image.new("L", (int(size * 0.7 * len(s)) + 20, int(size * 1.4))); ImageDraw.Draw(box).text((4, 0), s, font=ImageFont.load_default(size), fill=255)
    m = np.asarray(box, np.float32)[..., None] / 255; x, y = at; h, w = m.shape[:2]; v = img[y:y + h, x:x + w]; v[:] = v * (1 - m[:v.shape[0], :v.shape[1]]) + code * m[:v.shape[0], :v.shape[1]]


def predicted():
    """The solid code that matches each line pattern on each display."""
    out = {}
    for n, g in {"sRGB": "srgb", "2.2": "power 2.2", "2.4": "power 2.4"}.items():
        inv = lambda light: 255 * float(D.encode(light, g)); out[n] = dict(dark_row=inv(0.5 * float(D.decode(DARK / 255, g))), bright_row=inv(0.25 * float(D.decode(BRIGHT / 255, g))))
    return out


def response(w, part, thick=1):
    """Code values 0-255 (float), the same whatever the delivery code, around the forward direction: "dark" (rows 1 and 2) and
    "bright" (row 3) are separate pictures, or the white lines would veil the near-black squares."""
    h, k = w // 2, w / 7680; img = np.zeros((h, w, 3), np.float32); px = lambda v: int(round(v * k)); where = {}
    x0, y0 = w // 2 - px(1080), h // 2 - px(620)
    if part == "dark":
        text(img, (x0, y0), "1  Darkest square you can see?", px(56), 60)
    for i, c in enumerate(NEAR_BLACK if part == "dark" else ()):
        x, y = x0 + px(180) * i, y0 + px(90); img[y:y + px(160), x:x + px(160)] = c; text(img, (x + px(40), y + px(165)), str(c), px(40), 60); where[f"near black {c}"] = (y, x, px(160), px(160))
    for r, (title, on, per, level, options) in enumerate((("2  Squint: which square melts into the lines?", 4, 8, DARK, DARK_SET), ("3  Squint: which square melts into the lines?", 4, 16, BRIGHT, BRIGHT_SET))):
        if (r == 0) != (part == "dark"):
            continue
        y = y0 + px(390 + 420 * r); text(img, (x0, y), title, px(56)); y += px(80)
        rows = np.arange(px(240)); line = np.where(rows % (per * thick) < on * thick, level, 0.0); img[y:y + px(240), x0:x0 + px(2160)] = line[:, None, None]; where[f"lines {level}"] = (y, x0 + px(2), px(240) // per * per, px(36))
        for i, c in enumerate(options):
            x = x0 + px(60) + px(236) * i; img[y + px(60):y + px(180), x:x + px(150)] = c; text(img, (x + px(40), y + px(245)), str(c), px(36)); where[f"match {level} {c}"] = (y + px(60), x, px(120), px(150))
    return img, where


def chart(w):
    """Display-linear targets (0-1): greys, near black, gradients, stars, blueshifted M giants, disk colours."""
    h, k = w // 2, w / 7680; img = np.zeros((h, w, 3), np.float32); px = lambda v: int(round(v * k)); where = {}
    lam = S.grid(2.0); unit = lambda c: np.maximum(c, 0) / np.maximum(c, 0).max(); bb = lambda t: unit(S.to_srgb(S.xyz(lam, S.planck_lam(lam, float(t)))))
    adapt = C.adaptation(I6.white_xy, I6.white_strength); hot = lambda t, y: (lambda c: np.clip(c * y / (c @ L), 0, 1))(np.maximum(adapt @ bb(t), 0))
    giant = lambda t, y: (lambda c: np.clip(c * y / (c @ L), 0, 1))(np.maximum(bb(t), 0))
    rows = (("near black, light x 10^-4", [(v * 1e-4,) * 3 for v in (2, 4, 7, 10, 15, 25, 40, 60, 90, 140, 200, 300)]), ("grey", [(v,) * 3 for v in (0.03, 0.05, 0.08, 0.12, 0.18, 0.25, 0.35, 0.45, 0.6, 0.75, 0.9, 1.0)]),
            ("stars 2,800-30,000 K", [tuple(v * bb(t)) for v in (0.7, 0.1) for t in (2800, 3600, 4700, 5800, 10000, 30000)]), ("warm and disk", [tuple(giant(t, y)) for t, y in ((2400, 0.03), (2800, 0.08), (3200, 0.2), (3600, 0.4))] + [tuple(hot(t, y)) for t in (12000, 29000) for y in (0.05, 0.22, 0.5, 0.75)]))
    x0, y0 = w // 2 - px(1080), h // 2 - px(620)
    for r, (n, cols) in enumerate(rows):
        for i, c in enumerate(cols):
            y, x = y0 + px(190) * r, x0 + px(180) * i; img[y:y + px(160), x:x + px(160)] = c; where[f"{n} {i}"] = (y, x, px(160), px(160))
    g = np.linspace(0, 1, px(2160), dtype=np.float32)
    for r, (top, tint) in enumerate(((0.004, (1, 1, 1)), (0.04, (1, 1, 1)), (1.0, (1, 1, 1)))):
        y = y0 + px(780 + 170 * r); img[y:y + px(140), x0:x0 + px(2160)] = (top * g)[None, :, None] * np.array(tint)
    return img, where


def resized(a, w):
    return a if a.shape[1] == w else np.stack([np.asarray(Image.fromarray(a[..., c]).resize((w, w // 2), Image.LANCZOS)) for c in range(3)], -1)


def quantise(code, bits):
    """0-1 codes to the encoder's format with the renderer's dither (triangular, half a step, fixed, none on pure black)."""
    h, w = code.shape[:2]; r = np.random.default_rng(0); n = (r.random((h, w), np.float32) - r.random((h, w), np.float32)) * 0.5; q = 255 if bits == 8 else 1023
    out = np.empty(code.shape, np.uint8 if bits == 8 else np.uint16)
    for c in range(3):
        v = np.clip(np.round(code[..., c] * q + n * (code[..., c] > 0)), 0, q); out[..., c] = v if bits == 8 else np.round(v * (65535 / 1023))
    return out


def scene(ctx, place, transfer):
    x = np.load({"close-disk": BASE / "02/frames/8k-close-disk.npy"}.get(place, BASE / f"01/frames/8k-{place}.npy")).astype(np.float32)
    p = C.PostProcessor(replace(I6, transfer=transfer), context=ctx, bits=32); p.load(x); a = np.clip(p.show(), 0, 1); p.close()
    return a


def marked(code, letter):
    """A small letter 48 degrees below the forward direction."""
    a = code * 255; h, w = a.shape[:2]; text(a, (w // 2 - 30, int(h * (0.5 + 48 / 180))), letter, w // 64, 110)
    return a / 255


SEGMENTS = [("response, dark", None, 12), ("response, bright", None, 6)] + [(n, k, s) for n, s in (("chart", 5), ("film start, forward", 4), ("photon sphere, rear view turned to the front", 4), ("close disk", 4)) for k in "PQR"]


def picture(ctx, name, letter, w):
    if name.startswith("response"):
        return response(w, name.split()[-1])[0] / 255
    if name == "chart":
        return marked(D.encode(chart(w)[0], CODES[letter][0]).astype(np.float32), letter)
    a = scene(ctx, {"film": "distant", "phot": "photon-sphere", "clos": "close-disk"}[name[:4]], CODES[letter][0])
    return marked(resized(np.roll(a, a.shape[1] // 2, 1) if "rear" in name else a, w), letter)


def calibrate():
    import moderngl
    OUT.mkdir(parents=True, exist_ok=True); ctx = moderngl.create_standalone_context(require=330); t0 = time.time(); order, t = [], 0
    for n, k, s in SEGMENTS:
        order.append(dict(seconds=[t, t + s], picture=n, letter=k, code=CODES[k][1] if k else "fixed code values")); t += s
    for name, w, bits in (("calibration-7680x3840-10bit-mono-360", 7680, 10), ("calibration-7200x3600-8bit-mono-360", 7200, 8)):
        e = media.Encoder(OUT / f"{name}.mp4", (w, w // 2), FPS, "hevc-light10" if bits == 10 else "hevc-master", None, True)
        for n, k, s in SEGMENTS:
            f = quantise(picture(ctx, n, k, w), bits)
            for _ in range(s * FPS):
                e.write(f)
            print(name, n, k, round(time.time() - t0), "s", flush=True)
        e.close()
    src = OUT / "calibration-7680x3840-10bit-mono-360.mp4"
    tag = OUT / "t.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c", "copy", "-bsf:v", "hevc_metadata=transfer_characteristics=13", "-color_trc", "iec61966-2-1", "-tag:v", "hvc1", str(tag)], check=True)
    media.make_spherical(tag, OUT / "calibration-7680x3840-10bit-srgb-tag-mono-360.mp4"); tag.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=3840:1920:flags=area,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", "-c:v", "libx265", "-preset", "medium", "-crf", "16", "-tag:v", "hvc1", "-x265-params", "log-level=error", "-pix_fmt", "yuv420p", str(tag)], check=True)
    media.make_spherical(tag, OUT / "calibration-compact-3840x1920-8bit-mono-360.mp4"); tag.unlink()
    (OUT / "calibration.json").write_text(json.dumps(dict(order=order, codes={k: v[1] for k, v in CODES.items()}, predicted_matches=predicted(), files={f.name: media.probe(f) for f in sorted(OUT.glob("calibration*.mp4"))}), indent=1)); print("calibration done", round(time.time() - t0))


def youtube():
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    OUT.mkdir(parents=True, exist_ok=True); t0 = time.time(); cfg = replace(PRESETS["I6-REF"], fps=FPS) if hasattr(PRESETS["I6-REF"], "fps") else PRESETS["I6-REF"]
    r = OfflineRenderer(cfg, "RTX 3050"); name = OUT / "youtube-test-7680x3840-10bit-mono-360.mp4"; order, t = [], 0
    e = media.Encoder(name, (7680, 3840), FPS, "hevc-light10", None, True)
    def hold(label, f, s):
        nonlocal t
        for _ in range(s * FPS):
            e.write(f)
        order.append(dict(seconds=[t, t + s], picture=label)); t += s; print(label, round(time.time() - t0), flush=True)
    hold("response, dark", quantise(response(7680, "dark")[0] / 255, 10), 5); hold("response, bright", quantise(response(7680, "bright")[0] / 255, 10), 3); hold("chart (sRGB code)", quantise(D.encode(chart(7680)[0], "srgb").astype(np.float32), 10), 5)
    hold("photon sphere, rear view turned to the front", quantise(np.roll(scene(r.ctx, "photon-sphere", "srgb"), 3840, 1), 10), 4)
    for s in ("distant", "cut-14rg"):
        a = F.film_states()[s][0]; shot = Shot(s, a, a + 4, 0.0, 0.0)
        for k in range(4 * FPS):
            e.write(r.render(a + k / FPS, shot)[0])
        order.append(dict(seconds=[t, t + 4], picture=f"moving: {s}", film_seconds=[a, a + 4])); t += 4; print(s, round(time.time() - t0), flush=True)
    e.close(); (OUT / "youtube.json").write_text(json.dumps(dict(order=order, preset=cfg.digest(), full_preset=PRESETS["I6-REF"].digest(), renderer=r.renderer, file=media.probe(name)), indent=1)); r.close(); print("youtube done", round(time.time() - t0))


def lines():
    """lines-*.mp4: rows 2 and 3 with lines of 4 and of 8 pixels. A player that blends neighbouring pixels in code values loses
    light at every edge; twice as thick lines lose half as much, so two thicknesses show whether that happens."""
    name = OUT / "lines-7680x3840-10bit-mono-360.mp4"; e = media.Encoder(name, (7680, 3840), 15, "hevc-light10", None, True); order, t = [], 0
    for part in ("dark", "bright"):
        for thick in (1, 2):
            img = response(7680, part, thick)[0]
            if part == "dark":
                img[: 3840 // 2 - 260] = 0                                        # the lines only
            text(img, (2760, 3840 // 2 + 420), f"lines of {4 * thick} pixels", 56, 60); f = quantise(img / 255, 10)
            for _ in range(8 * 15):
                e.write(f)
            order.append(dict(seconds=[t, t + 8], row=part, line_pixels=4 * thick)); t += 8; print("lines", part, thick, flush=True)
    e.close(); res = dict(order=order, file=media.probe(name), matches={})
    rng = np.random.default_rng(0)
    for part, level, on, per, curve_set in (("dark", DARK, 4, 8, DARK_SET), ("bright", BRIGHT, 4, 16, BRIGHT_SET)):
        for thick in (1, 2):
            row = np.where(np.arange(per * thick) % (per * thick) < on * thick, level / 255, 0.0); u = rng.random(400000) * row.size; i = np.floor(u).astype(int); f = u - i
            near, far = row[i], row[(i + 1) % row.size]
            for disp, g in (("sRGB", "srgb"), ("2.2", "power 2.2"), ("2.4", "power 2.4")):
                light = D.decode(near, g) * (1 - f) + D.decode(far, g) * f; code = D.decode(near * (1 - f) + far * f, g)
                res["matches"][f"{part}, {4 * thick} px, {disp}"] = dict(blending_light=round(255 * float(D.encode(light.mean(), g)), 1), blending_codes=round(255 * float(D.encode(code.mean(), g)), 1))
    for k, v in res["matches"].items(): print(k, v)
    (OUT / "lines.json").write_text(json.dumps(res, indent=1))


def check():
    """Decode the files: patch levels, and the response panel as each display would show it."""
    import cinema02_delivery as D2
    res = {"predicted_matches": predicted()}
    for f in sorted(OUT.glob("*.mp4")):
        if f.name.startswith("lines"):
            continue
        q = media.probe(f); w = q["width"]; yt = "youtube" in f.name; parts = {k: (*response(w, k), D2.decoded(f, n * FPS, 1)[0].astype(np.float32) * 255) for k, n in (("dark", 2), ("bright", 6 if yt else 14))}
        row = dict(width=w, color=q["color"], pix_fmt=q["pix_fmt"], profile=q["profile"], level=q["level"], spherical_boxes=len(q["spherical_boxes"]), mbps=float(q["bit_rate"]) / 1e6, seconds=q["duration_s"], bytes=q["size_bytes"])
        e = {n: float(raw[y + 8:y + h - 8, x + 8:x + ww - 8, 1].mean() - img[y + h // 2, x + ww // 2, 1]) for img, where, raw in parts.values() for n, (y, x, h, ww) in where.items() if not n.startswith("lines")}; row["largest_patch_error_8bit_codes"] = max(map(abs, e.values())); row["near_black_levels_read"] = {n: round(v + float(n.split()[-1]), 2) for n, v in e.items() if n.startswith("near")}
        for disp, g in (("sRGB", "srgb"), ("2.2", "power 2.2"), ("2.4", "power 2.4")):
            for lev in (DARK, BRIGHT):
                img, where, raw = parts["dark" if lev == DARK else "bright"]; y, x, h, ww = where[f"lines {lev}"]; h = 240 * w // 7680 // 16 * 16; p = np.clip(raw[y:y + h, x:x + ww, 1], 0, 255) / 255
                row.setdefault("lines_match_code", {})[f"{lev} on {disp}"] = round(255 * float(D.encode(float(D.decode(p, g).mean()), g)), 1)
        t, tw = chart(w); c = D2.decoded(f, (10 if yt else 20) * FPS, 1)[0].astype(np.float32); want = D.encode(t, "srgb"); groups = {}
        for n, (y, x, h, ww) in tw.items():
            groups.setdefault(n.rsplit(" ", 1)[0], []).append(255 * np.abs(c[y + 12:y + h - 12, x + 12:x + ww - 12].mean((0, 1)) - want[y + h // 2, x + ww // 2]).max())
        row["chart_worst_error_8bit_codes"] = {k: round(float(max(v)), 2) for k, v in groups.items()}
        res[f.name] = row; print(f.name, json.dumps(row), flush=True)
    a, b = OUT / "calibration-7680x3840-10bit-mono-360.mp4", OUT / "calibration-7680x3840-10bit-srgb-tag-mono-360.mp4"
    if b.exists():
        res["srgb_tag_copy_has_identical_samples"] = bool(np.array_equal(D2.decoded(a, 400, 1), D2.decoded(b, 400, 1))); print(res["srgb_tag_copy_has_identical_samples"])
    (OUT / "check.json").write_text(json.dumps(res, indent=1))
    for f, s in ((a, "calibration"),):
        for k, sec in (("response-dark", 6), ("response-bright", 14), ("chart-P", 20), ("chart-R", 30), ("rear-P", 47), ("disk-P", 59), ("disk-R", 67)):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(sec), "-i", str(f), "-frames:v", "1", "-vf", "crop=iw*0.32:ih*0.42,scale=1600:-1" if k[0] in "rc" and k != "rear-P" else "scale=1920:960", str(OUT / f"preview-{k}.png")], check=True)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        globals()[n]()
