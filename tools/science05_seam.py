"""SCIENCE-01/05 section 4: seams, poles and a local temporal check of the 4H comparison (CPU; reads present/STATE-codes.npz).

Seam: the mean |code step| between the last and first columns against neighbouring columns, for the base, the 4H candidate and their
difference. Poles: the spread of the top and bottom rows. Temporal: at the renderer's sampling switches (frames 19,812/19,813: 4 -> 8 main
times; 19,872/19,873: 8 -> 16) the 4H - thin difference of one frame against the next: mean |change| and the share over 3 codes (a steady
source, so any jump is sampling, not height). Run: python tools/science05_seam.py -> renders/refinements/SCIENCE-01/05/present/seam.json"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SCIENCE-01/05/present"


def seam(img):
    edge, inner = np.abs(img[:, -1] - img[:, 0]).mean(), np.abs(np.diff(img, axis=1)).mean()
    return {"seam_step": float(edge), "neighbour_step": float(inner), "ratio": float(edge / inner) if inner else None,
            "top_row_std": float(img[0].std(axis=0).mean()), "bottom_row_std": float(img[-1].std(axis=0).mean())}


def main():
    out = {"states": {}, "temporal": {}}
    diffs = {}
    for f in sorted(BASE.glob("*-codes.npz")):
        s = f.name[:-len("-codes.npz")]
        z = np.load(f)
        a, b = z["base"].astype(np.float64) / 257, z["k4"].astype(np.float64) / 257
        diffs[s] = b - a
        out["states"][s] = {"base": seam(a), "k4": seam(b), "difference": seam(b - a)}
    w = None
    for x, y in (("f19812", "f19813"), ("f19872", "f19873")):
        if x in diffs and y in diffs:
            d = np.abs(diffs[y] - diffs[x]).max(-1)
            h = d.shape[0]
            if w is None:
                c = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)
                w = np.broadcast_to((c / c.mean())[:, None], d.shape)
            out["temporal"][f"{x}->{y}"] = {"mean_abs_change_codes": float((d * w).mean()), "share_over_3_codes": float(((d > 3) * w).mean()), "max_codes": float(d.max())}
    (BASE / "seam.json").write_text(json.dumps(out, indent=1))
    for s, v in out["states"].items():
        print(f"{s:14s}", {k: (round(x["ratio"], 3) if x["ratio"] else None, round(x["top_row_std"], 2), round(x["bottom_row_std"], 2)) for k, x in v.items()})
    print(out["temporal"])


if __name__ == "__main__":
    main()
