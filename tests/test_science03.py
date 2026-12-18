"""SCIENCE-01/03: the fused boundary schedule and the shared accumulation give the separate path's pixels, and only where they are supported."""
import json
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import offline as O  # noqa: E402
from science03_state import MODES, Trace, brackets, config, observe, renderer, shot  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "set COSMIC_TEST_OPENGL=1")
SAME = ("linear_rgba32f", "flag", "final", "flagged_fraction", "later_held_after_frame", "boundary_samples")


class Options(unittest.TestCase):
    def test_off_changes_no_digest_and_no_preset_uses_it(self):
        rec = json.loads((ROOT / "tools/data/science03_freeze/later.json").read_text())
        self.assertEqual(config().digest(), rec["digest_7680x3840"])
        self.assertEqual(O.PRESETS["I8-DEV"].digest(), "4a4cbab99b62a68f")
        self.assertEqual(replace(O.PRESETS["I8-DEV"], disk_delay="pivot").digest(), "c8be4a441dda27e5")
        self.assertEqual({(p.boundary_schedule, p.boundary_buffers) for p in O.PRESETS.values()}, {("separate", "separate")})

    def test_every_mode_has_its_own_digest(self):
        self.assertEqual(len({config(m).digest() for m in MODES}), 4)
        self.assertEqual({m: O.boundary_reuse_problems(config(m)) for m in MODES}, {m: [] for m in MODES})

    def test_unsupported_combinations_are_refused_before_a_window_opens(self):
        good = config("combined", 256)
        bad = dict(pivot=dict(disk_delay="pivot"), full_map=dict(disk_delay="later-full"), none=dict(disk_delay=""), range_flag=dict(boundary_flag="range"), hybrid=dict(boundary_flag="hybrid"), exact_fields=dict(boundary_field="exact"),
                   adaptive=dict(field_reuse="adaptive"), total=dict(boundary_total=24), per_frame=dict(boundary_total=0, boundary_refine=2), no_boundary=dict(boundary_total=0), uneven=dict(temporal_samples=3), flat=dict(projection="perspective"),
                   point=dict(shutter_degrees=0.0), clock=dict(clock="diagnostic"), no_journey=dict(journey=""), no_lens=dict(lens_disk="off"), misspelt=dict(boundary_schedule="fuse"), misspelt_buffer=dict(boundary_buffers="one"))
        from cosmic_engine.lens import DISK_MODES, disk_two_pass
        bad["two_pass_lens"] = dict(lens_disk=next(m for m in DISK_MODES if disk_two_pass(m)))
        for name, change in bad.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, "boundary_schedule / boundary_buffers need"):
                O.OfflineRenderer(replace(good, **change))

    def test_frames_bracket_the_events(self):
        frames, _ = brackets()
        self.assertEqual([frames[n] for n in ("first-eight", "first-sixteen", "after-5rg", "horizon", "last")], [19813, 19873, 19933, 24975, 26999])
        self.assertEqual([frames[n] for n in ("outside-60rg", "inside-60rg", "outside-30rg", "inside-30rg")], [8331, 8332, 11143, 11144])


TRIANGLE = "#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }"


class Drawn:
    """Draws something else wherever the scene triangle would be drawn."""

    def __init__(self, r, source, before):
        self.quad, self.before = r.ctx.vertex_array(r.ctx.program(vertex_shader=TRIANGLE, fragment_shader=source), []), before

    def render(self, **k):
        self.before(self.quad.program)
        self.quad.render(**k)


def masks(r):
    keep, rows = r.config, []
    for band in (-1e4, 0.5, 2.0, 1e4):                               # the mask's half-width in pixels: none, thin, the accepted one, all
        r.config = replace(keep, boundary_k=band)
        rows += [observe(r, k) for k in ((0, 14452, 19813) if band == 2.0 else (14452,))]
    r.config = keep
    return rows


def high_range(r):
    """A synthetic scene of 1e-6 to 1e9 that depends on the pixel, the sample's observer and its offset, through the real passes."""
    p, real = r.view.program, r.view.triangle

    def before(prog):
        prog["at"].value, prog["shift"].value = p["observer_radius"].value, p["pixel_offset"].value
    r.view.triangle = Drawn(r, """#version 330
uniform float at; uniform vec2 shift; out vec4 color;
void main() { vec2 p = gl_FragCoord.xy; float t = fract(sin(dot(p + shift, vec2(12.9898, 78.233)) + at * 37.7) * 43758.5453);
              color = vec4(pow(10.0, 15.0 * t - 6.0), t, 1557.0 * t, pow(10.0, 9.0 - 15.0 * t)); }""", before)
    try:
        return [observe(r, k) for k in (8332, 19813, 24975)]
    finally:
        r.view.triangle = real


def counted(r):
    """Every accumulated sample adds exactly 1 instead of weight x radiance: the accumulation is the sample count."""
    tr, seen, copy, scene = Trace(r), {}, r.copy_quad, r.view.triangle

    class Count:
        def render(self, **k):
            if 0 < r.copy["weight"].value < 1:
                r.copy["weight"].value = 1.0
            copy.render(**k)
    r.copy_quad, r.view.triangle = Count(), Drawn(r, "#version 330\nout vec4 color; void main() { color = vec4(1.0); }", lambda _: tr.scene())
    try:
        for k in (19812, 19813, 24975):
            tr.reset()
            _, raw, flag, _ = observe(r, k, keep=True)
            a, f = np.frombuffer(raw, np.float32).reshape(-1, 4)[:, 0], np.frombuffer(flag, np.uint8) > 127
            base, edge = [[s for s, _ in tr.scenes if s[0] == kind] for kind in ("base", "boundary")]
            seen[k] = {"outside": set(a[~f]), "inside": set(a[f]), "base": base, "boundary": edge, "made": {q: v for q, v in tr.counts.items() if q.endswith("made")}}
    finally:
        r.copy_quad, r.view.triangle = copy, scene
        tr.close()
    return seen


