"""SCIENCE-01/03: the resolved compact benchmark (the I8-DEV preset with disk_delay = later), its stored frames, and what a rendered frame is
made of. Everything here builds the configuration from the preset itself, so digests are the preset's, not the studies' (named I7-DEV).

config(**)      the benchmark plus overrides
FRAMES          stored frames used for equality: first, far, both sides of 60, 30 and the sampling steps, the 5 r_g hold, horizon, last
brackets()      those frames derived again from the timeline and the renderer's rules, not typed in
observe(r, k)   renders stored frame k: hashes of the raw RGBA32F accumulation, the flag bytes and the final pixels, with the material times
Trace(r)        what the live path does: material generations and copies, cache hits, every scene draw with its camera, residual slices and
                target, every accumulation with its weight"""
from __future__ import annotations

import hashlib
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SCIENCE-01/03"
LAST = 26999
MODES = {"separate": {}, "schedule": dict(boundary_schedule="fused"), "buffer": dict(boundary_buffers="shared"),
         "combined": dict(boundary_schedule="fused", boundary_buffers="shared")}


def config(mode="separate", width=7680, delay="later", **changes):
    from cosmic_engine import offline as O
    return replace(O.PRESETS["I8-DEV"], disk_delay=delay, width=width, height=width // 2, **MODES[mode], **changes)


def renderer(cfg, profile=False, fixture=False):
    """fixture: SCIENCE-01/04, a small test configuration (other texture sizes of the disk's fields) that the strict preflight would refuse."""
    from cosmic_engine import offline as O
    return O.OfflineRenderer(cfg, require_renderer="RTX 3050", profile=profile, fixture=fixture)


def shot():
    from cosmic_engine import offline as O
    return O.Shot("journey", 0.0, 450.0)


def clocks():
    from cosmic_engine.infall import RadialInfall
    from cosmic_engine.journey import SCHEDULES, PacedTimeline
    c = config()
    return c, RadialInfall(c.fall_start), PacedTimeline(*SCHEDULES[c.journey])


def brackets():
    """{name: stored frame}: the last frame outside and the first inside 60 and 30 r_g, the sampling steps, the hold, the horizon, the ends."""
    from cosmic_engine.offline import film_time_at_radius
    c, fall, tl = clocks()
    crossing = {n: film_time_at_radius(x, fall, tl) * c.fps for n, x in (("60", 60.0), ("30", 30.0), ("5", 5.0), ("2", 2.0))}
    out = {"first": 0, "second": 1, "far-190rg": int(film_time_at_radius(190.0, fall, tl) * c.fps), "mid-14rg": int(film_time_at_radius(14.0, fall, tl) * c.fps)}
    for n in ("60", "30"):
        k = int(np.floor(crossing[n]))
        out[f"outside-{n}rg"], out[f"inside-{n}rg"] = k, k + 1
    strong = crossing["5"]
    for n, back in (("eight", c.ramp_seconds), ("sixteen", c.ramp_seconds / 2)):
        k = int(np.ceil(strong - back * c.fps - 1e-9))
        out[f"before-{n}"], out[f"first-{n}"] = k - 1, k
    out.update({"before-5rg": int(np.floor(strong)), "after-5rg": int(np.floor(strong)) + 1, "horizon": round(crossing["2"]), "last": LAST})
    return dict(sorted(out.items(), key=lambda q: q[1])), crossing


def sha(data):
    return hashlib.sha256(data if isinstance(data, (bytes, bytearray)) else np.ascontiguousarray(data).tobytes()).hexdigest()


def observe(r, k, keep=False):
    """Render stored frame k and describe it. keep: also return the raw accumulation, the flag and the final pixels."""
    final, meta = r.render(k / r.config.fps, shot())
    raw = r.accum.read(alignment=1)                                                     # RGBA32F as accumulated, before any presentation
    flag = r.flag_tex.read(alignment=1)
    d = r.delay
    rec = {"frame": k, "t": k / r.config.fps, "observer_radius": r.state(k / r.config.fps)["observer_radius"], "temporal_samples": meta["temporal_samples"], "exposure_shift_s": meta["exposure_shift_s"],
           "sample_disk_times": [s["disk_time"] for s in meta["sample_states"]], "boundary_samples": meta["timing"].get("refine_samples"),
           "lookbacks_M": [[float(v) for v in d.lookbacks(s["proper_time"])] for s in meta["sample_states"]],
           "later_lookbacks_M": [later_of(s["observer_radius"]) for s in meta["sample_states"]], "later_held_after_frame": d.later_held,
           "flagged_fraction": meta["timing"].get("refine_flagged_fraction"), "finite": bool(np.isfinite(np.frombuffer(raw, np.float32)).all()),
           "linear_rgba32f": sha(raw), "flag": sha(flag), "final": sha(final)}
    return (rec, raw, flag, final) if keep else rec


def later_of(radius):
    from cosmic_engine.disk_delay import later
    return later(radius)


class Proxy:
    """Forwards to a GL object and reports its draws."""

    def __init__(self, item, seen):
        self._item, self._seen = item, seen

    def __getattr__(self, name):
        return getattr(self._item, name)

    def render(self, *a, **k):
        self._seen()
        return self._item.render(*a, **k)


class Trace:
    """Counts and records one or more frames of a renderer. Reading uniforms changes no state; output is compared with and without it."""
    UNIFORMS = ("observer_radius", "pixel_offset", "footprint_scale", "elapsed_time", "camera_forward", "disk_delay_slice", "disk_delay_later_on", "disk_delay_later_slice")

    def __init__(self, r):
        self.r, self.undo = r, []
        self.reset()
        f, ex, lm, d = r.flow, r.flow.extra, r.delay.later_map, r.delay
        for name, field in (("D0", f), *((f"D{i + 1}", x) for i, x in enumerate(ex.fields))):
            self.wrap(field, "update", self.timed("field " + name, field))
        for name, m in (("D0", f.radiance), *((f"D{i + 1}", x) for i, x in enumerate(ex.materials))):
            self.wrap(m, "update", self.timed("map " + name, m))
        if lm is not None:
            self.wrap(lm, "update", self.timed("compact copy", lm))
        self.wrap(d, "bind", lambda real: lambda *a: (self.count("delay bind"), real(*a))[1])
        self.wrap(f, "bind", lambda real: lambda *a, **k: (self.count("field bind"), real(*a, **k))[1])
        for owner, attr, seen in ((r.view, "triangle", self.scene), (r, "copy_quad", self.copied)):
            real = getattr(owner, attr)
            setattr(owner, attr, Proxy(real, seen))
            self.undo.append((owner, attr, real))

    def reset(self):
        self.counts, self.scenes, self.copies, self.order = {}, [], [], []

    def count(self, name):
        self.counts[name] = self.counts.get(name, 0) + 1

    def wrap(self, item, attr, make):
        setattr(item, attr, make(getattr(item, attr)))
        self.undo.append((item, attr, None))

    def timed(self, name, item):
        def make(real):
            def call(*a, **k):
                before = item.time
                out = real(*a, **k)
                made = item.time != before
                self.count(name + (" made" if made else " reused"))
                if made:
                    self.order.append((name, item.time))
                return out
            return call
        return make

    def scene(self):
        r, p = self.r, self.r.view.program
        masked = r.scene is getattr(r, "scene_masked", None)
        held = (r.delay.later_held, r.flow.time, *r.flow.extra.times)
        row = ("boundary" if masked else "base", held, tuple((tuple(v) if isinstance(v := p[n].value, (tuple, list)) else v) if n in p else None for n in self.UNIFORMS))
        if not self.scenes or self.scenes[-1][0] != row:                          # the bands of one pass are one sample
            self.scenes.append([row, 0])
            self.order.append(("scene", row[0]))
        self.scenes[-1][1] += 1

    def copied(self):
        self.copies.append((float(self.r.copy["weight"].value)))

    def close(self):
        for item, attr, real in reversed(self.undo):
            setattr(item, attr, real) if real is not None else delattr(item, attr)
        self.undo = []
