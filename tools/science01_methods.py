"""SCIENCE-01/01 and 02: the disk at its emission times, by several methods, through one set of production optics (RTX 3050).

Only the disk's emission time differs between methods. Plain renders (the renderer's own path):
    global, phase, pivot, later, later-full     disk_delay = "", "phase", "pivot", "later", "later-full"
Assembled in linear light from several passes of the pivot renderer, each with its own slices, tent weights, image and domain selection:
    orders-01   SCIENCE-01/01's emulation of a second inner slice: later images at that report's per-state median (or pivot + 25 M), not continuous
    two-pass    the same with the renderer's continuous D_l(r_obs): what "later-full" should be
    reference, reference-half, reference-quarter   a ladder of slices per domain, 1, 1/2 and 1/4 M (a_k / 6)^1.5 apart, tent weights adding to one
    flat        the ring-mean disk (every response 1)
    shares, shares-flat   luminance by crossing order (1, 2, 3, 4) and material domain, with the real opacity and blends
    sky         the sky alone behind the disk
Samplings: point (one shutter time, 2 x 2, no boundary pass) and production. Every image goes through science02_store (identity built without the
renderer, refused on any mismatch). Run: python tools/science01_methods.py images WIDTH SAMPLING METHOD[,METHOD..] STATE.."""
import json
import math
import sys
import time

import moderngl
import numpy as np

import science02_store as store
from journey04_state import L, Study, film_time, study_config
from science01_delay import DELIVERED, OUT, directions, trace, visible

PATH = OUT / "methods"
INNER = np.array([6.0, 16.0, 48.0, 144.0])
SCALE = (INNER / 6) ** 1.5
PLAIN = {"global": "", "phase": "phase", "pivot": "pivot", "later": "later", "later-full": "later-full"}
STEP = {"reference": 1.0, "reference-half": 0.5, "reference-quarter": 0.25, "reference-double": 2.0}
OFF = (None, -1.0, -1.0)                     # a domain without a rung: weight zero by the shader's explicit test, whatever its offset


def spans(radius):
    """Range of lookbacks per domain over every crossing that can be seen (orders 1-4), with a margin for footprints; from the radius alone."""
    key = f"{radius!r}/{store.study_hash()}"
    path = PATH / "spans.json"
    d = json.loads(path.read_text()) if path.exists() else {}
    if key not in d:
        from science02_fit import band
        parts = [visible(trace(radius, directions(768, 384)[0], kmax=4, step=0.02))[1], band(radius, n=150, nb=180, kmax=4, step=0.02)[1]]
        if radius > 13:                      # rays toward a distant hole are too few on the sphere grid: add a cone
            cone = min(math.pi, 40 / radius)
            x, y = np.meshgrid(np.linspace(-cone, cone, 400), np.linspace(-cone, cone, 400))
            th, ph = np.hypot(x, y).ravel(), np.arctan2(y, x).ravel()
            parts.append(visible(trace(radius, np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), -np.cos(th)], -1), kmax=4, step=0.02))[1])
        rho, D = (np.concatenate([p[k] for p in parts]) for k in ("rho", "D"))
        out = []
        for a, b in ((6, 18.5), (15.8, 54), (47, 162), (143, 200)):
            m = (rho >= a) & (rho <= b)
            out.append([float(D[m].min()), float(D[m].max())])
        d = {**(json.loads(path.read_text()) if path.exists() else {}), key: out}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(json.dumps(d, indent=1).encode())
    return np.array(d[key])


def rungs_for(span, h):
    """Slices and tent sides covering [lo, hi]: the end slices hold everything beyond them."""
    out = []
    for (lo, hi), s in zip(span, SCALE):
        step = float(h * s)
        n = max(1, int(math.ceil((hi - lo) / step)) + 1)
        at = 0.5 * (lo + hi) + (np.arange(n) - 0.5 * (n - 1)) * step
        out.append([[float(v), 0.0 if i == 0 else step, 0.0 if i == n - 1 else step] for i, v in enumerate(at)])
    return out


def one(lookbacks):
    return [[[float(v), 0.0, 0.0]] for v in lookbacks]


def old_later(state, radius, p):
    """SCIENCE-01/01's later slice: the second image's median there, or pivot + 25 M where its survey had no row. Historical only."""
    rows = json.loads((DELIVERED / "delay/survey.json").read_text())["states"].get(state, {"rows": {}})["rows"]
    return rows["D0 6-17 order 2"]["D_p5_p50_p95_solid_angle"][1] if "D0 6-17 order 2" in rows else float(p[0]) + 25.0


