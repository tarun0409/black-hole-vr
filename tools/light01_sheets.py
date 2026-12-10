"""LIGHT-01/01 section 23: comparison sheets and maps from tools/light01_compare.py outputs.

Per view (state, yaw, pitch) and set:
  <set>__<view>__<kind>.png            labelled grid of the presented frames (accepted bloom), matched exposure (-0.5 EV)
  <set>__<view>__<kind>-nobloom.png    the same without bloom
  <set>__<view>__<kind>-luminance.png  scene-linear luminance, log10, one fixed scale for all panels (diagnostic)
  <set>__<view>__<kind>-chroma.png     chromaticity only (linear sRGB scaled to unit luminance, clipped; diagnostic)
  <set>__<view>__<kind>-ratio.png      log2 of luminance against the set's first configuration (diagnostic)
and metrics.json: per panel, luminance mean and percentiles over the frame and over regions (overview only: forward
hemisphere, rear hemisphere, a 20-degree band around the critical curve), mean chromaticity, negative-component pixels.
Run from the project venv: python tools/light01_sheets.py <set>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light01_compare as C  # noqa: E402

SRC = C.OUT
OUT = ROOT / "renders/refinements/LIGHT-01/01/sheets"
LUMA = np.array([0.2126, 0.7152, 0.0722])
LABEL = {"S0": "S0 legacy RGB (original)", "sky02": "sky02 legacy RGB (radiometric)", "sky02g": "sky02g + D0 legacy RGB (production look)",
         "sky02gs-D0": "spectral sky, D0 disk (legacy RGB)", "sky02gs-D1": "spectral sky, D1 thermal (field as emissivity)",
         "sky02gs-D2": "spectral sky, D2 thermal (field as flux)", "sky02gs-D3": "spectral sky, D3 colour-corrected f=1.7",
         "sky02s-D2": "spectral sky (radiometric gain 1), D2", "legacy-uncapped": "legacy RGB, cap removed",
         "spectral-capped": "spectral, g capped at 4", "D0-geo": "geometry only (no frequency factors)",
         "D2-g1": "D2 disk g = 1 (geometry)", "D2-g2": "D2 gravitational only", "D2-g3": "D2 emitter motion only",
         "D2-g4": "D2 observer motion only", "D2-g5": "D2 static observer (grav x emitter)",
         "sky02gs-D2-16k": "D2 T_max 16,400 K (1e10 Msun, 3%)", "sky02gs-D2-70k": "D2 T_max 70,000 K (1e8 Msun, 10%)"}


def font():
    from PIL import ImageFont
    for name in ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, 18)
        except OSError:
            continue
    return ImageFont.load_default()


def grid(images, labels, cols, title):
    from PIL import Image, ImageDraw
    w, h = images[0].size
    pad = 30
    rows = -(-len(images) // cols)
    sheet = Image.new("RGB", (cols * w, rows * (h + pad) + pad), (16, 16, 16))
    d = ImageDraw.Draw(sheet)
    f = font()
    d.text((8, 4), title, fill=(230, 230, 230), font=f)
    for k, (im, lab) in enumerate(zip(images, labels)):
        x, y = (k % cols) * w, pad + (k // cols) * (h + pad)
        sheet.paste(im, (x, y + pad))
        d.text((x + 6, y + 6), lab, fill=(230, 230, 230), font=f)
    return sheet


def false_colour(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0, 1)[..., None]
    stops = np.array([[0, 0, 0], [0.15, 0.1, 0.45], [0.75, 0.2, 0.35], [1.0, 0.7, 0.2], [1, 1, 1.0]])
    x = t * (len(stops) - 1)
    i = np.clip(x.astype(int), 0, len(stops) - 2)[..., 0]
    f = x[..., 0] - i
    return (stops[i] * (1 - f)[..., None] + stops[i + 1] * f[..., None])


def diverging(v, span=3.0):
    t = np.clip(v / span, -1, 1)[..., None]
    grey, red, blue = np.array([0.5, 0.5, 0.5]), np.array([0.85, 0.2, 0.15]), np.array([0.2, 0.45, 0.95])
    return np.where(t < 0, grey + (-t) * (red - grey), grey + t * (blue - grey))


def regions(state, yaw, pitch, shape):
    """Overview masks (equirectangular, 1024 x 512 after the 2x reduction): forward / rear hemisphere in the observer's
    frame (forward: toward the hole) and the band within 10 degrees of the critical curve."""
    import light01_frequency as F
    h, w = shape
    d, _, lon, lat = F.equirect(w, h)
    # The camera yaw rotates the view; the overview's directions are camera-relative. Undo the yaw to world.
    a = np.radians(yaw)
    rot = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    world = d @ rot.T
    cos_hole = -world[..., 2]                           # the hole is at -z from the observer
    return dict(forward=cos_hole > 0, rear=cos_hole <= 0, cos_hole=cos_hole)


def metrics(lin, mask=None):
    y = lin.astype(np.float64) @ LUMA
    if mask is not None:
        y = y[mask]
        lin = lin[mask]
    xyz = lin.reshape(-1, 3).astype(np.float64) @ np.linalg.inv(np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415],
                                                                          [0.0557, -0.2040, 1.0570]])).T
    s = xyz.sum(0)
    return dict(mean_Y=float(y.mean()), p50=float(np.median(y)), p99=float(np.percentile(y, 99)), max=float(y.max()),
                mean_xy=[float(s[0] / s.sum()), float(s[1] / s.sum())], negative_pixels=int((lin < 0).any(-1).sum()))


def main(which):
    from PIL import Image
    names, views = C.SETS[which]
    OUT.mkdir(parents=True, exist_ok=True)
    allm = json.loads((OUT / "metrics.json").read_text()) if (OUT / "metrics.json").exists() else {}
    for view in views:
        vt = C.tag(*view)
        for kind in ("overview", "crop"):
            present = [n for n in names if (SRC / f"{n}__{vt}__{kind}.png").exists()]
            if not present:
                continue
            labels = [LABEL.get(n, n) for n in present]
            title = f"LIGHT-01/01 {which}: {vt} ({kind}); matched exposure -0.5 EV"
            for suffix in ("", "-nobloom"):
                ims = [Image.open(SRC / f"{n}__{vt}__{kind}{suffix}.png").convert("RGB") for n in present]
                if kind == "overview":
                    ims = [im.resize((1024, 512)) for im in ims]
                else:
                    ims = [im.resize((512, 512)) for im in ims]
                grid(ims, labels, 2 if kind == "overview" else 4, title + (" (bloom off)" if suffix else " (accepted bloom)")).save(
                    OUT / f"{which}__{vt}__{kind}{suffix}.png")
            lins = [np.load(SRC / f"{n}__{vt}__{kind}.npy").astype(np.float32) for n in present]
            if kind == "crop":
                lins = [l[::2, ::2] for l in lins]
            ys = [np.maximum(l @ LUMA, 1e-12) for l in lins]
            lo, hi = -4.0, float(np.log10(max(np.percentile(y, 99.99) for y in ys)))
            lum_ims = [Image.fromarray((false_colour(np.log10(y), lo, hi) * 255).astype(np.uint8)) for y in ys]
            grid(lum_ims, [f"{l} (log10 Y {lo:.0f}..{hi:.1f})" for l in labels], 2 if kind == "overview" else 4,
                 title + ": scene-linear luminance (diagnostic)").save(OUT / f"{which}__{vt}__{kind}-luminance.png")
            ch_ims = []
            for l, y in zip(lins, ys):
                c = l / y[..., None] * 0.35
                c = np.where((y > 1e-5)[..., None], np.clip(c, 0, 1), 0) ** (1 / 2.2)
                ch_ims.append(Image.fromarray((c * 255).astype(np.uint8)))
            grid(ch_ims, labels, 2 if kind == "overview" else 4, title + ": chromaticity at unit luminance (diagnostic)").save(
                OUT / f"{which}__{vt}__{kind}-chroma.png")
            ref = ys[0]
            ra = [Image.fromarray((diverging(np.log2(y / ref)) * 255).astype(np.uint8)) for y in ys]
            grid(ra, [f"log2 Y / Y[{present[0]}] (+-3, blue brighter)" if i else l for i, l in enumerate(labels)],
                 2 if kind == "overview" else 4, title + ": luminance ratio (diagnostic)").save(OUT / f"{which}__{vt}__{kind}-ratio.png")
            for n, l in zip(present, lins):
                key = f"{which}|{n}|{vt}|{kind}"
                m = dict(frame=metrics(l))
                if kind == "overview":
                    msk = regions(view[0], view[1], view[2], l.shape[:2])
                    m["forward"] = metrics(l, msk["forward"])
                    m["rear"] = metrics(l, msk["rear"])
                allm[key] = m
    (OUT / "metrics.json").write_text(json.dumps(allm, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
