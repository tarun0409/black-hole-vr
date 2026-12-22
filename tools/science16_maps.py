"""SCIENCE-01/16 matched display maps: E and P with the prescribed source and the matched controls, on one trace per state and structure (tools/science14_maps with the /16
table sets, kinds and pairs; geometry, exposure and sky unchanged).
  composite CASE LO HI         table set COMPOSITE: model C inside [LO, HI] r_g, the prescribed source outside (ratio 1), as a labelled fallback
  bake OUT VARIANT STATE ...   variants base, skin (skin70-C0.1), skinmu (skinmu-C0.1)
  pack OUT STATE ...
Kinds: es_skinA/B/C/D uniform heating; es_skinMA/MC ramp heating; es_skinX the composite; es_skinmuA/C; plane_skinC."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science14_maps as M  # noqa: E402

SRC = ROOT / "renders/refinements/SCIENCE-01/16/source"
SETS = {"A": SRC / "uniform-A", "B": SRC / "uniform-B", "C": SRC / "uniform-C", "D": SRC / "uniform-D", "MA": SRC / "ramp-A", "MC": SRC / "ramp-C", "X": SRC / "composite-C"}
OF = {"skin": tuple(SETS), "skinmu": ("A", "C")}
M.KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"), **{f"es_{x}{t}": (x + t, "es") for x, v in OF.items() for t in ("",) + v}, "plane_skinC": ("skinC", "plane")}
M.PAIRS = (("volume", "es"), ("volume", "plane"), *[(f"es_{x}{t}", f"es_{x}") for x, v in OF.items() for t in v], ("es_skinB", "es_skinA"), ("es_skinC", "es_skinB"), ("es_skinC", "es_skinA"), ("es_skinD", "es_skinC"),
           ("es_skinMA", "es_skinA"), ("es_skinMC", "es_skinC"), ("es_skinX", "es_skinC"), ("es_skinmuC", "es_skinmuA"), ("plane_skinC", "plane"), ("es_skinmuC", "es_skinC"))


def composite(case, lo, hi):
    """The prescribed source is ratio 1. The film interpolates ln(ratio) in ln r, so a table radius is placed just outside each end and the step is sharp."""
    with np.load(SRC / "uniform-C" / f"{case}-bands.npz") as z:
        d = {k: z[k] for k in z.files}
    r = d["main_r"]
    k = (r >= lo * (1 - 1e-9)) & (r <= hi * (1 + 1e-9))
    inner, outer = r[k][0], r[k][-1]
    out = {}
    for q in ("main_xyz", "main_xyz_control", "main_r", "main_Teff", "main_Fbol"):
        v = d[q]
        f = lambda i, x: (np.array([x]) if q == "main_r" else (d["main_xyz_control"][i:i + 1] if q == "main_xyz" else v[i:i + 1]))
        i, j = int(np.flatnonzero(k)[0]), int(np.flatnonzero(k)[-1])
        w = d["main_xyz_control"] if q == "main_xyz" else v
        out[q] = np.concatenate([w[:i], f(i, inner * (1 - 1e-6)), v[k], f(j, outer * (1 + 1e-6)), w[j + 1:]])
    (SRC / "composite-C").mkdir(parents=True, exist_ok=True)
    np.savez_compressed(SRC / "composite-C" / f"{case}-bands.npz", **{**d, **out})
    print("composite", case, float(inner), float(outer), out["main_r"].size, bool((np.diff(out["main_r"]) > 0).all()))


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "composite":
        composite(a[2], float(a[3]), float(a[4]))
    elif a[1] == "bake":
        M.SETS = {t: SETS[t] for t in OF.get(a[3], ())}
        M.bake(a[2], a[3], a[4:])
    else:
        M.SETS = SETS
        M.pack(a[2], a[3:])
        f = Path(a[2]) / "data" / "manifest.json"
        m = json.loads(f.read_text(encoding="utf-8"))
        m["study"] = "SCIENCE-01/16"
        f.write_text(json.dumps(m, indent=2, allow_nan=False), encoding="utf-8")
