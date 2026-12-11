"""LIGHT-01/02 sections 18, 19, 24: measurements and sheets from tools/light02_render.py (CPU).

  materials    per view, on the disk pixels of the D0 frame (a common mask): local log-luminance contrast (the measure of
               LIGHT-01/01: high-pass over 33 pixels), band contrasts at 2-4, 4-8, 8-16, 16-32 and 32-64 pixels, the
               energy check (mean luminance against D2), p99 / median, and mean chromaticity
  inclination  approaching / receding brightness ratio and colour, from the overview hemispheres left and right of the hole
  sky          hemisphere luminance and colour of the refined sky against LIGHT-01/01's
Run from the project venv: python tools/light02_analyse.py materials|inclination|sky
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light02_render as R  # noqa: E402
from cosmic_engine import spectral as S  # noqa: E402
from light01_sheets import grid  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/analysis"
LUMA = S.SRGB_TO_XYZ[1]
LABEL = {"D0-legacy": "D0 golden (accepted)", "D0": "D0 golden, refined sky", "D1": "D1 emissivity", "D2": "D2 thermal flux", "D3": "D3 f_col(T)", "D2L": "D2 + limb law",
         "D5h": "D5 p=1.5 + limb", "D5": "D5 p=2 + limb"}


def box(a, k):
    p = k // 2
    c = np.cumsum(np.cumsum(np.pad(np.pad(a, p, mode="edge"), ((1, 0), (1, 0))), 0), 1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / k ** 2


def load(name, v):
    return np.load(R.OUT / (R.stem(name, v) + ".npy")).astype(float)


def disk_mask(a, b):
    """Disk pixels: two renders that differ only in the disk model have bit-identical skies."""
    return np.abs(a - b).max(-1) > 1e-3 * np.maximum(np.abs(a).max(-1), 1e-4)


def materials():
    res = {}
    names, views = R.SETS["materials"]
    for v in views:
        tag = "_".join(map(str, v))
        d0 = load("D0", v) @ LUMA
        on = disk_mask(load("D0", v), load("D2-29k", v))                                # disk pixels ...
        mask = box(on.astype(float), 33) > 0.999                                        # ... with only disk within 33 pixels
        wide = d0 > np.percentile(d0, 60)                                               # LIGHT-01/01's mask, for continuity
        row = {}
        for n in names:
            x = load(n, v)
            y = np.maximum(x @ LUMA, 1e-9)
            ly = np.log(y)
            b = {k: box(ly, k) for k in (3, 5, 9, 17, 33, 65)}
            s = (x[mask] @ S.SRGB_TO_XYZ.T).sum(0)
            row[n] = dict(local_contrast=float((ly - b[33])[mask].std()), local_contrast_01_mask=float((ly - b[33])[wide].std()), mask_pixels=int(mask.sum()), bands={f"{a}-{c} px": float((b[a] - b[c])[mask].std()) for a, c in ((3, 5), (5, 9), (9, 17), (17, 33), (33, 65))},
                          mean_Y=float(y[mask].mean()), p99_over_median=float(np.percentile(y[mask], 99) / np.median(y[mask])), xy=[float(q) for q in S.chromaticity(s)])
        for n, q in row.items():
            t = n.split("-")[-1]
            q["mean_over_D2"] = q["mean_Y"] / row[f"D2-{t}"]["mean_Y"] if f"D2-{t}" in row else None
        res[tag] = row
        print(tag, {n: (round(q["local_contrast"], 2), round(q["bands"]["3-5 px"], 3), None if q["mean_over_D2"] is None else round(q["mean_over_D2"], 2)) for n, q in row.items()})
        order = ["D0-legacy"] + [f"{m}-{t}" for t in ("16k", "29k", "70k") for m in ("D1", "D2", "D2L", "D3", "D5h", "D5")]
        ims, lab = [], []
        for n in order[1:]:
            ims.append(Image.open(R.OUT / (R.stem(n, v) + ".png")).resize((420, 420))); m, t = n.rsplit("-", 1)
            lab.append(f"{LABEL[m]}, {R.TEMPS[t]:,.0f} K")
        grid(ims, lab, 6, f"LIGHT-01/02 thermal materials: {tag}; matched exposure, accepted display").save(OUT / f"materials-{tag}.png")
        grid([Image.open(R.OUT / (R.stem(n, v) + ".png")).resize((640, 640)) for n in ("D0-legacy", "D2-29k", "D5-29k", "D5-16k")],
             ["D0 golden (accepted, artistic)", "D2, 29,225 K (01)", "D5 p=2 + limb, 29,225 K", "D5 p=2 + limb, 16,434 K"], 4, f"{tag}: close comparison").save(OUT / f"compare-{tag}.png")
    (OUT / "materials.json").write_text(json.dumps(res, indent=1))


def inclination():
    res = {}
    v = ("cut-14rg", 0, 0, "overview")
    ims, lab = [], []
    for inc in (0, 45, 68, 85):
        base = load(f"inc{inc}-D2-g1", v) @ LUMA
        disk = disk_mask(load(f"inc{inc}-D0", v), load(f"inc{inc}-D2-29k", v))
        h, w = base.shape
        om = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)[:, None]
        for m in ("D0", "D2-29k", "D2L-29k", "D5-29k"):
            x = load(f"inc{inc}-{m}", v)
            y = x @ LUMA
            q = {}
            for side, sl in (("left", slice(0, w // 2)), ("right", slice(w // 2, w))):
                k = disk[:, sl]
                wt = (om * np.ones((h, w)))[:, sl][k]
                c = (x[:, sl][k] * wt[:, None]).sum(0) @ S.SRGB_TO_XYZ.T
                q[side] = dict(mean=float((y[:, sl][k] * wt).sum() / wt.sum()), xy=[float(a) for a in S.chromaticity(c)])
                q[side]["duv_base"] = c.tolist()
            res[f"inc {inc} {m}"] = dict(left=q["left"]["mean"], right=q["right"]["mean"], ratio=q["left"]["mean"] / q["right"]["mean"],
                                         duv_sides=float(S.delta_uv(np.array(q["left"]["duv_base"]), np.array(q["right"]["duv_base"]))), disk_fraction=float((om * disk).sum() / (om.sum() * w)),
                                         p95_over_p5=float(np.percentile((y / np.maximum(base, 1e-9))[disk], 95) / np.percentile((y / np.maximum(base, 1e-9))[disk], 5)) if m == "D2-29k" else None)
            print(inc, m, {a: (round(b, 3) if b is not None else None) for a, b in res[f"inc {inc} {m}"].items()})
            ims.append(Image.open(R.OUT / (R.stem(f"inc{inc}-{m}", ("cut-14rg", 0, 0, "crop")) + ".png")).resize((480, 480)))
            lab.append(f"{inc} deg: {LABEL[m.split('-')[0]]}")
    grid(ims, lab, 4, "Inclination sweep at 13.9 r_g (diagnostic disk orientation; free-fall observer, full g); native 8K pitch").save(OUT / "inclination.png")
    (OUT / "inclination.json").write_text(json.dumps(res, indent=1))


def sky():
    res = {}
    for v in R.SETS["sky"][1]:
        a, b = load("01-D2-29k", v), load("D2-29k", v)
        h, w, _ = a.shape
        om = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)[:, None] * np.ones((1, w))
        lon = (np.arange(w) + 0.5) / w * 360 - 180
        for side, m in (("toward the hole", np.abs(lon) < 90), ("rear", np.abs(lon) >= 90)):
            q = []
            for x in (a, b):
                s = (x[:, m] * om[:, m, None]).sum((0, 1)) @ S.SRGB_TO_XYZ.T
                q.append(s)
            res[f"{v[0]} {side}"] = dict(new_over_01=float(q[1][1] / q[0][1]), duv=float(S.delta_uv(q[0], q[1])))
        print(v[0], {k.split(" ", 1)[1]: (round(r["new_over_01"], 3), round(r["duv"], 4)) for k, r in res.items() if k.startswith(v[0] + " ")})
        grid([Image.open(R.OUT / (R.stem(n, v) + ".png")).resize((1024, 512)) for n in ("D0-legacy", "01-D2-29k", "D2-29k", "D5-29k")],
             ["accepted look (legacy RGB)", "LIGHT-01/01 spectral, D2", "refined sky, D2", "refined sky, D5 p=2 + limb"], 2, f"{v[0]}: overview, matched exposure").save(OUT / f"sky-{v[0]}.png")
    (OUT / "sky.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for a in sys.argv[1:]:
        {"materials": materials, "inclination": inclination, "sky": sky}[a]()
