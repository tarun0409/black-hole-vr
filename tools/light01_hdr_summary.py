"""LIGHT-01/01 section 8: summary of tools/light01_hdr.py (8K, one sample): headroom, clipping, memory and time per
configuration and state; quantisation of the half-float targets against the float32 reference (luminance maps
subsampled 8x, scene units, relative error where Y > 1e-3 and absolute error below)."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "renders/refinements/LIGHT-01/01/hdr"


def main():
    rows = [json.loads(p.read_text()) for p in sorted(D.glob("*.json")) if p.name not in ("summary.json", "analysis.json")]
    out = dict(rows=rows, quantisation={})
    for state in sorted({r["state"] for r in rows}):
        for fam in ("legacy", "spectral"):
            ref_p = D / f"{state}-{fam}-f32.npy"
            if not ref_p.exists():
                continue
            ref = np.load(ref_p).astype(np.float64)
            for var in ("f16", "f16-scaled"):
                p = D / f"{state}-{fam}-{var}.npy"
                if not p.exists():
                    continue
                v = np.load(p).astype(np.float64)
                if var == "f16-scaled":
                    v = v / (1 / 16)                     # stored value x scale; back to scene units
                bright = ref > 1e-3
                rel = np.abs(v[bright] / ref[bright] - 1)
                out["quantisation"][f"{state}|{fam}|{var}"] = dict(rel_p50=float(np.median(rel)), rel_p99=float(np.percentile(rel, 99)),
                                                                   rel_max=float(rel.max()), abs_dark_max=float(np.abs(v[~bright] - ref[~bright]).max()) if (~bright).any() else 0.0)
    (D / "analysis.json").write_text(json.dumps(out, indent=1))
    for r in rows:
        print(f"{r['state']:14s} {r['config']:20s} max {r['max_component']:9.1f} headroom {r['headroom']:7.1f} >60000 {r['pixels_above_60000']} flag {r['clip_flag_pixels']} "
              f"nonfinite {r['nonfinite']} neg {r['negative_component_pixels']} {r['frame_s']:.2f}s +{r['gpu_increase_mib']:.0f}MiB")
    for k, v in out["quantisation"].items():
        print(k, {a: f"{b:.2e}" for a, b in v.items()})


if __name__ == "__main__":
    main()
