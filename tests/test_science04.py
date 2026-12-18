"""SCIENCE-01/04 checkpoint 1: the review's findings on SCIENCE-01/03.

Resume: a finished output is reused only when its whole identity and its bytes match (CPU, with a stand-in renderer and a stand-in encoder).
Preflight: the fused schedule and the shared accumulation are refused outside the tested scope, before a window opens (CPU).
Setup: a refinement setup that fails part-way on a fresh renderer leaves nothing behind, and a retry gives the control's pixels (GL)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import media  # noqa: E402
from cosmic_engine import offline as O  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "set COSMIC_TEST_OPENGL=1")
SHOT = O.Shot("journey", 0.0, 450.0)


class Stand:
    """Renders a small 16-bit picture that depends on the time and the shot; counts its draws."""

    def __init__(self, name="stand-in renderer", fail_at=None):
        self.renderer, self.size, self.draws, self.fail_at = name, (8, 4), [], fail_at

    def render(self, t, shot):
        if self.fail_at is not None and round(t * 60) == self.fail_at:
            raise RuntimeError("stopped")
        self.draws.append(round(t * 60))
        rgb = np.full((4, 8, 3), int(t * 6000 + shot.yaw * 7) % 65536, np.uint16)
        return rgb, {"film_seconds": t, "renderer": self.renderer, "timing": {}}


class Fake:
    """media.Encoder without FFmpeg: the frames' bytes, written beside the target and renamed on close."""

    def __init__(self, out, size, fps, codec, scale, spherical, transfer):
        self.out, self.target, self.data = Path(out), media._partial(out), b""

    def write(self, rgb):
        self.data += np.ascontiguousarray(rgb).tobytes()
        self.target.write_bytes(self.data)
        return 0.0

    def close(self):
        self.target.replace(self.out)
        return {"bytes": len(self.data)}

    def abort(self):
        self.target.unlink(missing_ok=True)


def config():
    return replace(O.PRESETS["I8-DEV"], width=8, height=4, output_bits=10)


