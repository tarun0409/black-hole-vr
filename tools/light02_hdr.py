"""LIGHT-01/02 sections 22-23: HDR stress with the refined sources, the negative-component mechanism, crossing 5+.

  stress     8K one-sample frames (stored values) on the float32 and half-float targets: maxima, clip and domain flags,
             negative components; the accumulated production frame's maximum; the value reaching the bloom chain.
  negatives  where negative components go: a shader writes known negative values to RGBA16F and reads them back
             (read-back and texelFetch); the same film frame on both targets, compared value by value.
  cross5     the preserved crossing-5+ crops at native 8K (line-emission-xgt-qq-exact) under legacy and spectral
             materials: their share of the light and the display change if order 5+ were removed, or 20% and 100% off.
Run from the project venv (one process per 8K render): python tools/light02_hdr.py stress|negatives|cross5
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/hdr"
LUMA = np.array([0.2126, 0.7152, 0.0722])
STATES = ("cut-14rg", "photon-sphere", "horizon", "late", "interior", "end")


def renderer(name, **kw):
    from cosmic_engine.offline import PRESETS, OfflineRenderer
    from light02_render import CONFIGS
    base = dict(width=7680, height=3840, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact", lens_footprint="point-strip", lens_disk="line-emission-exact")
    return OfflineRenderer(replace(PRESETS["D09-S1-R3"], **{**base, **CONFIGS[name], **kw}), "RTX 3050", profile=True)


def one(state, name, target, out):
    import light01_frequency as F
    from light01_hdr import Sampler, gpu_memory_mib
    from cosmic_engine.offline import Shot
    base = gpu_memory_mib()
    s = Sampler(); s.start()
    r = renderer(name, scene_f32=target == "f32")
    t = F.film_states()[state][0]
    shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot)
    began = time.perf_counter(); r.render(t, shot); sec = time.perf_counter() - began
    a = np.frombuffer(r.accum.read(alignment=1), np.float32).reshape(3840, 7680, 4)
    mx, mn = a[..., :3].max(-1), a[..., :3].min(-1)
    fl = np.round(a[..., 3] - 1)
    neg = -mn[mn < 0]
    d = dict(state=state, config=name, target=target, max_component=float(mx.max()), headroom=float(65504 / mx.max()), clipped=int((fl % 1024 > 0).sum()), out_of_domain=int((fl >= 1024).sum()),
             nonfinite=int((~np.isfinite(a)).sum()), negative_pixels=int(neg.size), negative_max=float(neg.max()) if neg.size else 0.0,
             negative_median=float(np.median(neg)) if neg.size else 0.0, negative_below_half_subnormal=int((neg < 2.98e-8).sum()),
             bright_negative=int(((mn < 0) & (a[..., :3] @ LUMA > 1e-3)).sum()), frame_s=sec, gpu_increase_mib=s.peak - base, renderer=r.renderer)
    s.running = False
    r.close()
    Path(out).write_text(json.dumps(d))


def stress():
    rows = []
    for name in ("D5-29k", "D5-16k", "D2-29k"):
        for state in STATES:
            for target in ("f32", "f16") if name == "D5-29k" else ("f32",):
                p = OUT / f"stress-{name}-{state}-{target}.json"
                if not p.exists():
                    q = subprocess.run([sys.executable, __file__, "one", state, name, target, str(p)], capture_output=True, text=True)
                    if not p.exists():
                        print("FAILED", name, state, target, q.stderr[-1500:], flush=True); continue
                d = json.loads(p.read_text()); rows.append(d)
                print(name, state, target, {k: d[k] for k in ("max_component", "headroom", "clipped", "out_of_domain", "nonfinite", "negative_pixels", "negative_max", "negative_median", "bright_negative", "frame_s", "gpu_increase_mib")}, flush=True)
    (OUT / "stress.json").write_text(json.dumps(rows, indent=1))


def negatives():
    import moderngl
    import light01_frequency as F
    from cosmic_engine.offline import Shot
    res = {}
    r = renderer("D5-29k", width=2048, height=1024)
    ctx = r.ctx
    vals = -(10.0 ** np.arange(-1, -11, -1.0))
    vs = "#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }"
    p = ctx.program(vertex_shader=vs, fragment_shader="#version 330\nout vec4 c; void main(){ c = vec4(vec3(-pow(10.0, -1.0 - floor(gl_FragCoord.x))), 1.0); }")
    copy = ctx.program(vertex_shader=vs, fragment_shader="#version 330\nuniform sampler2D s; out vec4 c; void main(){ c = texelFetch(s, ivec2(gl_FragCoord.xy), 0); }")
    for fmt in ("f2", "f4"):
        t = ctx.texture((10, 1), 4, dtype=fmt); f = ctx.framebuffer(color_attachments=[t]); f.use()
        ctx.vertex_array(p, []).render(mode=moderngl.TRIANGLES, vertices=3)
        read = np.frombuffer(t.read(), np.float16 if fmt == "f2" else np.float32)[::4].astype(float)
        t2 = ctx.texture((10, 1), 4, dtype="f4"); f2 = ctx.framebuffer(color_attachments=[t2]); f2.use(); t.use(location=0)
        ctx.vertex_array(copy, []).render(mode=moderngl.TRIANGLES, vertices=3)
        fetch = np.frombuffer(t2.read(), np.float32)[::4].astype(float)
        res[f"target {fmt}"] = [dict(written=float(v), stored=float(a), fetched=float(b)) for v, a, b in zip(vals, read, fetch)]
        print(fmt, [(f"{v:.0e}", f"{a:.2e}", f"{b:.2e}") for v, a, b in zip(vals, read, fetch)])
    frames = {}
    t = F.film_states()["photon-sphere"][0]
    shot = Shot("x", t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot); frames["f32"] = r.scene_linear(t, shot).astype(float)
    r.close()
    r = renderer("D5-29k", width=2048, height=1024, scene_f32=False)
    r.render(t, shot); frames["f16"] = r.scene_linear(t, shot).astype(float)
    raw = np.frombuffer(r.scene_texture.read(alignment=1), np.float16)
    r.close()
    a, b = frames["f32"], frames["f16"]
    n = a < 0
    mag = -a[n]
    bins = [0, 2.98e-8, 1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1]
    res["film frame"] = dict(negative_components_f32=int(n.sum()), still_negative_f16=int((b[n] < 0).sum()), zero_f16=int((b[n] == 0).sum()), positive_f16=int((b[n] > 0).sum()),
                             by_magnitude=[dict(lo=lo, hi=hi, count=int(((mag >= lo) & (mag < hi)).sum()), kept_negative=int((b[n][(mag >= lo) & (mag < hi)] < 0).sum())) for lo, hi in zip(bins[:-1], bins[1:])],
                             negative_light_share=float(-(a * LUMA).clip(max=0).sum() / np.maximum(a @ LUMA, 0).sum()))
    print(json.dumps(res["film frame"]))
    (OUT / "negatives.json").write_text(json.dumps(res, indent=1))


def cross_one(state, name, view, out):
    import ring02_frames as RF
    from cosmic_engine.offline import Shot
    r = renderer(name, lens_disk="line-emission-xgt-qq-exact", ring_view=view)
    t = RF.film_time(state)
    shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot)
    lin = r.scene_linear(t, shot)[::-1]
    np.savez(out, **{k: lin[r0:r0 + RF.P, c0:c0 + RF.P] for k, (c0, r0) in RF.crops(r.state(t)["observer_radius"]).items()})
    r.close()


def cross5():
    from cosmic_engine.offline import PRESETS, OfflineRenderer
    res, crops = {}, {}
    for state in ("end", "horizon"):
        for name in ("D0-legacy", "D2L-29k", "D5-29k", "D5-16k"):
            for view in ("order-5+", "disk", "off"):
                p = OUT / f"cross5-{state}-{name}-{view}.npz"
                if not p.exists():
                    q = subprocess.run([sys.executable, __file__, "cross_one", state, name, view, str(p)], capture_output=True, text=True)
                    if not p.exists():
                        print("FAILED", p.name, q.stderr[-1500:], flush=True); continue
                crops[state, name, view] = {k: v.astype(float) for k, v in np.load(p).items()}
    r = renderer("D5-29k", width=64, height=32)                       # the accepted display, applied to the crops (bloom off)
    from light02_display import show
    for (state, name, view), c in crops.items():
        if view != "off":
            continue
        five, disk = crops[state, name, "order-5+"], crops[state, name, "disk"]
        codes = {}
        for lab, k in (("removed", -1.0), ("20% off", 0.2), ("100% off", 1.0)):
            d = 0
            for side in ("left", "right"):
                full = np.concatenate([c[side], c[side]], 1)
                alt = full + k * np.concatenate([five[side], five[side]], 1)
                d = max(d, int(np.abs(show(r, full, 0.0).astype(int) - show(r, alt, 0.0).astype(int)).max()))
            codes[lab] = d
        y5, yd, yo = (sum((x[s] @ LUMA).sum() for s in ("left", "right")) for x in (five, disk, c))
        pk = max(float(((five[s] @ LUMA) / np.maximum(c[s] @ LUMA, 1e-9)).max()) for s in ("left", "right"))
        res[f"{state} {name}"] = dict(share_of_disk_light=float(y5 / yd), share_of_crop_light=float(y5 / yo), max_pixel_share=pk, display_codes=codes)
        print(state, name, res[f"{state} {name}"], flush=True)
    r.close()
    (OUT / "cross5.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"one": one, "cross_one": cross_one, "stress": stress, "negatives": negatives, "cross5": cross5}[sys.argv[1]](*sys.argv[2:])
