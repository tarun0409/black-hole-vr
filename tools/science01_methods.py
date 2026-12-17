"""SCIENCE-01/01: the frozen global slice, the phase-only correction and the pivoted slices against a time-ordered reference (RTX 3050).

Every image is the production renderer's: same rays, footprints, filters, blends and opacity. Only the disk's emission time differs.
    global     I8-DEV: the whole disk on the slice T_obs
    phase      that slice, turned back by each ray's whole lookback
    pivot      one slice per material domain at D_p(domain, r_obs), turned by the rest (disk_delay = "pivot")
    pivot2     as pivot with two slices for the inner 6-18 r_g domain, blended linearly in lookback (emulated by two passes)
    orders     as pivot, with a second inner slice for the later images alone, at their own mean lookback (two passes: emulated)
    reference  each domain rendered on a ladder of slices spaced h_k in lookback with tent weights that add to one, the rest turned as above; summed
               in linear light. Error second order in h_k = h (a_k / 6)^1.5, a_k the domain's inner radius
One shutter sample, 2 x 2 spatial samples, no boundary pass (the same for all). The sky is added once, from its own pass.

orders STATE..    adds that method to existing images
patch             convergence at native 8K density at 60 r_g: is the reference's floor there the sphere grid's filtering?
images STATE..    all five, linear disk layers and the ring-mean disk (flat response maps), to methods/<state>.npz
converge STATE..  the reference at h = 4, 2, 1, 0.5 M
direct STATE..    single pixels rendered with every domain exactly at that pixel's own lookback: an evaluation without ladder, tent or turn
Output: renders/refinements/SCIENCE-01/01/methods/. Run: python tools/science01_methods.py images 14rg"""
import json
import math
import sys
import time

import moderngl
import numpy as np

from journey04_state import L, Study, source_hash
from science01_delay import OUT, directions, trace, visible
from science01_survey import STATES, observer

PATH = OUT / "methods"
INNER = np.array([6.0, 16.0, 48.0, 144.0])
SCALE = (INNER / 6) ** 1.5
H = 1.0
METHODS = ("global", "phase", "pivot", "pivot2", "reference")


def film_state(study, name):
    if name == "last-frame":
        return study.last_frame / study.cfg.fps
    return study.at_radius(STATES[name])["t"]


def spans(name):
    """Range of lookbacks per domain over every crossing that can be seen (orders 1-3), with a margin for footprints."""
    path = PATH / "spans.json"
    d = json.loads(path.read_text()) if path.exists() else {}
    if name not in d:
        r0 = observer(name)
        order, v = visible(trace(r0, directions(1024, 512)[0], kmax=3, step=0.02))
        cone = min(math.pi, 40 / r0) if r0 > 13 else None      # rays toward a distant hole are too few on the sphere grid: add a cone
        parts = [v]
        if cone:
            x, y = np.meshgrid(np.linspace(-cone, cone, 500), np.linspace(-cone, cone, 500))
            th, ph = np.hypot(x, y).ravel(), np.arctan2(y, x).ravel()
            parts.append(visible(trace(r0, np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), -np.cos(th)], -1), kmax=3, step=0.02))[1])
        rho, D = (np.concatenate([p[k] for p in parts]) for k in ("rho", "D"))
        out = []
        for a, b in ((6, 18.5), (15.8, 54), (47, 162), (143, 200)):
            m = (rho >= a) & (rho <= b)
            out.append([float(D[m].min()), float(D[m].max())])
        d[name] = out
        PATH.mkdir(parents=True, exist_ok=True)
        path.write_bytes(json.dumps(d, indent=1).encode())
    return np.array(d[name])


