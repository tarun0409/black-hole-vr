"""TEMPORAL-01/02: correctness of the GPU boundary refinement (offline.py boundary_refine) on full frames.
Same frame, exact field: 4 samples; 4 samples with refinement m = 8 (tau 0.1); 32 samples. Unflagged pixels must equal the
4-sample frame (to float rounding: the accumulation order differs), flagged ones must approach the 32-sample frame (their
sub-samples reuse the base strata's fields). Also the refinement's cost and flagged fraction.
Run from the project venv: python tools/temporal02_refine_check.py [width] (one renderer per process)"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/refine-check"
FRAMES = (13682, 14400, 10885)


def render(tag, width, **kw):
    from cosmic_engine import offline as O
    cfg = replace(O.PRESETS["I6-REF"], width=width, height=width // 2, temporal_samples=kw.pop("n", 4), strong_samples=kw.pop("n2", 4),
                  field_reuse="exact", **kw)
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    meta_all = {}
    try:
        for f in FRAMES:
            rgb, meta = r.render(f / 60.0, O.Shot("film", 0.0, O.FILM_SECONDS))
            np.save(OUT / f"{tag}-{width}-{f}.npy", r.scene_linear(0, None).astype(np.float32))
            if cfg.boundary_refine:
                np.save(OUT / f"flag-{width}-{f}.npy", (np.frombuffer(r.flag_tex.read(), np.uint8).reshape(cfg.height, cfg.width) > 127)[::-1])
            meta_all[f] = meta["timing"]
    finally:
        r.close()
    (OUT / f"{tag}-{width}.json").write_text(json.dumps(meta_all, indent=1))


def main(width):
    OUT.mkdir(parents=True, exist_ok=True)
    for tag, kw in (("n4", {}), ("refine", {"boundary_refine": 8, "boundary_flag": "geometric", "boundary_k": 2.0}), ("n32", {"n": 32, "n2": 32})):
        subprocess.run([sys.executable, __file__, "--render", tag, str(width), json.dumps(kw)], check=True)
    L = np.array([0.2126, 0.7152, 0.0722])
    res = {}
    for f in FRAMES:
        a, b, c = (np.load(OUT / f"{t}-{width}-{f}.npy").astype(np.float64) for t in ("n4", "refine", "n32"))
        flag = np.load(OUT / f"flag-{width}-{f}.npy")
        ya, yb, yc = a @ L, b @ L, c @ L
        floor = 0.0028
        un = ~flag
        res[f] = {"flagged_fraction": float(flag.mean()),
                  "unflagged_vs_n4_max_rel": float((np.abs(yb - ya)[un] / np.maximum(ya[un], floor)).max()),
                  "flagged_vs_n32_p99_rel": float(np.percentile(np.abs(yb - yc)[flag] / np.maximum(yc[flag], floor), 99)) if flag.any() else None,
                  "flagged_n4_vs_n32_p99_rel": float(np.percentile(np.abs(ya - yc)[flag] / np.maximum(yc[flag], floor), 99)) if flag.any() else None,
                  "timing_refine": json.loads((OUT / f"refine-{width}.json").read_text())[str(f)],
                  "timing_n4": json.loads((OUT / f"n4-{width}.json").read_text())[str(f)]}
        print(f, json.dumps({k: v for k, v in res[f].items() if not k.startswith("timing")}), flush=True)
    (OUT / f"check-{width}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "--render":
        render(sys.argv[2], int(sys.argv[3]), **json.loads(sys.argv[4]))
    else:
        main(int(sys.argv[1]))