def plan(state, method, width=2048, sampling="point", patch=None):
    """(identity, passes): passes None for a plain render; computed from names alone."""
    from cosmic_engine import disk_delay as DD
    if method in PLAIN or method == "sky":
        return store.identity(state, method, {"path": "the renderer's own"}, PLAIN.get(method, ""), width, sampling, patch), None
    cfg = store.config_for("pivot", width, sampling)
    radius = store.event(store.state_time(state, cfg), cfg)["radius"]
    p = DD.pivot(radius)
    flat = method in ("flat", "shares-flat")
    if method in ("orders-01", "two-pass"):
        later = old_later(state, radius, p) if method == "orders-01" else DD.later(radius)
        passes = [{"rungs": one(p), "image": 1}, {"rungs": one([later, *p[1:]]), "image": 2}]
    elif method in STEP:
        passes = [{"rungs": rungs_for(spans(radius), STEP[method]), "image": 0}]
    elif method == "flat":
        passes = [{"rungs": one(p), "image": 0}]
    elif method in ("shares", "shares-flat"):
        passes = [{"rungs": [one(p)[k] if k == d else [] for k in range(4)], "image": 10 + o} for o in (1, 2, 3, 4) for d in range(4)]
    else:
        raise ValueError(method)
    return store.identity(state, method, {"passes": passes, "flat": flat}, "pivot", width, sampling, patch), passes


class Ladder:
    """Stands in for DiskDelay: one rung of a ladder of slices per domain. A domain without a rung keeps its field and is switched off."""

    def __init__(self, base, rungs):
        self.base, self.rungs, self.i, self.held = base, rungs, 0, None

    def update(self, flow, disk_time, tiles):
        # Every rung of a domain starts from the same observer time, so tents over a reused field still add to one.
        want = []
        for k in range(4):
            own = self.rungs[k][min(self.i, len(self.rungs[k]) - 1)][0] if self.rungs[k] else 0.0
            live = self.i < len(self.rungs[k])
            want.append(self.held[k] if not live and self.held else disk_time - self.base.scale * own / 4)
        self.held = [float(v) for v in want]
        flow.extra.times = tuple(self.held[1:])
        flow.update(self.held[0], tiles=tiles)

    def bind(self, program, flow, proper_time):
        rows = [self.rungs[k][self.i] if self.i < len(self.rungs[k]) else OFF for k in range(4)]
        self.base.left, self.base.right = tuple(q[1] for q in rows), tuple(q[2] for q in rows)
        self.base.bind(program, flow, proper_time)
        self.base.left = self.base.right = (0.0,) * 4


class Accumulated(Exception):
    pass