class Resume(unittest.TestCase):
    def run_png(self, out, frames=range(1, 4), shot=SHOT, cfg=None, renderer=None):
        r = renderer or Stand()
        got = O.render_segment(cfg or config(), shot, frames, out, renderer=r)
        return got["rendered"], got["skipped"], r.draws

    def test_png_reuse_needs_the_whole_identity_and_the_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.assertEqual(self.run_png(out), (3, 0, [1, 2, 3]))
            before = (out / "config.json").read_bytes()
            self.assertEqual(self.run_png(out), (0, 3, []), "valid warm reuse")
            self.assertEqual((out / "config.json").read_bytes(), before, "nothing rewritten when everything is reused")
            self.assertEqual(self.run_png(out, shot=replace(SHOT, yaw=15.0)), (3, 0, [1, 2, 3]), "camera changed: the review's case")
            self.assertEqual(self.run_png(out), (3, 0, [1, 2, 3]), "and back")
            (out / "frame_000002.png").write_bytes(b"")
            self.assertEqual(self.run_png(out), (1, 2, [2]), "empty PNG: the review's case")
            (out / "frame_000002.png").write_bytes((out / "frame_000003.png").read_bytes())
            self.assertEqual(self.run_png(out), (1, 2, [2]), "a valid PNG of another frame")
            png = (out / "frame_000001.png").read_bytes()
            (out / "frame_000001.png").write_bytes(png[:-20])
            self.assertEqual(self.run_png(out), (1, 2, [1]), "truncated")
            (out / "frame_000003.json").write_text('{"digest": ', encoding="utf-8")
            self.assertEqual(self.run_png(out), (1, 2, [3]), "sidecar cut short")
            self.assertEqual(self.run_png(out, cfg=replace(config(), exposure=-1.0)), (3, 0, [1, 2, 3]), "settings changed")
            self.assertEqual(self.run_png(out), (3, 0, [1, 2, 3]))
            self.assertEqual(self.run_png(out, renderer=Stand("another card")), (3, 0, [1, 2, 3]), "renderer changed")
            self.assertEqual(self.run_png(out), (3, 0, [1, 2, 3]))
            real = O._ENGINE_SHA256.get("value")
            O._ENGINE_SHA256["value"] = "0" * 64
            try:
                self.assertEqual(self.run_png(out), (3, 0, [1, 2, 3]), "engine sources changed")
            finally:
                O._ENGINE_SHA256["value"] = real
            self.assertEqual(self.run_png(out), (3, 0, [1, 2, 3]))
            self.assertEqual(self.run_png(out, frames=range(1, 4, 2)), (0, 2, []), "a requested subset of finished frames")
            self.assertFalse(list(out.glob("*.partial")))

    def test_an_interrupted_run_resumes_in_a_fresh_process(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            with self.assertRaises(RuntimeError):
                self.run_png(out, frames=range(1, 5), renderer=Stand(fail_at=3))
            self.assertEqual(sorted(p.name for p in out.glob("frame_*.json")), ["frame_000001.json", "frame_000002.json"])
            code = ("import sys, json; sys.path[:0] = [sys.argv[1], sys.argv[1] + '/tests']; import test_science04 as T;"
                    "from cosmic_engine import offline as O; r = T.Stand(); g = O.render_segment(T.config(), T.SHOT, range(1, 5), __import__('pathlib').Path(sys.argv[2]), renderer=r);"
                    "print(json.dumps([g['rendered'], g['skipped'], r.draws]))")
            got = subprocess.run([sys.executable, "-c", code, str(ROOT), str(out)], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]
            self.assertEqual(json.loads(got), [2, 2, [3, 4]])

    def stream(self, out, frames=range(1, 4), shot=SHOT, codec="hevc-master", stills=(), renderer=None, require=None):
        r = renderer or Stand()
        real = media.Encoder
        media.Encoder = Fake
        try:
            got = O.render_segment(config(), shot, frames, out, require_renderer=require, renderer=r, encode=codec, stills=stills)
        finally:
            media.Encoder = real
        return got["rendered"], got["skipped"], r.draws

    def test_stream_reuse_needs_the_whole_identity_and_the_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.assertEqual(self.stream(out), (3, 0, [1, 2, 3]))
            self.assertEqual(self.stream(out), (0, 3, []), "valid warm reuse")
            self.assertEqual(self.stream(out, shot=replace(SHOT, yaw=15.0)), (3, 0, [1, 2, 3]), "camera changed")
            (out / "hevc-master.mp4").write_bytes(b"")
            self.assertEqual(self.stream(out, shot=replace(SHOT, yaw=15.0)), (3, 0, [1, 2, 3]), "empty MP4: the review's case")
            self.assertEqual(self.stream(out, frames=range(1, 4, 2)), (2, 0, [1, 3]), "same start and stop, another step")
            self.assertEqual(self.stream(out, frames=range(1, 4, 2)), (0, 2, []))
            self.assertEqual(self.stream(out, frames=range(1, 4, 2), stills=(3,)), (2, 0, [1, 3]), "a still requested")
            self.assertEqual(self.stream(out, frames=range(1, 4, 2), stills=(3,)), (0, 2, []))
            (out / "frame_000003.png").write_bytes(b"")
            self.assertEqual(self.stream(out, frames=range(1, 4, 2), stills=(3,)), (2, 0, [1, 3]), "still damaged")
            self.assertEqual(self.stream(out, frames=range(1, 4, 2), stills=(3,), renderer=Stand("another card")), (2, 0, [1, 3]), "renderer changed")
            self.assertEqual(self.stream(out, frames=range(1, 4, 2), stills=(3,), codec="hevc-master,h264-preview@4x2"), (2, 0, [1, 3]), "another output")
            self.assertFalse(list(out.glob("*.partial*")))


class Preflight(unittest.TestCase):
    def scope(self, width=256, **change):
        return replace(O.PRESETS["I8-DEV"], **{"width": width, "height": width // 2, "disk_delay": "later", "boundary_schedule": "fused", "boundary_buffers": "shared", **change})

    def test_the_tested_scope_passes_at_any_size(self):
        for w in (256, 2048, 7680):
            self.assertEqual(O.boundary_reuse_problems(self.scope(w)), [])
        self.assertEqual(O.boundary_reuse_problems(self.scope(name="study")), [])

    def test_each_untested_change_is_refused_alone(self):
        from cosmic_engine.lens import DISK_MODES, disk_two_pass
        cases = {"unknown journey": dict(journey="test/unrecognised"), "2 / 32 sampling": dict(temporal_samples=2, strong_samples=32),
                 "8 main samples throughout": dict(temporal_samples=8), "O563 uncropped": dict(disk_domain_crop="", disk_extent=563.0, disk_outer_smooth="400,486", disk_outer_ramp=100.0),
                 "crop removed": dict(disk_domain_crop=""), "extent": dict(disk_extent=400.0), "pivot delay": dict(disk_delay="pivot"), "no delay": dict(disk_delay=""),
                 "two-pass lens": dict(lens_disk=next(m for m in DISK_MODES if disk_two_pass(m))), "unknown schedule": dict(boundary_schedule="fuse"),
                 "unknown buffers": dict(boundary_buffers="one"), "another exposure": dict(exposure=-1.0), "another seed": dict(star_seed=7)}
        for name, change in cases.items():
            with self.subTest(name):
                self.assertTrue(O.boundary_reuse_problems(self.scope(**change)), name)
                with self.assertRaisesRegex(ValueError, "boundary_schedule / boundary_buffers need"):
                    O.OfflineRenderer(self.scope(**change))           # refused before a window opens

    def test_fixtures_may_change_texture_sizes_only(self):
        small = dict(field_size=1024, disk_domain_sizes="1024,1024,1024", disk_domain_crop="")
        self.assertTrue(O.boundary_reuse_problems(self.scope(**small)))
        self.assertEqual(O.boundary_reuse_problems(self.scope(**small), fixture=True), [])
        self.assertTrue(O.boundary_reuse_problems(self.scope(**small, disk_extent=563.0), fixture=True))
        self.assertTrue(O.boundary_reuse_problems(self.scope(**small, temporal_samples=2, strong_samples=32), fixture=True))

    def test_defaults_and_digests_are_unchanged(self):
        self.assertEqual(O.PRESETS["I8-DEV"].digest(), "4a4cbab99b62a68f")
        self.assertEqual(self.scope(7680).digest(), "65a8995d90f64873")


class Broken:
    """The renderer's GL context, failing at the n-th call of one method."""

    def __init__(self, ctx, method, at, when=lambda *a, **k: True):
        object.__setattr__(self, "_ctx", ctx)
        object.__setattr__(self, "_plan", (method, at, when, [0]))

    def __getattr__(self, name):
        real = getattr(self._ctx, name)
        method, at, when, calls = self._plan
        if name != method:
            return real

        def call(*a, **k):
            if when(*a, **k):
                calls[0] += 1
                if calls[0] == at:
                    raise RuntimeError(f"synthetic failure in {method}")
            return real(*a, **k)
        return call

    def __setattr__(self, name, value):
        setattr(self._ctx, name, value)


@GL
class Setup(unittest.TestCase):
    SMALL = dict(field_size=1024, disk_domain_sizes="1024,1024,1024", disk_domain_crop="")
    CASES = {"after sample_fbo, at the depth mask": ("depth_texture", 1, lambda *a, **k: True),
             "at the shared framebuffer": ("framebuffer", 2, lambda *a, **k: k.get("depth_attachment") is not None),
             "after the shared framebuffer, at the first program": ("program", 1, lambda *a, **k: True)}

    @classmethod
    def setUpClass(cls):
        from science03_state import observe
        cfg = replace(O.PRESETS["I8-DEV"], width=256, height=128, disk_delay="later", boundary_schedule="fused", boundary_buffers="shared", **cls.SMALL)
        r = O.OfflineRenderer(cfg, "RTX 3050", fixture=True)                   # the control: a fresh renderer, never broken
        try:
            cls.control = [observe(r, k) for k in (19813, 8332)]
        finally:
            r.close()
        cls.out = {}
        for name, (method, at, when) in cls.CASES.items():
            r = O.OfflineRenderer(cfg, "RTX 3050", fixture=True)
            real = r.ctx
            try:
                r.ctx = Broken(real, method, at, when)
                try:
                    r.render(19813 / 60, SHOT)
                    error = None
                except RuntimeError as e:
                    error = str(e)
                finally:
                    r.ctx = real
                left = [n for n in O.OfflineRenderer.REFINE_OBJECTS if n in r.__dict__]
                state = (error, left, getattr(r, "_refine_ready", False), r.scene is r.full_scene)
                again = [observe(r, k) for k in (19813, 8332)]
            finally:
                r.close()
            cls.out[name] = (state, again)

    def test_failure_leaves_nothing_and_keeps_its_error(self):
        for name, (method, _, _) in self.CASES.items():
            with self.subTest(name):
                error, left, ready, unmasked = self.out[name][0]
                self.assertEqual(error, f"synthetic failure in {method}")
                self.assertEqual((left, ready, unmasked), ([], False, True))

    def test_a_retry_gives_the_controls_pixels(self):
        keys = ("linear_rgba32f", "flag", "final")
        for name in self.CASES:
            with self.subTest(name):
                self.assertEqual([{k: x[k] for k in keys} for x in self.out[name][1]], [{k: x[k] for k in keys} for x in self.control])


if __name__ == "__main__":
    unittest.main()
