"""SCIENCE-01/05 engineering checkpoint: the review's remaining resume edge cases (CPU, stand-in renderer and encoders, temporary folders).

1. A supplied renderer is tested identically before warm reuse and before cold work, on both paths: its whole configuration and any required
   renderer. Without a live renderer the stream path's warm check needs a recorded renderer that satisfies the requirement.
2. Malformed records are misses, never errors; empty outputs fail before their metadata is published, and are never reused; hashing is
   incremental.
3. Encoder construction and closing are exception safe: the primary error survives, earlier encoders are aborted, an owned renderer is closed,
   and a rerun recovers."""
import hashlib
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from cosmic_engine import media  # noqa: E402
from cosmic_engine import offline as O  # noqa: E402
from test_science04 import SHOT, Fake, Stand, config  # noqa: E402


class Configured(Stand):
    """A stand-in renderer that carries a configuration, as OfflineRenderer does, and records its closing."""

    def __init__(self, cfg, name="stand-in renderer", **kw):
        super().__init__(name, **kw)
        self.config, self.closed = cfg, False

    def close(self):
        self.closed = True


class Empty(Fake):
    """Reports success but leaves an empty file (the review's double)."""

    def write(self, rgb):
        self.target.write_bytes(b"")
        return 0.0


def encoders(*kinds):
    """media.Encoder replaced by one class per construction, in order."""
    made = []

    def factory(*a):
        enc = kinds[len(made)](*a)
        made.append(enc)
        return enc
    return factory, made


class Stream:
    def __init__(self, factory):
        self.factory = factory

    def __enter__(self):
        self.real, media.Encoder = media.Encoder, self.factory

    def __exit__(self, *exc):
        media.Encoder = self.real


def stream(out, renderer, frames=range(1, 4), codec="hevc-master", require=None, encoder=Fake, stills=()):
    with Stream(encoder):
        got = O.render_segment(config(), SHOT, frames, out, require_renderer=require, renderer=renderer, encode=codec, stills=stills)
    return got["rendered"], got["skipped"]


