"""SCIENCE-01/04 section 5: the equirectangular seam and the poles in the stored 2K frames (CPU, reads the saved final RGB16 layers).

Seam: the mean absolute 8-bit display-code step between the last and first columns (the same meridian seen from both sides), against the
mean step between any two neighbouring columns in the same rows. A ratio near 1 means no visible seam. Poles: the spread (standard
deviation, 8-bit codes) along the top and bottom rows, which all look in one direction; compared between controls, and for the
difference O563 - C200u. Run: python tools/science04_seam.py -> renders/refinements/SCIENCE-01/04/compare/seam.json"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SCIENCE-01/04"
STATES = ("opening-300rg", "outer-200rg", "150rg", "60rg", "30rg", "14rg", "8rg", "5rg", "3rg", "horizon", "interior-1.25rg", "last")


def codes(a):
    return a.astype(np.float64) / 257.0


def seam(img):
    edge = np.abs(img[:, -1] - img[:, 0]).mean()
    inner = np.abs(np.diff(img, axis=1)).mean()
    return {"seam_step": float(edge), "neighbour_step": float(inner), "ratio": float(edge / inner) if inner else None}


def poles(img):
    return {"top_row_std": float(img[0].std(axis=0).mean()), "bottom_row_std": float(img[-1].std(axis=0).mean())}


def main():
    out = {"states": {}, "sequence": {}}
    for s in STATES:
        row = {}
        imgs = {c: codes(np.load(BASE / f"extent/{c}-{s}.npz")["final"]) for c in ("C200u", "O563")}
        for c, img in imgs.items():
            row[c] = {**seam(img), **poles(img)}
        diff = imgs["O563"] - imgs["C200u"]
        row["difference"] = {"seam_step": float(np.abs(diff[:, -1] - diff[:, 0]).mean()), "neighbour_step": float(np.abs(np.diff(diff, axis=1)).mean()), **poles(diff)}
        out["states"][s] = row
    for c in ("C200u", "O563"):
        z = np.load(BASE / f"sequence/{c}.npz")
        frames = z["frames"]
        ratios = [seam(codes(f))["ratio"] for f in frames]
        out["sequence"][c] = {"first_frame": int(z["first"]), "frames": len(frames), "seam_ratio_min": min(ratios), "seam_ratio_max": max(ratios),
                              "seam_step_change_frame_to_frame_max": float(np.abs(np.diff([seam(codes(f))["seam_step"] for f in frames])).max())}
    (BASE / "compare/seam.json").write_text(json.dumps(out, indent=1))
    for s, row in out["states"].items():
        print(f"{s:16s}", " ".join(f"{c} {v['ratio']:.3f} poles {v['top_row_std']:.2f}/{v['bottom_row_std']:.2f}" for c, v in row.items() if c != "difference"),
              f"| diff seam {row['difference']['seam_step']:.3f} vs {row['difference']['neighbour_step']:.3f}")
    print(out["sequence"])


if __name__ == "__main__":
    main()
