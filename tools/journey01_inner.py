"""JOURNEY-01/01 section 12: the accepted inner material must be unchanged by the extended disk.

1. Material level: SHA-256 of the inner field texture and of its filtered thermal material map (mip 0) after the same material
   time, rendered by I7-DEV (control) and by the extended candidates, each in its own renderer process (sequentially).
2. Image level, 2048 x 1024, direct-image view (ring_view order-1: disk light of the first plane crossing only) and the full
   image, at 30 r_g, 14 r_g and the photon sphere: pixels where the control shows the disk directly; the fraction bit-identical
   in the extended candidate, and the luminance difference elsewhere. The 16-18 r_g blend band and outer material that now
   lies in front of, or adds light to, a pixel are expected differences; the radius of each differing pixel's first crossing is
   estimated from the control's own geometry (it is not exposed), so the report gives the counts and the largest differences
   and saves the difference maps.
Output: renders/refinements/JOURNEY-01/01/inner/. Run from the project venv: python tools/journey01_inner.py [child NAME]"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/JOURNEY-01/01/inner"
CANDS = {"r18": {}, "r60": dict(disk_extent=60.0), "r200": dict(disk_extent=200.0)}
STATES = {"30rg": 30.0, "14rg": 14.0, "photon-sphere": 3.0}
L = np.array([0.2126, 0.7152, 0.0722])


def child(name):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    rec = {}
    for view in ("order-1", "off"):
        cfg = replace(O.PRESETS["I7-DEV"], width=2048, height=1024, ring_view=view, boundary_total=0 if view != "off" else 32, **CANDS[name])
        r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
        try:
            for s, radius in STATES.items():
                t = O.film_time_at_radius(radius, RadialInfall(60.0), InfallTimeline(300.0))
                r.render(t, O.Shot("film", 0.0, O.FILM_SECONDS))
                np.save(OUT / f"{name}-{s}-{view}.npy", r.scene_linear(t, None))
                if view == "off" and s == "30rg":
                    rec["field_sha256"] = hashlib.sha256(r.flow.texture.read(alignment=1)).hexdigest()
                    rec["material_map_sha256"] = hashlib.sha256(r.flow.radiance.map.read(alignment=1)).hexdigest()
                    rec["material_time"] = r.flow.time
        finally:
            r.close()
    (OUT / f"{name}-hashes.json").write_bytes(json.dumps(rec, indent=1).encode())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in CANDS:
        subprocess.run([sys.executable, __file__, "child", name], check=True, cwd=ROOT)
    res = {"hashes": {n: json.loads((OUT / f"{n}-hashes.json").read_text()) for n in CANDS}, "images": {}}
    ctl_hash = res["hashes"]["r18"]
    res["material_identical"] = {n: h["field_sha256"] == ctl_hash["field_sha256"] and h["material_map_sha256"] == ctl_hash["material_map_sha256"]
                                 and h["material_time"] == ctl_hash["material_time"] for n, h in res["hashes"].items()}
    for s in STATES:
        for view in ("order-1", "off"):
            ctl = np.load(OUT / f"r18-{s}-{view}.npy").astype(np.float64)
            disk = (ctl @ L) > 0 if view == "order-1" else np.load(OUT / f"r18-{s}-order-1.npy").astype(np.float64) @ L > 0
            for n in ("r60", "r200"):
                ext = np.load(OUT / f"{n}-{s}-{view}.npy").astype(np.float64)
                same = np.all(ext == ctl, axis=-1)
                d = np.abs((ext - ctl) @ L) / np.maximum(ctl @ L, 1e-12)
                res["images"][f"{s}-{view}-{n}"] = {"control_disk_pixels": int(disk.sum()), "identical_fraction_in_disk": float(same[disk].mean()) if disk.any() else None,
                                                    "rel_diff_p99_in_disk": float(np.percentile(d[disk], 99)) if disk.any() else None,
                                                    "rel_diff_max_in_disk": float(d[disk].max()) if disk.any() else None,
                                                    "identical_fraction_all": float(same.mean())}
                np.save(OUT / f"diff-{n}-{s}-{view}.npy", ((ext - ctl) @ L).astype(np.float32))
                print(s, view, n, {k: (round(v, 6) if isinstance(v, float) else v) for k, v in res["images"][f"{s}-{view}-{n}"].items()}, flush=True)
    print("material identical:", res["material_identical"])
    (OUT / "inner.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "child":
        child(sys.argv[2])
    else:
        main()