class Bench:
    """One renderer (one delay mode, size and sampling) with the sky off."""

    def __init__(self, width=2048, patch=None, mode="pivot", sampling="point", **changes):
        self.s = Study("crop", width=width, disk_delay=mode, **{**store.SAMPLING[sampling], **changes})
        self.r, self.shot, self.mode, self.sampling, self.width = self.s.r, self.s.shot, mode, sampling, width
        self.base = self.r.delay
        self.gain = self.r.view.sky.gain
        self.r.view.sky.gain = 0.0
        self.whole = self.r._bands
        self.only(patch)

    def only(self, patch):
        """Draw just a patch (x, y, w, h in top-down pixels) of the panorama: the same pixels as the full frame's."""
        self.patch = [int(v) for v in patch] if patch else None
        if not patch:
            self.r._bands = self.whole
            return
        x, y, w, h = patch
        bottom = self.s.cfg.height - y - h

        def bands(framebuffer, count=None):
            for at in range(0, h, 64):
                framebuffer.scissor = (x, bottom + at, w, min(64, h - at))
                self.r.view.triangle.render(mode=moderngl.TRIANGLES, vertices=3)
                self.r.ctx.finish()
            framebuffer.scissor = None
        self.r._bands = bands

    def linear(self, t):
        # Neither the display of the whole sphere nor its readback is needed: stop once the light is accumulated.
        shown = self.r.view.display.present_scene

        def stop(_):
            raise Accumulated
        self.r.view.display.present_scene = stop
        try:
            self.r.render(t, self.shot)
        except Accumulated:
            pass
        finally:
            self.r.view.display.present_scene = shown
        x, y, w, h = self.patch or (0, 0, self.s.cfg.width, self.s.cfg.height)
        a = np.frombuffer(self.r.accum_fbo.read(viewport=(x, self.s.cfg.height - y - h, w, h), components=3, dtype="f4", alignment=1), np.float32)
        return a.reshape(h, w, 3)[::-1].copy()

    def ladder(self, t, rungs, image=0):
        lad = Ladder(self.base, rungs)
        self.r.delay, self.base.image, total = lad, image, 0.0
        try:
            for i in range(max(len(q) for q in rungs)):
                lad.i = i
                total = total + self.linear(t).astype(np.float64)
        finally:
            self.r.delay, self.base.image = self.base, 0
        return total

    def one(self, t, lookbacks, image=0):
        return self.ladder(t, one(lookbacks), image).astype(np.float32)

    def flat(self):
        """Context manager: every response 1, the ring-mean disk, whatever the slices."""
        bench = self

        class Flat:
            def __enter__(self):
                self.real = bench.r._field

                def field(disk_time):
                    self.real(disk_time)
                    bench.r.flow.extra.update(bench.r.flow.time)
                    bench.r.flow.radiance.update(bench.r.flow)
                    maps = [bench.r.flow.radiance.map, *(m.map for m in bench.r.flow.extra.materials)] + ([bench.base.later_map.map] if bench.base and bench.base.later_map else [])
                    for m in maps:
                        m.write(np.ones((*m.size, 4), np.float16).tobytes())
                        m.build_mipmaps()
                bench.r._field = field

            def __exit__(self, *_):
                bench.r._field = self.real
                bench.r.flow.time = bench.r.flow.extra.time = bench.r.flow.radiance.time = None
                for m in bench.r.flow.extra.materials:
                    m.time = None
                if bench.base and bench.base.later_map:
                    bench.base.later_map.time = None
        return Flat()

    def observed(self, t):
        st = self.r.state(t)
        return {"film_seconds": t, "proper_time_M": st["proper_time"], "radius": st["observer_radius"], "digest": self.s.cfg.digest()}

    def image(self, state, method):
        """The stored image, rendered only if this exact identity is not there yet."""
        ident, passes = plan(state, method, self.width, self.sampling, self.patch)
        if store.has(PATH, ident):
            return store.read(PATH, ident)
        t = store.state_time(state, self.s.cfg)
        began = time.perf_counter()
        if method == "sky":
            self.r.view.sky.gain = self.gain
            full = self.linear(t)
            self.r.view.sky.gain = 0.0
            arrays = {"linear": full - self.linear(t)}
        elif passes is None:
            arrays = {"linear": self.linear(t)}
        else:
            def run():
                if method in ("shares", "shares-flat"):
                    y = [(self.ladder(t, [q or [] for q in p["rungs"]], p["image"]) @ L.astype(np.float64)).astype(np.float32) for p in passes]
                    return {"luminance": np.stack(y).reshape(4, 4, *y[0].shape)}
                return {"linear": sum(self.ladder(t, p["rungs"], p["image"]) for p in passes).astype(np.float32)}
            if ident["parameters"]["flat"]:
                with self.flat():
                    arrays = run()
            else:
                arrays = run()
        store.write(PATH, ident, self.observed(t), **arrays)
        print(state, method, self.width, self.sampling, f"{time.perf_counter() - began:.1f} s", {k: f"{float(a.mean()):.6f}" for k, a in arrays.items()}, flush=True)
        return arrays

    def close(self):
        self.s.__exit__()


def images(width, sampling, methods, *states, patch=None):
    """Grouped by renderer configuration: one renderer at a time."""
    groups = {}
    for m in methods.split(","):
        groups.setdefault(PLAIN.get(m, "" if m == "sky" else "pivot"), []).append(m)
    for mode, names in groups.items():
        cfg = store.config_for(mode, int(width), sampling)
        if all(store.has(PATH, plan(s, m, int(width), sampling, patch)[0]) for s in states for m in names):
            print("stored already:", mode or "global", names, flush=True)
            continue
        b = Bench(int(width), patch, mode, sampling)
        assert b.s.cfg.digest() == cfg.digest()
        try:
            for s in states:
                for m in names:
                    b.image(s, m)
        finally:
            b.close()


def load(state, method, width=2048, sampling="point", patch=None):
    """The reader of every comparison: the identity expected now, or nothing."""
    return store.read(PATH, plan(state, method, width, sampling, patch)[0])


if __name__ == "__main__":
    {"images": images}[sys.argv[1]](*sys.argv[2:])
