"""SKY-01/02 section 4: the explicit SKY-01/01 control.

  record   write tools/data/sky01_control/control.json (tracked): seed, every model parameter and type, the cache key,
           SHA-256 of the generated catalogue arrays and the unresolved map, the GPU assets (records, cells, cube maps),
           extended-source parameters, presentation scale, PSF, renderer configuration, and numerical references
           (catalogue totals and counts; component means and checksums of a 1024 x 512 unlensed render and of a
           512 x 256 lensed economical frame at the photon-sphere vicinity)
  check    rebuild everything from scratch (no cache) and compare with the record
  verify   the same from the cached catalogue (fast; after shader or code changes)
Run from the project venv: python tools/sky02_control.py record | check | verify
"""
from dataclasses import asdict, replace
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
DATA = ROOT / "tools/data/sky01_control"
LOCAL = ROOT / "renders/refinements/SKY-01/02/control"


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def measure():
    from cosmic_engine import sky_catalogue as SC
    from cosmic_engine import sky_model as SM
    settings = SC.SkySettings()
    m = SC.model_catalogue(settings)
    assets = SC.build(settings)
    lum = m["rgb"] @ SC.LUMA
    out = dict(
        name="SKY-01/01 control", sky_model_option="sky01",
        settings=dict(seed=settings.seed, v_lim=settings.v_lim, cell_n=settings.cell_n, diffuse_face=settings.diffuse_face,
                      mean_face=settings.mean_face, centre_angle_deg=settings.centre_angle_deg),
        galaxy=asdict(settings.galaxy), types=[asdict(t) for t in SM.TYPES],
        generation_grid=dict(n_lat=256, n_lon=512, n_shell=160, s_min_pc=1.0, s_max_pc=30000.0, diffuse_shape=[512, 1024]),
        cache_key=settings.key(),
        catalogue_sha256={k: sha(m[k]) for k in ("direction", "v", "mv", "distance", "teff", "av", "kind", "rgb", "diffuse", "dust_column_av")},
        assets_sha256=dict(pos=sha(assets.pos), rgb=sha(assets.rgb), cells=sha(assets.cells), diffuse=sha(assets.diffuse), mean=sha(assets.mean)),
        presentation_scale=assets.scale, presentation_basis="all-sky mean luminance matched to S0's (0.00264)",
        psf_radians=assets.psf, galactic_frame=SC.galactic_frame(settings.centre_angle_deg).tolist(),
        extended_sources=[{k: (np.asarray(v).tolist() if not isinstance(v, str) else v) for k, v in s.items()} for s in assets.sources],
        renderer_configuration="D09-S1-R3 + lens_footprint=point-strip + lens_disk=line-emission-exact (economical) or "
                               "line-emission-xgt-exact (development), sky_model=sky01; shaders with SKY_CATALOGUE",
        references=dict(stars=int(lum.size), catalogue_luminosity_sum=float(lum.sum()),
                        counts={str(v): int((m["v"] < v).sum()) for v in (2, 4, 6, 8, 10, 11)},
                        unresolved_luminosity_sum=float((m["diffuse"] @ SC.LUMA).sum())))
    # Unlensed and lensed renders.
    import sky01_gpu as G
    sky = G.CatalogueSky(assets, (1024, 512))
    try:
        comps = {}
        for c, name in ((0, "all"), (1, "stars"), (2, "diffuse"), (3, "extended"), (4, "mean")):
            img, _ = sky.render(c)
            comps[name] = dict(mean=[float(x) for x in img.reshape(-1, 3).mean(0)], sha256=sha(img))
        out["references"]["unlensed_1024x512"] = comps
    finally:
        sky.close()
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    t = states()["photon-sphere"]
    cfg = replace(PRESETS["D09-S1-R3"], width=512, height=256, shutter_degrees=0.0, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model="sky01")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot("ps", t - 1.0, t + 1.0, 0.0, 0.0)
        rgb, _ = r.render(t, shot)
        lin = r.scene_linear(t, shot)
        out["references"]["lensed_photon_sphere_512x256"] = dict(display_sha256=sha(rgb), linear_mean=[float(x) for x in lin.reshape(-1, 3).mean(0)])
    finally:
        r.close()
    return out, settings


def main(mode):
    DATA.mkdir(parents=True, exist_ok=True)
    if mode == "record":
        out, settings = measure()
        (DATA / "control.json").write_text(json.dumps(out, indent=1))
        LOCAL.mkdir(parents=True, exist_ok=True)
        from cosmic_engine import sky_catalogue as SC
        src = SC.CACHE / f"model-{settings.key()}.npz"
        shutil.copy(src, LOCAL / src.name)                     # local copy of the control catalogue (not tracked)
        print(json.dumps({k: out[k] for k in ("cache_key", "presentation_scale", "references")})[:1500])
    else:
        ref = json.loads((DATA / "control.json").read_text())
        from cosmic_engine import sky_catalogue as SC
        cached = SC.CACHE / f"model-{ref['cache_key']}.npz"
        moved = cached.with_suffix(".npz.bak")
        if cached.exists() and mode == "check":
            cached.rename(moved)                               # force regeneration from scratch
        try:
            out, _ = measure()
        finally:
            if moved.exists():
                if cached.exists():
                    moved.unlink()
                else:
                    moved.rename(cached)
        diffs = []
        for k in ("cache_key", "catalogue_sha256", "assets_sha256", "presentation_scale", "extended_sources", "references"):
            if out[k] != ref[k]:
                diffs.append(k)
        print("control reproduced exactly" if not diffs else f"differences: {diffs}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "record")