class Renderer(unittest.TestCase):
    def test_a_supplied_renderer_with_another_configuration_is_refused_warm_and_cold(self):
        other = replace(config(), exposure=-1.0)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.assertEqual(stream(out, Configured(config())), (3, 0))
            wrong = Configured(other)                      # same name, another configuration: the review's warm case skipped 3 frames
            with self.assertRaises(ValueError):
                stream(out, wrong)
            self.assertEqual(wrong.draws, [])
            with self.assertRaises(ValueError):
                O.render_segment(config(), SHOT, range(1, 4), out / "png", renderer=Configured(other))
            self.assertFalse((out / "png").exists(), "refused before anything is written")
            self.assertEqual(stream(out, Configured(config())), (0, 3), "valid documented reuse still works")

    def test_a_required_renderer_is_enforced_on_a_supplied_one(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.assertEqual(stream(out, Configured(config(), "device A")), (3, 0))
            for path in ("stream", "png"):
                with self.assertRaises(RuntimeError, msg=path):
                    if path == "stream":
                        stream(out, Configured(config(), "device A"), require="device B")
                    else:
                        O.render_segment(config(), SHOT, range(1, 4), out / "png", require_renderer="device B", renderer=Configured(config(), "device A"))
            with self.assertRaises(RuntimeError):
                stream(out / "cold", Configured(config(), "device A"), require="device B")
            self.assertEqual(stream(out, Configured(config(), "device A"), require="device A"), (0, 3))

    def test_warm_policy_without_a_live_renderer(self):
        class Opened(Exception):
            pass

        def refuse(*a, **k):
            raise Opened()
        real = O.OfflineRenderer
        O.OfflineRenderer = refuse
        try:
            with tempfile.TemporaryDirectory() as d:
                out = Path(d)
                self.assertEqual(stream(out, Configured(config(), "NVIDIA GeForce RTX 3050")), (3, 0))
                self.assertEqual(stream(out, None, require="RTX 3050"), (0, 3), "recorded renderer satisfies the requirement: reused")
                self.assertEqual(stream(out, None), (0, 3), "no requirement: reused")
                with self.assertRaises(Opened):
                    stream(out, None, require="device B")   # not satisfied: goes cold, where the live renderer is tested again
                rec = json.loads((out / "segment.json").read_text())
                rec["renderer"] = None
                (out / "segment.json").write_text(json.dumps(rec))
                with self.assertRaises(Opened):
                    stream(out, None)                       # no recorded renderer: never reused
        finally:
            O.OfflineRenderer = real


class Records(unittest.TestCase):
    def test_malformed_records_are_misses(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            r = Configured(config())
            self.assertEqual(O.render_segment(config(), SHOT, range(1, 3), out, renderer=r)["rendered"], 2)
            (out / "frame_000001.json").write_text("[]")
            meta = json.loads((out / "frame_000002.json").read_text())
            for bad in (123, [], {"bytes": "12", "sha256": meta["output"]["sha256"]}, {"bytes": meta["output"]["bytes"], "sha256": 5}):
                meta["output"] = bad
                (out / "frame_000002.json").write_text(json.dumps(meta))
                r = Configured(config())
                got = O.render_segment(config(), SHOT, range(1, 3), out, renderer=r)
                self.assertEqual(r.draws, [1, 2] if bad == 123 else [2], bad)
                meta = json.loads((out / "frame_000002.json").read_text())
            s = out / "s"
            self.assertEqual(stream(s, Configured(config())), (3, 0))
            rec = json.loads((s / "segment.json").read_text())
            for files in (123, [], {"hevc-master.mp4": 7}, {"hevc-master.mp4": None}):
                (s / "segment.json").write_text(json.dumps(dict(rec, files=files)))
                self.assertEqual(stream(s, Configured(config())), (3, 0), files)
                rec = json.loads((s / "segment.json").read_text())
            (s / "segment.json").write_text("[]")
            self.assertEqual(stream(s, Configured(config())), (3, 0))
            del got

    def test_a_record_of_empty_bytes_is_never_reused(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.mp4"
            f.write_bytes(b"")
            rec = {"file": f.name, "bytes": 0, "sha256": hashlib.sha256(b"").hexdigest()}
            self.assertFalse(O._same_file(f, rec))
            f.write_bytes(b"abc")
            self.assertTrue(O._same_file(f, O._file_record(f)))

    def test_empty_outputs_fail_before_their_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            with self.assertRaisesRegex(RuntimeError, "empty"):
                stream(out, Configured(config()), encoder=Empty)
            self.assertFalse((out / "segment.json").exists())
            real = media.write_png
            media.write_png = lambda path, rgb, level=1: Path(path).write_bytes(b"")
            try:
                with self.assertRaisesRegex(RuntimeError, "empty"):
                    O.render_segment(config(), SHOT, range(1, 3), out / "png", renderer=Configured(config()))
            finally:
                media.write_png = real
            self.assertFalse(list((out / "png").glob("frame_*.json")), "no sidecar names an empty frame")
            r = Configured(config())
            self.assertEqual(O.render_segment(config(), SHOT, range(1, 3), out / "png", renderer=r)["rendered"], 2, "recovers")

    def test_hashing_is_incremental_and_exact(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "big.bin"
            data = np.random.default_rng(5).integers(0, 256, (1 << 23) + 12345, np.uint8).tobytes()
            f.write_bytes(data)
            self.assertEqual(O._file_record(f), {"file": "big.bin", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})


class Encoders(unittest.TestCase):
    def test_a_failed_second_encoder_aborts_the_first_and_closes_the_renderer(self):
        class Broken(Fake):
            def __init__(self, *a):
                raise OSError("encoder two")
        factory, made = encoders(Fake, Broken)
        r = Configured(config())
        real = O.OfflineRenderer
        O.OfflineRenderer = lambda cfg, req=None: r
        try:
            with tempfile.TemporaryDirectory() as d:
                out = Path(d)
                (out / media._partial(out / "hevc-master.mp4").name).write_bytes(b"x")
                with self.assertRaisesRegex(OSError, "encoder two"):
                    stream(out, None, codec="hevc-master,h264-preview@4x2", encoder=factory)
                self.assertTrue(r.closed, "the owned renderer is closed")
                self.assertEqual(len(made), 1)
                self.assertFalse(made[0].target.exists(), "encoder one aborted")
                self.assertFalse((out / "segment.json").exists())
        finally:
            O.OfflineRenderer = real

    def test_a_failed_second_close_keeps_its_error_and_a_rerun_recovers(self):
        class Fails(Fake):
            def close(self):
                raise RuntimeError("close two")

        class AbortFails(Fake):
            def abort(self):
                raise OSError("abort failed too")
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.assertEqual(stream(out, Configured(config()), codec="hevc-master,h264-preview@4x2"), (3, 0))
            good = {p.name: O._file_record(p) for p in out.glob("*.mp4")}
            factory, made = encoders(AbortFails, Fails)
            with self.assertRaisesRegex(RuntimeError, "close two"):
                stream(out, Configured(config()), frames=range(1, 3), codec="hevc-master,h264-preview@4x2", encoder=factory)
            self.assertFalse((out / "segment.json").exists(), "the old record went first; no new record")
            self.assertFalse(made[1].target.exists(), "partial output of encoder two removed")
            self.assertTrue((out / "hevc-master.mp4").exists(), "encoder one's renamed output stays; never reused without a record")
            self.assertNotEqual(O._file_record(out / "hevc-master.mp4"), good["hevc-master.mp4"])
            self.assertEqual(stream(out, Configured(config()), codec="hevc-master,h264-preview@4x2"), (3, 0), "rerun renders afresh")
            self.assertEqual({p.name: O._file_record(p) for p in out.glob("*.mp4")}, good, "and gives the same bytes")
            self.assertFalse(list(out.glob("*.partial*")))

    def test_a_failing_abort_never_hides_the_primary_error(self):
        class AbortFails(Fake):
            def abort(self):
                raise OSError("abort")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError, "stopped"):
                stream(Path(d), Configured(config(), fail_at=2), encoder=encoders(AbortFails)[0])


if __name__ == "__main__":
    unittest.main()


class Reference(unittest.TestCase):
    """The float64 surface reference (tools/science05_surface.py): conventions and the review's interior numbers, on a few rays (CPU)."""

    def test_conventions_on_a_few_rays(self):
        import math
        import science05_surface as SF
        rng = np.random.default_rng(3)
        d = rng.normal(size=(1500, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        for R in (30.0, 3.0, 1.25):
            alpha, E, L, u0, w0, e2 = SF.launch(R, d)
            ok = E > 0
            pu = (E + L * w0 * math.sqrt(2 / R)) / (1 - 2 / R)            # -p.u of the falling observer: the unit frequency
            self.assertLess(np.abs(pu[ok] - 1).max(), 1e-8)
            tr = SF.trace(R, d, [("C200", 0.0), ("C200", 4.0)])
            thin, slab = SF.emission(R, tr, 0), SF.emission(R, tr, 1)
            f = thin["face"]
            vh = np.cross(SF.NORMAL, thin["x"])
            vh /= np.linalg.norm(vh, axis=1, keepdims=True)
            v = 1 / np.sqrt(thin["r"] - 2)
            g_shader = 1 / ((1 / np.sqrt(1 - v * v)) * (tr["E"] / np.sqrt(1 - 2 / thin["r"]) + v * tr["L"] / thin["r"] * np.einsum("ij,ij->i", thin["t"], vh)))
            self.assertLess(np.nanmax(np.abs(thin["g"] - g_shader)[f] / thin["g"][f]), 1e-12)
            m = slab["mu"][slab["face"]]
            self.assertTrue(((m > 0) & (m <= 1 + 1e-12)).all(), R)
            self.assertGreater(np.nanmin(slab["timelike"][slab["face"]]), 0)
            self.assertTrue((tr["crossings"][1, 0][tr["entries"][1] > 0] >= 1).all())

    def test_interior_boundaries(self):
        import math
        import science05_surface as SF
        R = 0.75
        self.assertAlmostEqual(math.degrees(math.acos(-1 / math.sqrt(2 / R))), 127.761, places=3)
        self.assertAlmostEqual(math.degrees(SF.critical_angle(R)), 122.538, places=3)
        a = math.radians(125.0)
        tr = SF.trace(R, np.array([[math.sin(a), 0.0, math.cos(a)]]), [("C200", 0.0)])
        self.assertGreater(tr["E"][0], 0)
        self.assertEqual(int(tr["end"][0]), 2, "positive E, yet back to the horizon: no exterior source")

    def test_thickness_table_is_the_one_of_04(self):
        import science05_surface as SF
        self.assertEqual(float(SF.H(6.0)), 0.0)
        self.assertAlmostEqual(float(SF.H(200.0)), 0.61, places=2)