class Ladder:
    """Stands in for DiskDelay: one rung of a ladder of slices per domain. A domain without a rung keeps its field and has weight 0."""

    def __init__(self, base, rungs):
        self.base, self.rungs, self.i, self.held = base, rungs, 0, None

    def update(self, flow, disk_time, tiles):
        want = []
        for k in range(4):
            rung = self.rungs[k][self.i] if self.i < len(self.rungs[k]) else None
            want.append(self.held[k] if rung is None and self.held else disk_time - self.base.scale * (rung[0] if rung else self.rungs[k][-1][0]) / 4)
        self.held = [float(v) for v in want]
        flow.extra.times = tuple(self.held[1:])
        flow.update(self.held[0], tiles=tiles)

    def bind(self, program, flow, proper_time):
        none = (None, 1e-20, 1e-20)
        rows = [self.rungs[k][self.i] if self.i < len(self.rungs[k]) else none for k in range(4)]
        self.base.left, self.base.right = tuple(q[1] for q in rows), tuple(q[2] for q in rows)
        self.base.bind(program, flow, proper_time)
        self.base.left = self.base.right = (0.0,) * 4


def rungs_for(span, h):
    """Slices and tent sides covering [lo, hi]: the end slices hold everything beyond them."""
    out = []
    for (lo, hi), s in zip(span, SCALE):
        step = h * s
        n = max(1, int(math.ceil((hi - lo) / step)) + 1)
        at = 0.5 * (lo + hi) + (np.arange(n) - 0.5 * (n - 1)) * step
        out.append([(float(v), 0.0 if i == 0 else step, 0.0 if i == n - 1 else step) for i, v in enumerate(at)])
    return out


class Accumulated(Exception):
    pass


class Bench:
    """One renderer in the delayed mode for every method but the global slice, which is I8-DEV itself."""

    def __init__(self, width=2048, height=None, patch=None, spatial=2):
        self.s = Study("crop", width=width, disk_delay="pivot", shutter_degrees=0.0, spatial_samples=spatial, boundary_total=0)
        self.r, self.shot = self.s.r, self.s.shot
        self.base = self.r.delay
        self.gain = self.r.view.sky.gain
        self.r.view.sky.gain = 0.0
        self.only(patch)

    def only(self, patch):
        """Draw just a patch (x, y, w, h in top-down pixels) of the panorama: the same pixels as the full frame's."""
        self.patch = patch
        if not patch:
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
        if not self.patch:
            self.r.render(t, self.shot)
            return self.s.linear()
        # A patch needs neither the display of the whole sphere nor its readback: stop once the light is accumulated.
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
        x, y, w, h = self.patch
        a = np.frombuffer(self.r.accum_fbo.read(viewport=(x, self.s.cfg.height - y - h, w, h), components=3, dtype="f4", alignment=1), np.float32)
        return a.reshape(h, w, 3)[::-1].copy()

    def one(self, t, lookbacks):
        """One slice per domain at the given lookbacks (M)."""
        return self.ladder(t, [[(float(v), 0.0, 0.0)] for v in lookbacks])[0]

    def ladder(self, t, rungs):
        lad = Ladder(self.base, rungs)
        self.r.delay = lad
        n, total = max(len(q) for q in rungs), 0.0
        try:
            for i in range(n):
                lad.i = i
                total = total + self.linear(t).astype(np.float64)
        finally:
            self.r.delay = self.base
        return total.astype(np.float32), n

    def pivots(self, t):
        return self.base.lookbacks(self.r.state(t)["proper_time"])

    def method(self, name, t, span, h=H):
        p = self.pivots(t)
        if name == "phase":
            return self.one(t, np.zeros(4))
        if name == "pivot":
            return self.one(t, p)
        if name == "pivot2":
            return self.ladder(t, two_slices(p))[0]
        if name == "reference":
            return self.ladder(t, rungs_for(span, h))[0]
        raise ValueError(name)

    def orders(self, t, name):
        """First images from the pivots; later ones from an inner slice at the median lookback of the second image (the outer domains' stay)."""
        p = self.pivots(t)
        survey = json.loads((OUT / "delay/survey.json").read_text())["states"][name]["rows"]
        later = p.copy()
        later[0] = survey.get("D0 6-17 order 2", {"D_p5_p50_p95_solid_angle": [0, p[0] + 25.0, 0]})["D_p5_p50_p95_solid_angle"][1]
        total = 0.0
        try:
            for image, look in ((1, p), (2, later)):
                self.base.image = image
                total = total + self.one(t, look).astype(np.float64)
        finally:
            self.base.image = 0
        return total.astype(np.float32), float(later[0])

    def flat(self, t):
        """The ring-mean disk: every response 1."""
        real = self.r._field

        def field(disk_time):
            real(disk_time)
            self.r.flow.extra.update(self.r.flow.time)
            self.r.flow.radiance.update(self.r.flow)
            for m in (self.r.flow.radiance, *self.r.flow.extra.materials):
                m.map.write(np.ones((*m.map.size, 4), np.float16).tobytes())
                m.map.build_mipmaps()
        self.r._field = field
        try:
            return self.one(t, self.pivots(t))
        finally:
            self.r._field = real
            self.r.flow.time = self.r.flow.extra.time = self.r.flow.radiance.time = None
            for m in self.r.flow.extra.materials:
                m.time = None

    def close(self):
        self.s.__exit__()


