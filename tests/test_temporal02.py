"""TEMPORAL-01/02: the production workflow (layout, safeguards, integrity, delivery settings), the boundary refinement and
the offline renderer's resource lifetime."""
import hashlib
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
sys.path.insert(0, str(ROOT))
from cosmic_engine import production as P  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


def tiny_plan(out, **kw):
    return replace(P.Plan("I6-REF", 100, 130, str(out), ("width=64", "height=32"), segment_frames=12, batch_segments=2, reserve_gib=0.0,
                          pagefile_gib=0.0), **kw)


def write_segment(plan, seg, frames):
    """A master, frame log and manifest written as render_segment writes them (without rendering)."""
    master = plan.seg_path(seg, "mkv")
    master.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-s", "64x32", "-framerate", "60", "-i", "-",
                          "-c:v", "ffv1", "-level", "3", "-g", "1", "-f", "matroska", str(master)], stdin=subprocess.PIPE)
    hashes = []
    with open(plan.seg_path(seg, "frames.jsonl"), "w", encoding="utf-8") as log:
        for k, f in enumerate(frames):
            pl = P.planes(f)
            p.stdin.write(pl.tobytes())
            h = hashlib.sha256(pl.tobytes()).hexdigest()
            hashes.append(h)
            log.write(json.dumps({"index": seg[0] + k, "t": (seg[0] + k) / 60, "sha256": h, "samples": 4}) + "\n")
    p.stdin.close()
    p.wait()
    P.write_json_atomic(plan.seg_path(seg, "json"), {"digest": plan.config().digest(), "frames": list(seg), "hashes": hashes,
                                                      "times": [(seg[0] + k) / 60 for k in range(len(frames))]})


class Layout(unittest.TestCase):
    def test_segments_and_batches_cover_the_range_once(self):
        pl = tiny_plan("x")
        segs = pl.segments()
        self.assertEqual(segs[0][0], 100)
        self.assertEqual(segs[-1][1], 130)
        self.assertTrue(all(a[1] == b[0] for a, b in zip(segs, segs[1:])))
        self.assertEqual(sum(len(b) for b in pl.batches()), len(segs))

    def test_space_guard(self):
        pl = tiny_plan(tempfile.gettempdir(), reserve_gib=1e9)
        with self.assertRaises(P.StorageError):
            P.require_space(pl, 1.0, "test")

    def test_delivery_settings(self):
        pl = tiny_plan("x", gop_frames=120)
        args = " ".join(P.x265_args(pl))
        for token in ("chromaloc=0", "keyint=120", "min-keyint=120", "no-open-gop=1", "scenecut=0", "yuv420p10le", "main10"):
            self.assertIn(token, args)
        self.assertIn("out_chroma_loc=left", P.delivery_filter(pl.config()))


