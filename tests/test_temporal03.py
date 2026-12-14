"""TEMPORAL-01/03: the I7-DEV preset, the TEMPORAL-01/02 freeze, production integrity (file-hash re-verification, the
delivery content check, decoded-frame records, bounded retention) and the physical-time record."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from dataclasses import replace
from math import sqrt
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from cosmic_engine import production as P  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402
from test_temporal02 import tiny_plan, write_segment  # noqa: E402

FFMPEG = unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is not installed")


class Preset(unittest.TestCase):
    def test_i7_dev_is_the_accepted_configuration(self):
        dev = PRESETS["I7-DEV"]
        self.assertEqual(dev, replace(PRESETS["I6-REF"], name="I7-DEV", field_reuse="exact", boundary_total=32, boundary_flag="geometric",
                                      boundary_k=2.0))
        self.assertEqual(replace(dev, name="I6-REF").digest(), "9b36b2ea94a628da")   # the digest reported in TEMPORAL-01/02
        self.assertEqual(dev.digest(), "b07f80e5d2531d55")

    def test_earlier_presets_and_default_unchanged(self):
        rec = json.loads((ROOT / "tools/data/temporal03_freeze/temporal02.json").read_text())
        for name, digest in rec["digests"].items():
            self.assertEqual(PRESETS[name].digest(), digest, name)
        self.assertEqual(rec["digests"]["I6-REF"], "f1c79254b16d4052")
        self.assertEqual(PRESETS["I6-REF"].field_reuse, "adaptive")
        self.assertEqual(PRESETS["I6-REF"].boundary_total, 0)


class PhysicalTime(unittest.TestCase):
    def test_film_interval_starts_at_60(self):
        from cosmic_engine.infall import InfallTimeline, RadialInfall
        cfg = PRESETS["I7-DEV"]
        fall, tl = RadialInfall(cfg.fall_start), InfallTimeline(cfg.video_minutes * 60.0)
        self.assertEqual(cfg.fall_start, 60.0)
        tau = tl.proper_time_at(300.0, fall) - tl.proper_time_at(0.0, fall)
        self.assertAlmostEqual(tau, 2 / (3 * sqrt(2)) * (60 ** 1.5 - 0.75 ** 1.5), places=9)
        self.assertAlmostEqual(tau, 218.78, places=2)
        self.assertAlmostEqual(tau / 4.0, 54.70, places=2)


def frames(seed, n=12):
    rng = np.random.default_rng(seed)
    base = rng.integers(8000, 56000, (32, 64, 3)).astype(np.float64)
    return [np.clip(base + 400 * k, 0, 65535).astype(np.uint16) for k in range(n)]


@FFMPEG
class Integrity(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.pl = tiny_plan(self.dir, x265_params="log-level=error")
        for k, seg in enumerate(self.pl.segments()[:2]):
            write_segment(self.pl, seg, frames(k, seg[1] - seg[0]))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_file_hash_reverification_after_a_full_decode(self):
        seg = self.pl.segments()[0]
        self.assertEqual(P.verify_segment(self.pl, seg), (True, "verified"))       # first check: full decode, file hash recorded
        man = json.loads(self.pl.seg_path(seg, "json").read_text())
        self.assertIn("file_sha256", man)
        self.assertEqual(P.verify_segment(self.pl, seg), (True, "file unchanged since its full verification"))
        m = self.pl.seg_path(seg, "mkv")
        data = bytearray(m.read_bytes())
        data[-40] ^= 0xFF                                                           # same size, different bytes
        m.write_bytes(bytes(data))
        ok, why = P.verify_segment(self.pl, seg)                                    # falls back to a full decode
        self.assertNotEqual(why, "file unchanged since its full verification")
        self.assertEqual(P.verify_segment(self.pl, seg, deep=True)[0], ok)

    def test_delivery_is_content_checked_recorded_and_reverified(self):
        batch = self.pl.batches()[0]
        rec = P.encode_batch(self.pl, batch, log=lambda *_: None)
        self.assertTrue(rec["content"]["checked"])
        self.assertEqual(rec["content"]["frames"], 24)
        self.assertEqual(len(rec["content"]["decoded_sha256"]), 24)
        self.assertEqual(rec["content"]["problems"], [])
        self.assertEqual(P.verify_batch(self.pl, batch, deep=True), (True, "verified (decoded)"))
        out = self.pl.batch_path(batch, "mp4")
        data = bytearray(out.read_bytes())
        data[len(data) // 2] ^= 0xFF
        out.write_bytes(bytes(data))
        self.assertEqual(P.verify_batch(self.pl, batch), (False, "file differs from its record"))

    def test_wrong_content_is_not_accepted(self):
        batch = self.pl.batches()[0]
        # The second segment's master replaced by other frames whose records still describe the original: the frame
        # hashes catch it before encoding. Replacing records too (a consistent wrong master) is caught by nothing here,
        # by design: the masters are the reference. A delivery that does not match its masters is refused:
        seg = batch[1]
        strict = replace(self.pl, delivery_rms_max=0.01, delivery_p999_max=0.01)
        with self.assertRaises(P.IntegrityError):
            P.encode_batch(strict, batch, log=lambda *_: None)
        self.assertFalse(P.verify_batch(strict, batch)[0])
        self.assertFalse(strict.batch_path(batch, "mp4").exists())
        write_segment(self.pl, seg, frames(9, seg[1] - seg[0]))
        self.pl.seg_path(seg, "frames.jsonl").unlink()
        man = json.loads(self.pl.seg_path(seg, "json").read_text())
        man["hashes"][0] = "0" * 64
        P.write_json_atomic(self.pl.seg_path(seg, "json"), man)
        with self.assertRaises(P.IntegrityError):
            P.encode_batch(self.pl, batch, log=lambda *_: None)

    def test_bounded_retention_deletes_only_after_the_content_check(self):
        batch = self.pl.batches()[0]
        unchecked = replace(self.pl, retention="bounded", delivery_check=False)
        P.encode_batch(unchecked, batch, log=lambda *_: None)
        self.assertTrue(all(self.pl.seg_path(s, "mkv").exists() for s in batch))
        bounded = replace(self.pl, retention="bounded")
        P.encode_batch(bounded, batch, log=lambda *_: None)
        self.assertFalse(any(self.pl.seg_path(s, "mkv").exists() for s in batch))
        for s in batch:
            self.assertIn("master_deleted_after_batch", json.loads(self.pl.seg_path(s, "json").read_text()))
        self.assertEqual(P.verify_batch(bounded, batch, deep=True), (True, "verified (decoded)"))

    def test_provenance_records_what_rerendering_needs(self):
        rec = P.provenance(self.pl)
        for key in ("digest", "config", "shaders", "sources", "python", "numpy"):
            self.assertIn(key, rec)
        self.assertIn("black_hole.frag", rec["shaders"])
        self.assertEqual(rec["digest"], self.pl.config().digest())


class WindowLifetime(unittest.TestCase):
    """TEMPORAL-01/03: moderngl_window 3.1.1's pyglet Window.destroy() does nothing, so a test ending with it leaks the window;
    pyglet then still believes that window's context is current, and when Python's GC later finalises the window's own pyglet
    GL objects, pyglet deletes their names in whichever context is actually current (tools/temporal03_glpyglet.py). That
    deleted SKY-01's vertex buffer under its VAO and crashed the full GL suite. Windows must be closed."""

    def test_no_test_ends_a_window_with_destroy(self):
        import re
        offenders = [f.name for f in sorted((ROOT / "tests").glob("test_*.py"))
                     if re.search(r"(window|wnd)\.destroy\(\)", f.read_text(encoding="utf-8"))]
        self.assertEqual(offenders, [])

    def test_moderngl_window_destroy_is_still_a_no_op(self):
        # If a moderngl_window upgrade makes destroy() real, this record (and the reason for close()) should be revisited.
        import inspect
        from moderngl_window.context.pyglet.window import Window
        self.assertIn("pass", inspect.getsource(Window.destroy))

    @unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
    def test_closing_a_window_clears_pyglets_current_context(self):
        import moderngl_window
        from pyglet import gl
        window = moderngl_window.get_local_window_cls("pyglet")(size=(16, 16), visible=False, gl_version=(3, 3), vsync=False)
        self.assertIsNotNone(gl.current_context)
        window.close()
        self.assertIsNone(gl.current_context)


class Records(unittest.TestCase):
    def test_temporal02_freeze_recorded(self):
        rec = json.loads((ROOT / "tools/data/temporal03_freeze/temporal02.json").read_text())
        self.assertEqual(rec["I7-DEV_equivalent_digest"], "9b36b2ea94a628da")
        self.assertIn("NVIDIA GeForce RTX 3050", rec["environment"]["gl"]["GL_RENDERER"])
        self.assertGreater(len(rec["files"]), 2000)
        self.assertTrue(any(k.startswith("fullsphere/ring256-") for k in rec["files"]))
        self.assertTrue(any(k.startswith("fullsphere/before-setup-fix/") for k in rec["files"]))


if __name__ == "__main__":
    unittest.main()
