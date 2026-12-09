"""RING-01/02 section 16: patch comparison sheets (32 x 32 native 8K pixels, each shown 8 x 8).

Per state and patch, with the complete D09 field and frequency factors (production display, exposure -0.5 EV,
disk light alone): the reference; final-exact (S1 with flagged pixels at 4 x 4 per S1 sample); the candidate
named on the command line; the signed display-code error of the last two against the reference (diverging
blue - grey - orange, +-32 codes full scale); the reference's crossing-3 light and crossings >= 4 (x 10); and the
geometric overlay: the critical curve (white) and, per row, where crossings 2, 3 and 4 enter and leave the disk
(orange, aqua, magenta; from the reference geometry). Bloom is not applied: these are scene-linear patch values.
Run from the project venv: python tools/ring02_sheets.py <state-patch> [candidate]
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

import ring02_reference as rr
from ring02_charts import font, TEXT
from ring02_compare import EXPOSURE, adaptive, candidate, load_reference, near_mask, reference_image
from ring02_candidates import OUT as CANDS
from ring02_patchref import OUT as REFS, patch_definition
from ring01_pixels import display

OUT = REFS.parent / "sheets"
LUMA = rr.LUMA
SCALE = 8


def show(rgb):
    lum = rgb @ LUMA
    codes = display(lum * EXPOSURE)
    ratio = np.where(lum > 1e-12, codes / 255.0 / np.maximum(lum * EXPOSURE, 1e-12), 0.0)
    out = np.clip(rgb * EXPOSURE * ratio[..., None], 0, 1) * 255   # luminance-mapped, chromaticity kept
    return Image.fromarray(np.uint8(out)).resize((32 * SCALE, 32 * SCALE), Image.NEAREST)


def diverging(err, full=32.0):
    t = np.clip(err / full, -1, 1)[..., None]
    grey, blue, orange = np.array([0.85, 0.85, 0.85]), np.array([0.15, 0.49, 0.88]), np.array([0.96, 0.45, 0.19])
    rgb = np.where(t < 0, grey + (blue - grey) * (-t), grey + (orange - grey) * t)
    return Image.fromarray(np.uint8(rgb * 255)).resize((32 * SCALE, 32 * SCALE), Image.NEAREST)


def overlay(base, name, label):
    defn = patch_definition(name, label)
    import json
    meta = json.loads(str(np.load(REFS / f"{name}-{label}-standard.npz")["meta"]))
    ref = rr.Reference(meta["observer_radius"], rr.Patch(defn["alpha"], defn["psi"]))
    img = base.copy()
    d = ImageDraw.Draw(img)
    colours = {2: (244, 114, 48), 3: (0, 184, 148), 4: (238, 127, 172)}
    for j in range(32):
        y = j - 16 + 0.5
        xc = float(ref.critical_x(np.array([y]))[0])
        py = (j + 0.5) * SCALE
        if np.isfinite(xc):
            px = (xc + 16) * SCALE
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 255, 255))
        bps, xs = ref.breakpoints(-16.0, y, xc, 40)
        a, p = ref.patch.angles(xs, np.full_like(xs, y))
        r = ref.geometry(a, p)[2]
        for k, col in colours.items():
            on = (r[:, k - 1] >= rr.R_IN) & (r[:, k - 1] < rr.R_OUT)
            edges = xs[1:][np.diff(on.astype(int)) != 0]
            for e in edges:
                px = (e + 16) * SCALE
                d.line([(px, py - 3), (px, py + 3)], fill=col, width=2)
    return img


def sheet(stem, method):
    name, label = stem.split("-k")[0], "k" + stem.split("-k")[1]
    ref, meta = load_reference(stem)
    c = np.load(CANDS / f"{stem}.npz")
    r_img, r_per = reference_image(ref, "H", True)
    rules = adaptive(c, "H", True, c["probe"], near_mask(meta))
    final = rules["final-exact"][0]
    cand = rules[method[5:]][0] if method.startswith("rule ") else candidate(c, method, "H", True)
    codes = lambda v: display(v @ LUMA * EXPOSURE)
    panels = [("reference", show(r_img)), ("final-exact", show(final)), (method, show(cand)),
              ("final-exact - reference (codes)", diverging(codes(final) - codes(r_img))),
              (f"{method} - reference", diverging(codes(cand) - codes(r_img))),
              ("reference crossing 3", show(r_per[:, :, 2])), ("reference crossings >= 4, x10", show(10 * r_per[:, :, 3:].sum(2))),
              ("critical point (white), crossing 2/3/4 edges", overlay(show(r_img), name, label))]
    w = 32 * SCALE
    img = Image.new("RGB", (4 * (w + 12) + 12, 2 * (w + 34) + 40), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((12, 10), f"{stem}: complete D09 field with frequency factors, disk light only, 8K pixels x {SCALE}", fill=TEXT, font=font(15))
    for n, (title, p) in enumerate(panels):
        x, y = 12 + (n % 4) * (w + 12), 40 + (n // 4) * (w + 34)
        d.text((x, y), title, fill=TEXT, font=font(12))
        img.paste(p, (x, y + 18))
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / f"{stem}-{method.replace(' ', '_')}.png")


if __name__ == "__main__":
    sheet(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "graded-128x4")
