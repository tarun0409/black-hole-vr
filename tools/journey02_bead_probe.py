"""JOURNEY-01/02 section 7: beading probe at the material-texture level (RTX 3050).

Renders one small frame of a candidate (I7-DEV + overrides) at the JOURNEY-01/01 30 r_g film time so that every field and
material map is generated, then reads back, without ray tracing, display or blending:
  the inner field (4096^2) and D1 (the first outer domain) field and material map,
and writes matched world-space patches of the disk plane (a square of side SIDE r_g centred at radius R0 on the x axis of
each texture), upsampled with nearest-neighbour so texels stay visible, plus their numerical profiles along the azimuth.
Variant flags (passed as KEY=VALUE overrides of RenderConfig, or the special keys below) let the same region be compared
under different generators.
Output: renders/refinements/JOURNEY-01/02/beads/<tag>-*.png and <tag>.json.
Run: python tools/journey02_bead_probe.py TAG [R0] [key=value ...]"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/JOURNEY-01/02/beads"
SIDE = 3.0


def texture_array(tex):
    w, h = tex.size
    data = np.frombuffer(tex.read(alignment=1), np.float16).astype(np.float32)
    return data.reshape(h, w, tex.components)


def patch(arr, extent, r0, side=SIDE):
    n = arr.shape[0]
    texel = extent / n
    cx = int(round(n / 2 + r0 / texel))
    cy = n // 2
    h = int(round(side / texel / 2))
    return arr[cy - h:cy + h, cx - h:cx + h], texel


def image(a, path, size=768):
    lo, hi = np.percentile(a, [1, 99.5])
    v = np.clip((a - lo) / max(hi - lo, 1e-12), 0, 1)
    Image.fromarray((v * 255).astype(np.uint8)).resize((size, size), Image.NEAREST).save(path)


def main(tag, r0=19.0, overrides=None):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = replace(O.PRESETS["I7-DEV"], width=256, height=128, boundary_total=0, disk_extent=200.0, **(overrides or {}))
    t = O.film_time_at_radius(30.0, RadialInfall(60.0), InfallTimeline(300.0))
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    rec = {"tag": tag, "r0": r0, "side": SIDE, "overrides": overrides or {}, "film_time": t}
    try:
        r.render(t, O.Shot("film", 0.0, O.FILM_SECONDS))
        rec["material_time"] = r.flow.time
        d1f, d1m = r.flow.extra.fields[0], r.flow.extra.materials[0]
        inner_f = r.flow
        for name, tex, extent in (("inner-field", inner_f.texture, inner_f.extent), ("d1-field", d1f.texture, d1f.extent),
                                  ("d1-material", d1m.map, d1f.extent), ("inner-material", inner_f.radiance.map, inner_f.extent)):
            arr = texture_array(tex)
            if name.startswith("inner") and r0 + SIDE / 2 > inner_f.radii[1] * 1.04:
                continue
            p, texel = patch(arr, extent, r0)
            ch = p[..., 0] if name.endswith("field") else p[..., :3].mean(-1)
            image(ch, OUT / f"{tag}-{name}.png")
            np.save(OUT / f"{tag}-{name}.npy", p)
            # azimuthal profile through the patch centre column band: periodicity of brightness along filaments
            prof = ch[:, ch.shape[1] // 2 - 1:ch.shape[1] // 2 + 2].mean(1)
            spec = np.abs(np.fft.rfft(prof - prof.mean())) ** 2
            freqs = np.fft.rfftfreq(prof.size, d=texel)
            rec[name] = {"texel_r_g": texel, "size": list(p.shape), "mean": float(ch.mean()), "sd": float(ch.std()),
                         "profile_peak_period_r_g": float(1 / freqs[1 + int(np.argmax(spec[1:]))]),
                         "profile_peak_period_texels": float(1 / freqs[1 + int(np.argmax(spec[1:]))] / texel)}
            print(tag, name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rec[name].items()}, flush=True)
    finally:
        r.close()
    (OUT / f"{tag}.json").write_bytes(json.dumps(rec, indent=1).encode())


def parse(v):
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


if __name__ == "__main__":
    args = sys.argv[1:]
    tag = args[0]
    r0 = float(args[1]) if len(args) > 1 and "=" not in args[1] else 19.0
    ov = dict(a.split("=", 1) for a in args[1:] if "=" in a)
    main(tag, r0, {k: parse(v) for k, v in ov.items()})