def two_slices(p, low=-5.0, high=16.0):
    """The inner domain at D_p - 5 M and D_p + 16 M: the near and the far, lensed side of the direct image; others one slice."""
    return [[(p[0] + low, 0.0, high - low), (p[0] + high, high - low, 0.0)], *([(float(v), 0.0, 0.0)] for v in p[1:])]


def global_slice(t, width=2048, sky=False, patch=None, spatial=2, sky_once=False):
    """I8-DEV itself (no delay code compiled): disk layer and, on request, the sky layer (sky_once: of the first frame only)."""
    b = Bench.__new__(Bench)
    b.s = Study("crop", width=width, shutter_degrees=0.0, spatial_samples=spatial, boundary_total=0)
    b.r, b.shot, gain = b.s.r, b.s.shot, b.s.r.view.sky.gain
    b.only(patch)
    try:
        out = {}
        for name, q in t.items():
            full = b.linear(q) if sky or sky_once and not out else None
            b.r.view.sky.gain = 0.0
            disk = b.linear(q)
            b.r.view.sky.gain = gain
            out[name] = (disk, None if full is None else full - disk)
        return out
    finally:
        b.close()


def images(*names):
    PATH.mkdir(parents=True, exist_ok=True)
    b = Bench()
    try:
        t = {n: film_state(b.s, n) for n in names}
        rows = {}
        for n in names:
            span, row = spans(n), {}
            for m in METHODS[1:]:
                began = time.perf_counter()
                row[m] = b.method(m, t[n], span)
                print(n, m, f"{time.perf_counter() - began:.1f} s", f"mean {float((row[m] @ L).mean()):.5f}", flush=True)
            row["flat"] = b.flat(t[n])
            rows[n] = row
            info = {"state": n, "t": t[n], "radius": b.r.state(t[n])["observer_radius"], "T_obs": b.r.state(t[n])["proper_time"], "pivots": b.pivots(t[n]).tolist(), "spans": span.tolist(), "h": H, "rungs": [len(q) for q in rungs_for(span, H)],
                    "digest": b.s.cfg.digest(), "source": source_hash()}
            np.savez(PATH / f"{n}.npz", **row, info=json.dumps(info))
    finally:
        b.close()
    for n, (disk, sky) in global_slice(t, sky=True).items():
        with np.load(PATH / f"{n}.npz") as d:
            keep = {k: d[k] for k in d.files}
        np.savez(PATH / f"{n}.npz", **{**keep, "global": disk, "sky": sky})
        print(n, "global", f"mean {float((disk @ L).mean()):.5f}", flush=True)


def orders(*names):
    b = Bench()
    try:
        for n in names:
            a, at = b.orders(film_state(b.s, n), n)
            with np.load(PATH / f"{n}.npz") as d:
                keep = {k: d[k] for k in d.files}
            np.savez(PATH / f"{n}.npz", **{**keep, "orders": a})
            print(n, "orders, later images at", at, f"mean {float((a @ L).mean()):.5f}", flush=True)
    finally:
        b.close()