class Integrity(unittest.TestCase):
    def test_manifest_rebuilt_and_truncation_detected(self):
        rng = np.random.default_rng(1)
        frames = [rng.integers(0, 65536, (32, 64, 3)).astype(np.uint16) for _ in range(12)]
        with tempfile.TemporaryDirectory() as d:
            pl = tiny_plan(d)
            seg = pl.segments()[0]
            write_segment(pl, seg, frames)
            self.assertEqual(P.verify_segment(pl, seg, deep=True), (True, "verified"))
            pl.seg_path(seg, "json").write_text("{broken", encoding="utf-8")
            ok, why = P.verify_segment(pl, seg)
            self.assertTrue(ok, why)
            self.assertIn("rebuilt", why)
            m = pl.seg_path(seg, "mkv")
            m.write_bytes(m.read_bytes()[: m.stat().st_size // 2])
            self.assertFalse(P.verify_segment(pl, seg, deep=True)[0])

    def test_other_configuration_is_not_accepted(self):
        rng = np.random.default_rng(2)
        frames = [rng.integers(0, 65536, (32, 64, 3)).astype(np.uint16) for _ in range(12)]
        with tempfile.TemporaryDirectory() as d:
            pl = tiny_plan(d)
            seg = pl.segments()[0]
            write_segment(pl, seg, frames)
            other = replace(pl, overrides=pl.overrides + ("cinema_exposure=0.1",))
            ok, why = P.verify_segment(other, seg)
            self.assertFalse(ok)
            self.assertIn("digest", why)


@GL
class Refinement(unittest.TestCase):
    def test_geometric_refinement_changes_only_a_thin_band(self):
        from cosmic_engine import offline as O
        shot = O.Shot("film", 0.0, O.FILM_SECONDS)
        out = {}
        for tag, kw in (("base", {}), ("refine", {"boundary_refine": 2})):
            cfg = replace(O.PRESETS["I6-REF"], width=256, height=128, temporal_samples=4, strong_samples=4, field_reuse="exact", **kw)
            r = O.OfflineRenderer(cfg)
            try:
                r.render(13682 / 60.0, shot)
                out[tag] = r.scene_linear(0, None)
                if kw:
                    out["flag"] = (np.frombuffer(r.flag_tex.read(), np.uint8).reshape(128, 256) > 127)[::-1]
            finally:
                r.close()
        flag = out["flag"]
        self.assertTrue(0.0 < flag.mean() < 0.2)
        np.testing.assert_array_equal(out["base"][~flag], out["refine"][~flag])

    def test_boundary_total_sets_the_refinement_per_frame(self):
        # boundary_total fixes the boundary's sample count whatever the frame's base count: m = total // n.
        from cosmic_engine import offline as O
        shot = O.Shot("film", 0.0, O.FILM_SECONDS)
        for n, expected in ((4, 8), (16, 2)):
            cfg = replace(O.PRESETS["I6-REF"], width=256, height=128, temporal_samples=n, strong_samples=n, field_reuse="exact", boundary_total=32)
            r = O.OfflineRenderer(cfg)
            try:
                _, meta = r.render(13682 / 60.0, shot)
            finally:
                r.close()
            self.assertEqual(meta["timing"]["refine_samples"], n * expected)

    def test_hybrid_first_frame_display_matches_outside_the_flag(self):
        # Allocated inside the first frame's base loop, the refinement targets once changed a quarter of that frame's display
        # output (bright disk ~1 code darker) although the scene was unchanged; later frames were unaffected.
        from cosmic_engine import offline as O
        shot = O.Shot("film", 0.0, O.FILM_SECONDS)
        out = {}
        for tag, kw in (("base", {}), ("hybrid", dict(boundary_refine=2, boundary_flag="hybrid", boundary_tau=0.05, boundary_bright=10.0))):
            cfg = replace(O.PRESETS["I6-REF"], width=1024, height=512, temporal_samples=4, strong_samples=4, field_reuse="exact", **kw)
            r = O.OfflineRenderer(cfg)
            try:
                out[tag], _ = r.render(10885 / 60.0, shot)
                if kw:
                    out["flag"] = (np.frombuffer(r.flag_tex.read(), np.uint8).reshape(512, 1024) > 127)[::-1]
            finally:
                r.close()
        un = ~out["flag"]
        diff = np.abs(out["hybrid"].astype(np.int64) - out["base"].astype(np.int64)).max(-1)[un] * 1023.0 / 65535.0
        self.assertLess((diff > 0).mean(), 0.01)
        self.assertLess(diff.max(), 1.0)


@GL
class Lifetime(unittest.TestCase):
    def test_repeated_renderers_release_vram(self):
        import shutil
        if shutil.which("nvidia-smi") is None:
            self.skipTest("nvidia-smi not available")
        from cosmic_engine import offline as O
        def vram():
            return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])
        cfg = replace(O.PRESETS["I6-REF"], width=256, height=128)
        O.OfflineRenderer(cfg).close()
        start = vram()
        for _ in range(3):
            O.OfflineRenderer(cfg).close()
        self.assertLess(vram() - start, 100)


class Records(unittest.TestCase):
    def test_temporal01_freeze_recorded(self):
        rec = json.loads((ROOT / "tools/data/temporal02_freeze/temporal01.json").read_text())
        self.assertEqual(rec["schedule"]["samples_counts"], {"4": 12936, "8": 60, "16": 5004})
        self.assertEqual(rec["schedule"]["digest_I6_REF"], "f1c79254b16d4052")
        self.assertEqual(len(rec["masters"]), 4)


if __name__ == "__main__":
    unittest.main()
