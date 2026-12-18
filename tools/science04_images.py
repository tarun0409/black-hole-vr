"""SCIENCE-01/04 section 5: readable masks and difference images from the stored 2K layers (CPU).

For each state: STATE-mask.png colours each pixel by where disk light is (disk layer luminance > 0): grey both C200u and O563 (shared),
orange O563 only (sky hidden by the outer disk), blue C200u only (expected empty), black neither. STATE-diff.png is |O563 - C200u| of the
final output in 8-bit display codes times 10, clipped at 255 (so 25.5 codes is white). Equirectangular 2048 x 1024, forward at the centre.
Run: python tools/science04_images.py -> renders/refinements/SCIENCE-01/04/compare/images/"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SCIENCE-01/04"
OUT = BASE / "compare/images"
STATES = ("opening-300rg", "150rg", "14rg", "horizon")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    notes = {}
    for s in STATES:
        a, b = (np.load(BASE / f"extent/{c}-{s}.npz") for c in ("C200u", "O563"))
        da, db = (z["disk"].astype(np.float32).sum(-1) > 0 for z in (a, b))
        mask = np.zeros(da.shape + (3,), np.uint8)
        mask[da & db] = (128, 128, 128)
        mask[db & ~da] = (230, 140, 30)
        mask[da & ~db] = (40, 90, 220)
        Image.fromarray(mask).save(OUT / f"{s}-mask.png", optimize=True)
        diff = np.abs(b["final"].astype(np.float64) - a["final"].astype(np.float64)).max(-1) / 257.0
        Image.fromarray(np.clip(diff * 10, 0, 255).astype(np.uint8)).save(OUT / f"{s}-diff.png", optimize=True)
        notes[s] = {"shared_pixels": int((da & db).sum()), "o563_only_pixels": int((db & ~da).sum()), "c200u_only_pixels": int((da & ~db).sum()),
                    "max_code_difference": float(diff.max()), "pixels_over_10_codes": int((diff > 10).sum())}
        print(s, notes[s])
    (OUT / "images.json").write_text(json.dumps({"orientation": "stored row 0 is the top (zenith), as written; the nadir face is the bottom rows", "states": notes}, indent=1))


if __name__ == "__main__":
    main()
