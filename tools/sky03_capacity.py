"""SKY-01/03 sections 6-7: significant-star hybrid capacity, and the faint-source mean map that remains.

The sky02 catalogue with the hybrid's explicit set at capacity N in {0 (mean map only: SKY-01/01's fallback), 256,
1024, 4096 (accepted), 8192} against N = 16384 as the reference (the set reaches V = 7.04; no coarse cell exceeds 13
stars, far below the walk's 64), so every star brighter than V ~ 7 is evaluated exactly in the reference.
Views (60-degree perspective at 1280 px, the 8K pitch; production display path with sky02g's gain; economical lensing;
shutter 0 and exact field, so differences are the sky's alone): forward at 14 r_g, the photon-sphere vicinity forward
(yaw 48, pitch 4: the review orientation) and toward the bright inner disk-image edge, the horizon forward, 1 r_g
forward, and the film end rear-facing.
Per capacity and view: display difference against the reference (max, pixels above 1 and 4 codes), linear flux ratio;
and the images that change between N = 4096 and the reference (connected regions of the linear difference above 2% of
its maximum): count, and per image the reference/candidate flux and peak ratios (the stars ranked 4,097-16,384, i.e.
just below the selection threshold, and their magnified images).
Section 7 (mean map): the same views rendered with the hybrid (N = 4096) against N = 16384 measure the faint-source
mean map's residual where it is used; seams are tested with views centred on a cube edge and corner (yaw 45, pitch 0 /
35.26) at 60 r_g.
--deep: the reference's own convergence (4096, 16384, 32768 against 65536, V <= 8.31) on forward-14 and ps-forward.
Run from the project venv: python tools/sky03_capacity.py [--seed S | --deep]
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/03/capacity"
CAPS = (0, 256, 1024, 4096, 8192, 16384)
REF = 16384
LUMA = np.array([0.2126, 0.7152, 0.0722])
VIEWS = {"forward-14": ("14", 0.0, 0.0), "ps-forward": ("photon-sphere", 48.0, 4.0), "ps-inner": ("photon-sphere", None, None),
         "horizon-forward": ("horizon", 0.0, 0.0), "1rg-forward": ("interior", 0.0, 0.0), "end-rear": ("end", 180.0, 0.0),
         "edge-60": ("60", 45.0, 0.0), "corner-60": ("60", 45.0, 35.26),
         # Inside the photon sphere a forward 60-degree view is all shadow: the review orientations toward the lensed sky.
         "horizon-side": ("horizon", 48.0, 4.0), "1rg-side": ("interior", 66.0, 5.0)}


def render(state, yaw, pitch, cap, seed, out):
    import sky02_galaxy_path as GP
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import sky_catalogue as SC
    t = GP.film_time(state)
    cfg = replace(PRESETS["D09-S1-R3"], width=1280, height=1280, projection="perspective", fov=60.0, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model="sky02g", shutter_degrees=0.0, field_reuse="exact")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        a = SC.build(replace(SC.preset("sky02g"), bright_n=int(cap), seed=int(seed)))
        r.view.sky.release()
        r.view.sky = a.upload(r.ctx)
        shot = Shot(state, t - 1.0, t + 1.0, float(yaw), float(pitch))
        rgb, _ = r.render(t, shot)
        lin = r.scene_linear(t, shot)
        np.savez_compressed(out, rgb=rgb, lin=lin.astype(np.float32))
    finally:
        r.close()


def inner_direction():
    """The photon-sphere 'inner' field of SKY-01/01's occultation locator (disk-image edge above the shadow)."""
    import sky01_occult as O
    O.OUT = ROOT / "renders/refinements/SKY-01/01/occult"
    return O.fields("photon-sphere")["inner"]


def get(view, cap, seed):
    state, yaw, pitch = VIEWS[view]
    if yaw is None:
        yaw, pitch = inner_direction()
    p = OUT / f"s{seed}" / f"{view}-{cap}.npz"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        subprocess.run([sys.executable, __file__, "--render", state, str(yaw), str(pitch), str(cap), str(seed), str(p)], check=True)
    return np.load(p)


def components(mask):
    from sky02_galaxy_path import components as c
    return c(mask)


def main(seed=7, views=tuple(VIEWS), caps=CAPS, ref_cap=REF, tag=""):
    result = {}
    for view in views:
        ref = get(view, ref_cap, seed)
        rd, rl = ref["rgb"].astype(int), ref["lin"] @ LUMA
        entry = {}
        for cap in caps:
            if cap == ref_cap:
                continue
            c = get(view, cap, seed)
            dd = np.abs(c["rgb"].astype(int) - rd).max(-1)
            cl = c["lin"] @ LUMA
            e = dict(display_max=int(dd.max()), over_1=int((dd > 1).sum()), over_4=int((dd > 4).sum()),
                     flux_ratio=float(cl.sum() / rl.sum()))
            if cap in (0, 4096):
                diff = rl - cl
                if diff.max() > 0:
                    lab, n = components(diff > 0.02 * diff.max())
                    imgs = []
                    for k in range(1, n + 1):
                        m = lab == k
                        grown = m.copy()
                        for _ in range(2):
                            grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
                        imgs.append((float(rl[grown].sum()), float(cl[grown].sum() / max(rl[grown].sum(), 1e-30)),
                                     float(cl[grown].max() / max(rl[grown].max(), 1e-30)), int(dd[grown].max())))
                    imgs.sort(reverse=True)
                    e["changed_images"] = len(imgs)
                    e["largest_changed_images_flux_peak_ratio_maxcodes"] = [[round(a, 4), round(b, 4), d] for _, a, b, d in imgs[:8]]
            entry[str(cap)] = e
        result[view] = entry
        print(view, json.dumps({k: {a: b for a, b in v.items() if a != "largest_changed_images_flux_peak_ratio_maxcodes"} for k, v in entry.items()}), flush=True)
    path = OUT / f"capacity-s{seed}{tag}.json"
    path.write_text(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], a[1], a[2], a[3], a[4], a[5])
    elif len(sys.argv) > 1 and sys.argv[1] == "--deep":
        # Convergence of the reference itself: 16384 and 32768 against 65536 (V <= 8.31; at most 41 stars per coarse cell).
        main(7, views=("forward-14", "ps-forward"), caps=(4096, 16384, 32768), ref_cap=65536, tag="-deep")
    elif len(sys.argv) > 2 and sys.argv[1] == "--views":
        main(7, views=tuple(sys.argv[2].split(",")), tag="-" + sys.argv[2].replace(",", "-"))
    elif len(sys.argv) > 2 and sys.argv[1] == "--seed":
        main(int(sys.argv[2]), views=("ps-forward", "ps-inner", "horizon-forward"), caps=(0, 1024, 4096, 8192))
    else:
        main()
