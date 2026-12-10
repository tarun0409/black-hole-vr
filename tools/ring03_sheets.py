"""RING-01/03: comparison sheets of the native 8K critical-curve crops (disk light alone, shutter 0).

Per state, one PNG: for each of the two crops (left, right equator crossings of the critical curve), the reference
and xg, xgt, xgt-qq in display codes, then the signed display-code error of xg, xgt and xgt-qq (blue: too dark,
red: too bright, grey: zero, saturating at +-10 codes). Pixels are enlarged 8x (nearest), with the graded band
(pixel centres within 4 px of the curve) outlined by tick marks above and below each panel.
Run from the project venv: python tools/ring03_sheets.py
"""
import numpy as np
from PIL import Image, ImageDraw

from ring01_pixels import display
from ring02_compare import EXPOSURE, LUMA
from ring03_frames import OUT as FRAMES, STATES
from ring03_frames_score import band_mask

OUT = FRAMES.parent / "sheets"
SCALE = 8
CONFIGS = ("xg", "xgt", "xgt-qq")
LABEL = 18


def grey(codes):
    v = np.clip(codes, 0, 255).astype(np.uint8)
    return np.repeat(v[:, :, None], 3, 2)


def signed(err, limit=10.0):
    t = np.clip(err / limit, -1, 1)[:, :, None]
    mid = np.array([128, 128, 128.0])
    hot = np.array([214, 60, 40.0])
    cold = np.array([40, 90, 214.0])
    rgb = np.where(t >= 0, mid + t * (hot - mid), mid - t * (cold - mid))
    return rgb.astype(np.uint8)


def panel(rgb, title, band_cols):
    big = np.kron(rgb[::-1], np.ones((SCALE, SCALE, 1), np.uint8))           # rows were saved bottom-up
    im = Image.new("RGB", (big.shape[1], big.shape[0] + 2 * LABEL), (20, 20, 20))
    im.paste(Image.fromarray(big), (0, LABEL))
    d = ImageDraw.Draw(im)
    d.text((3, 3), title, fill=(230, 230, 230))
    for c in band_cols:
        x = c * SCALE + SCALE // 2
        d.line([(x, LABEL + big.shape[0] + 2), (x, LABEL + big.shape[0] + 8)], fill=(240, 200, 60))
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in STATES:
        ref = np.load(FRAMES / f"{name}-reference.npz")
        r_obs = float(ref["observer_radius"])
        rows = []
        for side in ("left", "right"):
            band_cols = np.flatnonzero(band_mask(r_obs, side).any(0))
            rc = display(ref[side] @ LUMA * EXPOSURE)
            panels = [panel(grey(rc), f"{side} reference", band_cols)]
            errs = []
            for c in CONFIGS:
                ic = display(np.load(FRAMES / f"{name}-{c}-disk.npz")[side] @ LUMA * EXPOSURE)
                panels.append(panel(grey(ic), c, band_cols))
                errs.append((c, ic - rc))
            for c, e in errs:
                panels.append(panel(signed(e), f"{c} error (max {np.abs(e).max():.1f})", band_cols))
            w = sum(p.width for p in panels) + 6 * (len(panels) - 1)
            row = Image.new("RGB", (w, panels[0].height), (0, 0, 0))
            x = 0
            for p in panels:
                row.paste(p, (x, 0))
                x += p.width + 6
            rows.append(row)
        sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 6), (0, 0, 0))
        y = 0
        for r in rows:
            sheet.paste(r, (0, y))
            y += r.height + 6
        sheet.save(OUT / f"{name}-crops.png")
        print(name, sheet.size, flush=True)


if __name__ == "__main__":
    main()
