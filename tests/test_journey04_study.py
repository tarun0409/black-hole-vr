"""SCIENCE-01/01 section 1: the JOURNEY-01/04 study tools. One key and one check for every path, and the real grade / parity / join entry points.

The GPU is replaced by small doubles (a renderer that returns arrays, a display that clips), so this covers control flow, identity and
refusal, not pixels. The GL class checks on the real renderer that it and the reader agree on every state's time and key."""
import json
import os
import sys
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import journey04_present as P  # noqa: E402
import journey04_state as S  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "set COSMIC_TEST_OPENGL=1")
W = 256


class Offline:
    """The film's real schedule with a counting, arithmetic renderer."""

    def __init__(self, cfg):
        from cosmic_engine.infall import RadialInfall
        from cosmic_engine.journey import SCHEDULES, PacedTimeline, exposure_curve
        self.cfg, self.calls = cfg, 0
        self.fall, self.timeline = RadialInfall(cfg.fall_start), PacedTimeline(*SCHEDULES[cfg.journey])
        self.renderer, self.ev = "double", exposure_curve(cfg.exposure_curve) if cfg.exposure_curve else lambda r: -0.9
        sky, look = mock.Mock(gain=2.83 * cfg.sky_gain_scale), mock.Mock(exposure_ev=0.0)
        self.view = mock.Mock(sky=sky, display=mock.Mock(look=look))
        self.flow = mock.Mock(time=0.0, extra=mock.Mock(fields=[], materials=[]))

    def exposure_times(self, t, shot):
        return [t], 0.0

    def state(self, t):
        tau = self.timeline.proper_time_at(t, self.fall)
        return {"observer_radius": self.fall.radius_at_time(tau), "proper_time": tau, "disk_time": tau / 4 * self.cfg.material_clock_scale}

    def render(self, t, shot):
        self.calls += 1
        st = self.state(t)
        self.flow.time, self.view.display.look.exposure_ev = st["disk_time"], self.ev(st["observer_radius"])
        y, x = np.mgrid[:W // 2, :W]
        disk = np.where(abs(y - W // 4) < 9, 0.4 + 0.2 * np.sin(x / 5 + st["disk_time"]), 0.0)
        sky = np.where(disk > 0, 0.0, 0.02 + 0.5 * ((x * 7 + y * 13) % 97 == 0)) * self.view.sky.gain
        self.frame = np.repeat((disk + sky)[..., None], 3, -1).astype(np.float32)
        final = np.round(np.clip(self.frame * 2 ** self.view.display.look.exposure_ev, 0, 1) * 65535).astype(np.uint16)
        return final, {"temporal_samples": 1, "exposure_shift_s": 0.0, "sample_states": [st]}

    def scene_linear(self, *_):
        return self.frame

    def close(self):
        pass


def study(variant="crop", **changes):
    s = S.Study.__new__(S.Study)
    from cosmic_engine import offline as O
    s.O, s.variant, s.cfg = O, variant, S.study_config(variant, W, **changes)
    s.r, s.shot, s.source = Offline(s.cfg), O.Shot("journey", 0.0, 450.0), S.source_hash()
    s.last_frame = round(450.0 * s.cfg.fps) - 1
    return s


class Display:
    def __init__(self, look, buffer="f2", bits=8):
        self.bits = bits

    def load(self, linear):
        self.linear = linear

    def set(self, look):
        self.look = look

    def show(self):
        v = np.clip(self.linear * 2 ** self.look.exposure_ev, 0, 1).astype(np.float32)
        return np.round(v * 255).astype(np.uint8) if self.bits == 8 else v

    def close(self):
        pass


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for target, name, value in ((S, "LAYERS", self.dir / "layers"), (P, "PATH", self.dir / "present"), (P, "WIDTH", W),
                                    (P, "Study", lambda v, width: study(v))):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def file(self, variant="crop", name="14rg"):
        return S.LAYERS / f"{variant}-{W}-{name}.npz"

    def rewrite(self, path, record=lambda r: None, **arrays):
        with np.load(path) as d:
            data = {k: d[k] for k in d.files}
        rec = json.loads(str(data["record"]))
        record(rec)
        np.savez(path, **{**data, **arrays, "record": json.dumps(rec)})


class Identity(Base):
    def test_every_setting_the_time_and_the_source_are_in_the_key(self):
        c, t, h = S.study_config("crop", W), 1.0, "a"
        k = S.layer_key(c, t, h)
        for other in (S.layer_key(S.study_config("crop", W, sky_gain_scale=0.25), t, h), S.layer_key(S.study_config("crop", W, exposure_curve="C"), t, h),
                      S.layer_key(S.study_config("crop", W, material_clock_scale=1.0), t, h), S.layer_key(S.study_config("control", W), t, h),
                      S.layer_key(c, np.nextafter(t, 2), h), S.layer_key(c, t, "b")):
            self.assertNotEqual(k, other)
        with mock.patch.object(S, "KEY_VERSION", 3):
            self.assertNotEqual(k, S.layer_key(c, t, h))

    def test_the_renderers_time_is_the_readers_time(self):
        s = study()
        for n in (*S.TARGETS, "last-frame"):
            self.assertEqual(s.time(n), S.film_time(s.cfg, n))

    def test_the_endpoint_is_not_the_last_frame(self):
        c = S.study_config("crop", W)
        end, last = S.film_time(c, "0.75rg"), S.film_time(c, "last-frame")
        self.assertEqual(last, 26999 / 60)
        self.assertAlmostEqual(end, 450.0, places=9)
        self.assertNotEqual(S.layer_key(c, end, "a"), S.layer_key(c, last, "a"))


class Cache(Base):
    def test_a_hit_returns_the_stored_arrays_without_rendering(self):
        s = study()
        first = s.layers("14rg")
        n = s.r.calls
        again, read = s.layers("14rg"), S.read_layers("crop", "14rg", W)
        self.assertEqual((n, s.r.calls), (2, 2))
        for a, b, c in zip((first[0], first[1], first[3]), (again[0], again[1], again[3]), (read[0], read[1], read[3])):
            self.assertTrue((a == b).all() and (a == c).all())
        self.assertEqual(first[2], read[2])
        self.assertEqual(set(first[2]["sha256"]), {"linear", "disk", "sky", "final"})

    def test_changed_settings_are_refused_by_collection_and_reader(self):
        study().layers("14rg")
        for changes in (dict(sky_gain_scale=0.25), dict(exposure_curve="C"), dict(material_clock_scale=1.0)):
            with self.assertRaisesRegex(RuntimeError, "another state"):
                study(**changes).layers("14rg")
            with self.assertRaisesRegex(RuntimeError, "another state"):
                S.read_layers("crop", "14rg", W, **changes)

    def test_changed_source_is_refused(self):
        study().layers("14rg")
        with mock.patch.object(S, "source_hash", return_value="0" * 16):
            with self.assertRaisesRegex(RuntimeError, "source"):
                S.read_layers("crop", "14rg", W)

    def test_files_under_a_wrong_name_are_refused(self):
        s = study()
        s.layers("14rg")
        self.file().rename(self.file(name="3rg"))
        with self.assertRaisesRegex(RuntimeError, "another state"):
            S.read_layers("crop", "3rg", W)
        self.file(name="3rg").rename(self.file("control"))
        with self.assertRaisesRegex(RuntimeError, "variant"):
            S.read_layers("control", "14rg", W)

    def test_inconsistent_records_and_arrays_are_refused(self):
        s = study()
        for edit in (lambda r: r.update(t=r["t"] + 1 / 60), lambda r: r.update(variant="control"), lambda r: r.update(digest="0"), lambda r: r["config"].update(sky_gain_scale=1.0),
                     lambda r: r.update(key_version=1), lambda r: r.pop("source_sha256_16")):
            s.layers("14rg")
            self.rewrite(self.file(), edit)
            with self.assertRaisesRegex(RuntimeError, "another state"):
                S.read_layers("crop", "14rg", W)
            self.file().unlink()
        disk = s.layers("14rg")[0].copy()
        disk[0, 0, 0] += 1
        self.rewrite(self.file(), disk=disk)
        with self.assertRaisesRegex(RuntimeError, "recorded hash"):
            S.read_layers("crop", "14rg", W)

    def test_a_file_without_a_key_is_refused(self):
        S.LAYERS.mkdir()
        np.savez(self.file(), disk=np.zeros(1), sky=np.zeros(1), final=np.zeros(1), record="{}")
        with self.assertRaisesRegex(RuntimeError, "no key"):
            S.read_layers("crop", "14rg", W)

    def test_the_unit_sky_uses_the_recorded_scale(self):
        a, b = (study(sky_gain_scale=g).layers("14rg", self.dir / str(g)) for g in (0.5, 0.25))
        np.testing.assert_allclose(S.unit_sky(a[1], a[2]), S.unit_sky(b[1], b[2]), rtol=1e-5)
        with self.assertRaises(ValueError):
            S.unit_sky(a[1], {"config": {"sky_gain_scale": 0.0}})


class EntryPoints(Base):
    """layers, grade, parity and join as they are run, on two states."""

    def setUp(self):
        super().setUp()
        q = {"rear": {f"stars_{t}": 0 for t in (5, 10, 20)}, "sphere": {"mean_code": 0.0, "lit_below_10": 0.0}}
        old = self.dir / "renders/refinements/JOURNEY-01/03/present"
        old.mkdir(parents=True)
        (old / "compare.json").write_text(json.dumps({n: {c: q for c in "ABC"} for n in P.OLD.values()}))
        from cosmic_engine import cinema
        for target, name, value in ((P, "ROOT", self.dir), (P, "STATES", [("crop", "14rg"), ("crop", "last-frame"), ("control", "14rg")]), (cinema, "PostProcessor", Display)):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def read(self, name):
        return json.loads((P.PATH / name).read_text())

    def test_layers_grade_and_parity(self):
        P.layers()
        self.assertEqual(list(self.read("states.json")), ["crop 14rg", "crop last-frame", "control 14rg"])
        P.grade()
        g = self.read("grade.json")
        self.assertEqual({k: list(v) for k, v in g.items()}, {"crop 14rg": ["A", "B", "C"], "crop last-frame": ["B"], "control 14rg": ["B"]})
        self.assertEqual(g["crop 14rg"]["B"]["exposure_ev"], -0.4)
        self.assertIn("rear", g["crop 14rg"]["B"])
        P.parity()
        p = self.read("parity.json")["crop 14rg"]["study"]
        self.assertEqual((p["identical_16bit"], p["different_16bit_values"], p["identical_upper_10_bits"], p["max_units_of_64"]), (1.0, 0, 1.0, 0.0))

    def test_every_reading_path_refuses_a_stale_layer(self):
        P.layers()
        self.rewrite(self.file(), lambda r: r.update(t=0.0))
        for path in (P.grade, P.parity):
            with self.assertRaisesRegex(RuntimeError, "another state"):
                path()
        with mock.patch.object(P, "STATES", [("crop", n) for n in ("300rg", "150rg", "60rg")] + [("control", "150rg"), ("control", "60rg")]):
            P.layers()
            P.join()
            self.assertEqual(list(self.read("join.json")), ["crop 300rg", "crop 150rg", "control 150rg", "crop 60rg", "control 60rg"])
            self.rewrite(self.file(name="60rg"), lambda r: r.update(t=0.0))
            with self.assertRaisesRegex(RuntimeError, "another state"):
                P.join()


@GL
class RealRenderer(unittest.TestCase):
    def test_renderer_and_reader_resolve_identical_times_and_keys(self):
        for v in ("crop", "control"):
            with S.Study(v, width=W) as s:
                self.assertEqual(asdict(s.cfg), asdict(S.study_config(v, W)))
                for n in (*S.TARGETS, "last-frame"):
                    self.assertEqual(s.time(n), S.film_time(s.cfg, n), n)
                with tempfile.TemporaryDirectory() as tmp:
                    a = s.layers("14rg", Path(tmp))
                    b = S.read_layers(v, "14rg", W, Path(tmp))
                self.assertEqual(a[2], b[2])
                s.render(s.time("14rg"))
                self.assertEqual(a[2]["sha256"]["linear"], S.sha(s.linear()))
                self.assertTrue((a[0] == b[0]).all() and (a[3] == b[3]).all())


if __name__ == "__main__":
    unittest.main()
