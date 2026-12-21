"""SCIENCE-01/12: are the large display differences numerical or coverage changes? For each state and pair, the pixels over 10 codes
(RGB16/257 maximum channel, from the RTX run) split by whether the two kinds' sky coverage (the maps' cover channel) differs there by more
than 0.01, and the largest difference among pixels with unchanged coverage.
Usage: python tools/science11_coverage.py RUN_DIR MAPS_DIR OUT.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from science06_analysis import code_difference, pixel_weights, unpack_map, unpack_rgb16  # noqa: E402

PAIRS = (("volume_f70c1", "es_f70c1"), ("volume_f70cr", "es_f70cr"), ("volume_skinc1", "es_skinc1"), ("volume_skincr", "es_skincr"), ("es_f70cr", "es_f70c1"),
         ("volume_f70cr", "volume_f70c1"), ("es_skincr", "es_skinc1"), ("volume_skincr", "volume_skinc1"), ("volume_skinmu", "es_skinmu"), ("es_skinmu", "es_skinc1"))


def main(run, maps, out):
    run, maps = Path(run), Path(maps)
    w = pixel_weights()
    man = json.loads((maps / "data" / "manifest.json").read_text(encoding="utf-8"))
    res = {}
    for lab in man["states"]:
        F = unpack_rgb16(run / (lab + "-rgb16.npz"))
        cpu = unpack_map(maps / "data" / (lab + ".npz"))
        res[lab] = {}
        for a, b in PAIRS:
            d = code_difference(F[a], F[b]) / 257.0                                  # RGB16/257 codes
            big = d > 10
            dc = np.abs(cpu[a][..., 3] - cpu[b][..., 3]) > 0.01
            tot = float((w * big).sum())
            res[lab][a + "_vs_" + b] = {"over_10": tot, "over_10_with_coverage_change": float((w * (big & dc)).sum()),
                                        "share_with_coverage_change": float((w * (big & dc)).sum() / tot) if tot else None,
                                        "max_codes_unchanged_coverage": float(d[~dc].max()), "max_codes_changed_coverage": float(d[dc].max()) if dc.any() else 0.0,
                                        "coverage_changed_area": float((w * dc).sum())}
        print(lab, {k: (round(v["share_with_coverage_change"], 3) if v["share_with_coverage_change"] is not None else None, round(v["max_codes_unchanged_coverage"], 1))
                    for k, v in res[lab].items()}, flush=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