CROSSING = (8331, 8331.728, 8331.88, 8332, 8331, 8332, 8332, 8331.88, 8331)


def crossing(r):
    return [observe(r, k) for k in CROSSING]


def failures(r):
    """Stops a frame in a boundary sample's bindings, inside a field generation and in a banded scene pass; then the same frame and another."""
    rows = [observe(r, 19813), observe(r, 8332)]
    for owner, name, at in ((r.delay, "bind", 9), (r.flow.radiance, "update", 3), (r, "_bands", 5)):
        real, calls = getattr(owner, name), [0]

        def broken(*a, **k):
            calls[0] += 1
            if calls[0] == at:
                raise RuntimeError("stopped here")
            return real(*a, **k)
        setattr(owner, name, broken)
        try:
            r.render(19813 / 60, shot())
            rows.append("did not stop")
        except RuntimeError as e:
            rows.append((str(e), r.scene is getattr(r, "full_scene", r.scene)))
        finally:
            setattr(owner, name, real)
        rows += [observe(r, 19813), observe(r, 8332)]
    return rows


def targets(r):
    meta = r.render(19812 / 60, shot())[1]
    return hasattr(r, "refined"), hasattr(r, "composite_tex"), meta.get("boundary")


@GL
class Renderer(unittest.TestCase):
    SMALL = dict(field_size=1024, disk_domain_sizes="1024,1024,1024", disk_domain_crop="")      # the same path with quick fields

    @classmethod
    def setUpClass(cls):
        cls.out = {}
        for m in MODES:                                              # one renderer at a time, each living through every situation
            r = renderer(config(m, 256, **cls.SMALL), fixture=True)
            try:
                cls.out[m] = {f.__name__: f(r) for f in (masks, high_range, counted, crossing, targets, *((failures,) if m != "separate" else ()))}
            finally:
                r.close()
        r = renderer(config("combined", 256, **cls.SMALL), fixture=True)            # a restarted renderer, the frames in reverse
        try:
            cls.reversed = [observe(r, k) for k in CROSSING[::-1]][::-1]
        finally:
            r.close()

    def same(self, name, keys=SAME):
        for m in MODES:
            for a, b in zip(self.out["separate"][name], self.out[m][name], strict=True):
                self.assertEqual({k: a[k] for k in keys}, {k: b[k] for k in keys}, m)

    def test_masks_empty_full_thin_and_moving(self):
        self.same("masks")
        rows = self.out["separate"]["masks"]
        share = [q["flagged_fraction"] for q in rows]
        self.assertEqual((share[0], share[-1]), (0.0, 1.0))
        self.assertTrue(all(0 < s < 1 for s in share[1:-1]))
        self.assertEqual(len({q["flag"] for q in rows[2:5]}), 3)

    def test_high_dynamic_range_samples_are_added_in_the_same_order(self):
        self.same("high_range", ("linear_rgba32f", "flag"))

    def test_samples_per_pixel_and_the_boundary_samples_parents(self):
        for m in MODES:
            for k, n in ((19812, 4), (19813, 8), (24975, 16)):
                got, want = self.out[m]["counted"][k], self.out["separate"]["counted"][k]
                self.assertEqual((got["outside"], got["inside"]), ({4.0 * n}, {128.0}), m)
                self.assertEqual([s[1] for s in got["boundary"]], [s[1] for s in got["base"] for _ in range(32 // n)], m)      # parents, in order
                self.assertEqual((got["base"], got["boundary"]), (want["base"], want["boundary"]), m)      # every observer, offset and residual slice
                twice = 1 if m in ("schedule", "combined") else 2
                self.assertEqual([got["made"][q] for q in ("compact copy made", "field D0 made", "map D3 made")], [twice * n, 2 * twice * n, twice * n], m)

    def test_crossing_60_in_either_order_repeats_and_restarts(self):
        self.same("crossing")
        rows = self.out["combined"]["crossing"]
        self.assertEqual([a["linear_rgba32f"] for a in self.reversed], [a["linear_rgba32f"] for a in rows])
        for k in (8331, 8332, 8331.88):
            self.assertEqual(len({a["linear_rgba32f"] for a, q in zip(rows, CROSSING) if q == k}), 1)

    def test_a_failed_frame_leaves_nothing_behind(self):
        for m in ("schedule", "buffer", "combined"):
            rows = self.out[m]["failures"]
            for i in (2, 5, 8):
                self.assertEqual(rows[i], ("stopped here", True), m)
                self.assertEqual(rows[i + 1:i + 3], rows[:2], m)

    def test_shared_modes_never_make_the_old_targets(self):
        for m, v in {"separate": (True, True, None), "schedule": (True, True, {"schedule": "fused", "buffers": "separate", "accumulations": 2}), "buffer": (False, False, {"schedule": "separate", "buffers": "shared", "accumulations": 1}),
                     "combined": (False, False, {"schedule": "fused", "buffers": "shared", "accumulations": 1})}.items():
            self.assertEqual(self.out[m]["targets"], v)


if __name__ == "__main__":
    unittest.main()