def patch():
    from science01_motion import patch as place
    out = {}
    b = Bench(width=7680, patch=place("60rg"))
    try:
        t, span = film_state(b.s, "60rg"), spans("60rg")
        flat = b.flat(t) @ L
        on = flat > 1e-3 * np.percentile(flat, 99.9)
        im = {h: (b.method("reference", t, span, h) @ L)[on] / flat[on] for h in (4.0, 2.0, 1.0, 0.5)}
        sd = im[0.5].std()
        out["native"] = {str(h): float(np.sqrt(((im[h] - im[0.5]) ** 2).mean()) / sd) for h in (4.0, 2.0, 1.0)}
        print("native 60rg", out, flush=True)
    finally:
        b.close()
    (PATH / "converge-native.json").write_bytes(json.dumps(out, indent=1).encode())


def converge(*names):
    out = {}
    b = Bench()
    try:
        for n in names:
            t, span = film_state(b.s, n), spans(n)
            flat = b.flat(t) @ L
            on = flat > 1e-6 * flat.max()
            im = {h: b.method("reference", t, span, h) @ L / np.where(on, flat, 1) for h in (8.0, 4.0, 2.0, 1.0, 0.5)}
            sd = im[0.5][on].std()
            row = {str(h): {"rms_over_sd": float(np.sqrt(((im[h] - im[0.5])[on] ** 2).mean()) / sd), "p999_over_sd": float(np.percentile(np.abs(im[h] - im[0.5])[on], 99.9) / sd)} for h in (8.0, 4.0, 2.0, 1.0)}
            out[n] = row
            print(n, {k: (round(v["rms_over_sd"], 5), round(v["p999_over_sd"], 4)) for k, v in row.items()}, flush=True)
            (PATH / "converge.json").write_bytes(json.dumps(out, indent=1).encode())
    finally:
        b.close()


def direct(*names, n=40):
    """Independent subset: pixels whose four domains all sit exactly at the pixel centre's lookback."""
    out = {}
    b = Bench()
    rng = np.random.default_rng(5)
    try:
        for name in names:
            t, R = film_state(b.s, name), observer(name)
            with np.load(PATH / f"{name}.npz") as d:
                im = {m: d[m] @ L for m in METHODS}
                flat = d["flat"] @ L
            hgt, wid = flat.shape
            order, v = visible(trace(R, directions(wid, hgt)[0][::7], kmax=2, step=0.02))
            idx = np.arange(0, wid * hgt, 7)
            order = np.where(flat.ravel()[idx] > 1e-6 * flat.max(), order, -1)          # the coolest rim is black: no contrast to compare
            pick = [rng.choice(np.nonzero((order == k) & (v["rho"] > lo) & (v["rho"] < hi))[0], min(c, ((order == k) & (v["rho"] > lo) & (v["rho"] < hi)).sum()), replace=False)
                    for k, lo, hi, c in ((0, 6.5, 16, n // 2), (0, 18, 190, n // 4), (1, 6.5, 190, n // 4))]
            rows = []
            for j in np.concatenate(pick):
                y, x = divmod(int(idx[j]), wid)
                val = float((b.one(t, np.full(4, v["D"][j])) @ L)[y, x] / flat[y, x])
                rows.append({"pixel": [x, y], "order": int(order[j]) + 1, "rho": float(v["rho"][j]), "D": float(v["D"][j]), "direct": val, **{m: float(im[m][y, x] / flat[y, x]) for m in METHODS}})
            a = {m: np.array([r[m] - r["direct"] for r in rows]) for m in METHODS}
            out[name] = {"pixels": rows, "rms_difference_from_direct": {m: float(np.sqrt((q ** 2).mean())) for m, q in a.items()}, "max": {m: float(np.abs(q).max()) for m, q in a.items()}, "direct_sd": float(np.std([r["direct"] for r in rows]))}
            print(name, len(rows), "pixels; rms against direct", {m: round(q, 4) for m, q in out[name]["rms_difference_from_direct"].items()}, "max", {m: round(q, 3) for m, q in out[name]["max"].items()}, "sd", round(out[name]["direct_sd"], 3), flush=True)
            path = PATH / "direct.json"
            path.write_bytes(json.dumps({**(json.loads(path.read_text()) if path.exists() else {}), **out}, indent=1).encode())
    finally:
        b.close()


if __name__ == "__main__":
    {"images": images, "converge": converge, "direct": direct, "orders": orders, "patch": patch}[sys.argv[1]](*sys.argv[2:])
