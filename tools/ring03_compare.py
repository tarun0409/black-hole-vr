"""RING-01/03: table-geometry candidates against the RING-01/02 references (unchanged), RING-01/02's metrics.
Run from the project venv: python tools/ring03_compare.py [state-patch ...]
"""
import json
import sys

import numpy as np

from ring02_compare import LUMA, candidate, load_reference, masks, metrics, reference_image
from ring03_candidates import OUT as CANDS

OUT = CANDS.parent / "compare"


def compare(stem):
    loaded = load_reference(stem)
    path = CANDS / f"{stem}.npz"
    if loaded is None or not path.exists():
        return None
    ref, meta = loaded
    c = np.load(path)
    m = masks(ref)
    methods = sorted({k.split("|")[0] for k in c.files if "|" in k})
    res = {"meta": meta, "mask_pixels": {k: int(v.sum()) for k, v in m.items()}, "sources": {}}
    for source, freq in [(s, False) for s in "ACDEFGH"] + [("F", True), ("G", True), ("H", True)]:
        r_img, r_per = reference_image(ref, source, freq)
        entry = {}
        for method in methods:
            entry[method] = metrics(candidate(c, method, source, freq), r_img, m)
            lit = r_img @ LUMA > 0
            e = entry[method]
            ci = candidate(c, method, source, freq) @ LUMA
            ri = r_img @ LUMA
            from ring01_pixels import display
            from ring02_compare import EXPOSURE
            dc = np.abs(display(ci * EXPOSURE) - display(ri * EXPOSURE))
            e["all_codes_p99"] = float(np.percentile(dc, 99))
            e["all_codes_max"] = float(dc.max())
            e["missing_image_pixels"] = int(((ri > 0.05 * ri.max()) & (ci < 0.5 * ri)).sum())
            if f"{method}|A-nofreq|order-1" in c.files and (source == "A" or freq):
                bias = {}
                for k in range(1, 6):
                    ck = candidate(c, method, source, freq, k) @ LUMA
                    rk = (r_per[:, :, k - 1] if k < 5 else r_per[:, :, 4:].sum(2)) @ LUMA
                    bias["order-5+" if k == 5 else f"order-{k}"] = float(ck.sum() / rk.sum() - 1) if rk.sum() > 0 else None
                e["order_flux_bias"] = bias
        res["sources"][f"{source}-{'freq' if freq else 'nofreq'}"] = entry
    return res


def main(stems):
    OUT.mkdir(parents=True, exist_ok=True)
    for stem in stems or sorted(p.stem for p in CANDS.glob("*.npz")):
        res = compare(stem)
        if res is None:
            continue
        (OUT / f"{stem}.json").write_text(json.dumps(res, indent=1))
        for src in ("A-nofreq", "E-nofreq", "H-freq"):
            e = res["sources"][src]
            row = " | ".join(f"{m}: {100 * v['order-3']['pixel_p95']:.1f}%/{v['all_codes_max']:.0f}c p99 {v['all_codes_p99']:.1f}"
                             + (" ob " + "/".join(f"{100 * x:+.0f}" if x is not None else "-" for x in v["order_flux_bias"].values()) if "order_flux_bias" in v else "")
                             for m, v in e.items() if "order-3" in v)
            print(stem, src, row, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
