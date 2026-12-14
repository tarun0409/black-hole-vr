"""TEMPORAL-01/02 section 14 check: the sign and spread of the delivery residual in near-black sky (temporal02_metrics.py
reported a p99 of about 10 luma codes there). Decodes the first frame (10885) of metrics/production-crf12.mp4 and compares it
with the production master codes: mean signed luma error, standard deviation, and the same statistics of the master's own
local variation (3 x 3 high-pass), in the TEMPORAL-01/01 near-black mask.
Run from the project venv after temporal02_metrics.py: python tools/temporal02_nearblack.py"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import temporal01_encode as E1  # noqa: E402

FS = ROOT / "renders/refinements/TEMPORAL-01/02/fullsphere"
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/metrics"


def main():
    src = np.round(np.load(FS / "production-10885.npy").astype(np.float32) * (1023.0 / 65535.0))
    dec = next(iter(E1.frames_of(OUT / "production-crf12.mp4", "scale=in_color_matrix=bt709:in_range=tv:in_chroma_loc=left"))).astype(np.float32)
    m = E1.masks_of(src)["near_black"]
    ys, yd = src @ E1.WEIGHTS, dec @ E1.WEIGHTS
    e = (yd - ys)[m]
    hp = (ys - E1.box(ys, 3))[m]
    res = {"pixels": int(m.sum()), "master_luma_mean": float(ys[m].mean()), "decoded_luma_mean": float(yd[m].mean()),
           "signed_mean": float(e.mean()), "std": float(e.std()), "abs_p99": float(np.percentile(np.abs(e), 99)),
           "master_highpass_std": float(hp.std()), "master_highpass_abs_p99": float(np.percentile(np.abs(hp), 99)),
           "master_luma_p1_p50_p99": [float(v) for v in np.percentile(ys[m], [1, 50, 99])]}
    (OUT / "nearblack.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
