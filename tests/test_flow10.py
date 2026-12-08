"""DISK-01/10: offline production renderer, sampling schedule, field reuse rule and media."""

from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np

from cosmic_engine.infall import InfallTimeline, RadialInfall
from cosmic_engine.offline import (D09, FIELD_REUSE, PRESETS, OfflineRenderer, RenderConfig, Shot,
                                   film_time_at_radius, frame_range, main, representative_shots)

FALL, TIMELINE = RadialInfall(60.0), InfallTimeline(300.0)


def bare_renderer(config, flow=None):
    """The renderer's timeline logic without a GL context."""
    r = OfflineRenderer.__new__(OfflineRenderer)
    r.config, r.fall, r.timeline = config, RadialInfall(config.fall_start), InfallTimeline(config.video_minutes * 60)
    r.strong_time = film_time_at_radius(config.strong_radius, r.fall, r.timeline)
    r.flow, r._shot_start = flow, 0.0
    return r


class PresetTest(unittest.TestCase):
    def test_d09_is_the_accepted_candidate(self):
        self.assertEqual((D09.disk_flow, D09.field_size, D09.mapping, D09.intermittent_share, D09.temperature_exponent,
                          D09.palette, D09.tone_curve, D09.exposure),
                         ("O-BE-wide", 4096, "E", 0.30, 0.25, "amber35", "wide-shoulder", -0.5))
        self.assertEqual((D09.fps, D09.shutter_degrees, D09.temporal_samples, D09.strong_samples, D09.strong_radius),
                         (60.0, 180.0, 4, 16, 5.0))
        self.assertEqual((D09.spatial_samples, D09.field_reuse), (1, "exact"))

    def test_release_preset_changes_only_sampling(self):
        release = asdict(PRESETS["D09-S1-R3"])
        base = asdict(D09)
        changed = {k for k in base if base[k] != release[k]}
        self.assertEqual(changed, {"name", "spatial_samples", "field_reuse"})
        self.assertEqual((release["spatial_samples"], release["field_reuse"], release["field_texel_bound"]),
                         (2, "adaptive", 1.0))

    def test_defaults_stay_legacy(self):
        legacy = RenderConfig()
        self.assertEqual((legacy.disk_flow, legacy.palette, legacy.tone_curve, legacy.exposure, legacy.shutter_degrees,
                          legacy.spatial_samples, legacy.field_reuse), ("off", "legacy", "phase5", 0.0, 0.0, 1, "exact"))
        args = legacy.scene_args()
        self.assertFalse(any(a.startswith("--disk-flow") for a in args))
        self.assertNotIn("--tone-curve", args)
        self.assertEqual(PRESETS["legacy"].scene_args(), args)

    def test_scene_args_carry_every_d09_choice(self):
        args = D09.scene_args()
        pairs = dict(zip(args[::2], args[1::2]))
        self.assertEqual(pairs["--disk-flow"], "O-BE-wide")
        self.assertEqual(pairs["--disk-flow-mapping"], "E")
        self.assertEqual(pairs["--disk-flow-palette"], "amber35")
        self.assertEqual(pairs["--tone-curve"], "wide-shoulder")
        self.assertEqual(float(pairs["--exposure"]), -0.5)
        self.assertEqual(float(pairs["--disk-flow-detail-gain"]), 0.30)
        self.assertEqual(float(pairs["--disk-flow-temperature-exponent"]), 0.25)

    def test_overrides_are_typed_and_checked(self):
        c = D09.with_overrides(["spatial_samples=2", "exposure=-1", "anisotropic=true", "intermittent_share=none",
                                "projection=perspective"])
        self.assertEqual((c.spatial_samples, c.exposure, c.anisotropic, c.intermittent_share, c.projection),
                         (2, -1.0, True, None, "perspective"))
        self.assertIsInstance(c.spatial_samples, int)
        with self.assertRaises(ValueError):
            D09.with_overrides(["no_such_setting=1"])

    def test_digest_identifies_the_configuration(self):
        self.assertEqual(D09.digest(), replace(D09).digest())
        self.assertNotEqual(D09.digest(), replace(D09, spatial_samples=2).digest())
        self.assertNotEqual(D09.digest(), replace(D09, field_texel_bound=1.5).digest())

    def test_cli_requires_an_explicit_preset(self):
        import sys
        argv = sys.argv
        sys.argv = ["offline", "--shot", "distant", "--out", "x"]
        try:
            with self.assertRaises(SystemExit):
                main()
        finally:
            sys.argv = argv

    def test_invalid_modes_are_refused(self):
        self.assertIn("adaptive", FIELD_REUSE)
        with self.assertRaises(ValueError):
            OfflineRenderer(replace(D09, field_reuse="nearest"))
        with self.assertRaises(ValueError):
            OfflineRenderer(replace(D09, spatial_samples=0))


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.r = bare_renderer(D09)
        self.strong = self.r.strong_time

    def test_strong_time_is_five_rg(self):
        tau = TIMELINE.proper_time_at(self.strong, FALL)
        self.assertAlmostEqual(FALL.radius_at_time(tau), 5.0, places=6)

    def test_ramp_steps_through_powers_of_two(self):
        s = self.strong
        self.assertEqual(self.r.samples_at(0.0), 4)
        self.assertEqual(self.r.samples_at(s - 2.001), 4)
        self.assertEqual(self.r.samples_at(s - 1.999), 8)
        self.assertEqual(self.r.samples_at(s - 1.001), 8)
        self.assertEqual(self.r.samples_at(s - 0.999), 16)
        self.assertEqual(self.r.samples_at(s), 16)
        self.assertEqual(self.r.samples_at(299.99), 16)
        counts = [self.r.samples_at(t) for t in np.arange(0, 300, 1 / 60)]
        self.assertEqual(sorted(set(counts)), [4, 8, 16])
        self.assertTrue(all(b >= a for a, b in zip(counts, counts[1:])))

    def test_point_shutter_takes_one_sample(self):
        r = bare_renderer(replace(D09, shutter_degrees=0.0))
        times, shift = r.exposure_times(100.0, Shot("x", 0, 300))
        self.assertEqual((times, shift), ([100.0], 0.0))

    def test_exposure_is_centred_and_stratified(self):
        times, shift = self.r.exposure_times(100.0, Shot("x", 0, 300))
        duration = 0.5 / 60
        self.assertEqual(shift, 0.0)
        self.assertEqual(len(times), 4)
        self.assertAlmostEqual(np.mean(times), 100.0, places=12)
        np.testing.assert_allclose(np.diff(times), duration / 4, rtol=0, atol=1e-12)
        self.assertAlmostEqual(times[0] - (100.0 - duration / 2), duration / 8, places=12)

    def test_exposures_stay_inside_shots_and_the_film(self):
        duration = 0.5 / 60
        shot = Shot("x", 10.0, 12.0)
        times, shift = self.r.exposure_times(10.0, shot)
        self.assertAlmostEqual(shift, duration / 2, places=12)
        self.assertGreaterEqual(min(times), 10.0)
        times, shift = self.r.exposure_times(12.0, shot)
        self.assertAlmostEqual(shift, -duration / 2, places=12)
        self.assertLessEqual(max(times), 12.0)
        times, _ = self.r.exposure_times(300.0, Shot("end", 296.0, 300.0))
        self.assertLessEqual(max(times), 300.0)
        times, _ = self.r.exposure_times(0.0, Shot("start", 0.0, 4.0))
        self.assertGreaterEqual(min(times), 0.0)

    def test_film_and_diagnostic_clocks(self):
        film = self.r.state(181.41)
        tau = TIMELINE.proper_time_at(181.41, FALL)
        self.assertAlmostEqual(film["disk_time"], tau / 4)
        self.assertAlmostEqual(film["observer_radius"], FALL.radius_at_time(tau))
        r = bare_renderer(replace(D09, clock="diagnostic"))
        shot = Shot("x", 181.0, 185.0)
        a, b = r.state(181.5, shot), r.state(184.0, shot)
        self.assertEqual((a["disk_time"], b["disk_time"]), (181.5, 184.0))
        self.assertEqual(a["observer_radius"], b["observer_radius"])

    def test_spatial_offsets_are_stratified_and_balanced(self):
        for s in (1, 2, 4):
            r = bare_renderer(replace(D09, spatial_samples=s))
            offsets = np.array(r.offsets())
            self.assertEqual(len(offsets), s * s)
            np.testing.assert_allclose(offsets.mean(axis=0), 0.0, atol=1e-12)
            self.assertTrue((np.abs(offsets) < 0.5).all())
            self.assertEqual(len({tuple(o) for o in offsets}), s * s)
        np.testing.assert_allclose(sorted(bare_renderer(PRESETS["D09-S1-R3"]).offsets()),
                                   [(-0.25, -0.25), (-0.25, 0.25), (0.25, -0.25), (0.25, 0.25)])


class AdaptiveFieldTest(unittest.TestCase):
    """R3: m = ceil(d / bound) fields per exposure, d = inner-edge displacement in texels."""

    def flow(self, size=4096):
        extent = 2.08 * 18.0
        return SimpleNamespace(radii=(6.0, 18.0), texel=extent / size)

    def test_rule_matches_the_inner_edge_displacement(self):
        r = bare_renderer(PRESETS["D09-S1-R3"], self.flow())
        duration = 0.5 / 60
        for t in (10.0, 80.0, 181.41, 230.0):
            times, _ = r.exposure_times(t, Shot("x", 0, 300))
            advance = r.state(t + duration / 2)["disk_time"] - r.state(t - duration / 2)["disk_time"]
            texels = 1.4 * advance * 6.0 / r.flow.texel
            expected = min(len(times), max(1, int(np.ceil(texels - 1e-9))))
            self.assertEqual(len(r.field_updates(times)), expected)

    def test_film_clock_needs_few_fields_and_diagnostic_needs_all(self):
        r = bare_renderer(PRESETS["D09-S1-R3"], self.flow())
        counts = [len(r.field_updates(r.exposure_times(t, Shot("x", 0, 300))[0])) for t in np.arange(0.5, 300, 7.3)]
        self.assertLessEqual(max(counts), 3)
        self.assertGreaterEqual(min(counts), 1)
        d = bare_renderer(replace(PRESETS["D09-S1-R3"], clock="diagnostic"), self.flow())
        shot = Shot("x", 180.0, 185.0)
        d._shot_start = shot.start
        times, _ = d.exposure_times(182.0, shot)
        np.testing.assert_allclose(d.field_updates(times), times, rtol=0, atol=1e-9)

    def test_strata_cover_the_exposure(self):
        r = bare_renderer(replace(PRESETS["D09-S1-R3"], field_texel_bound=0.25), self.flow())
        times, _ = r.exposure_times(80.0, Shot("x", 0, 300))
        fields = r.field_updates(times)
        self.assertGreater(len(fields), 1)
        self.assertAlmostEqual(np.mean(fields), np.mean(times), places=12)


class ShotTest(unittest.TestCase):
    def test_representative_shots_follow_the_fall(self):
        shots = representative_shots(FALL, TIMELINE)
        order = ["distant", "intermediate", "cut-14rg", "close-disk", "ramp", "strong-field", "photon-sphere",
                 "late", "interior-aft"]
        starts = [shots[name].start for name in order]
        self.assertEqual(starts, sorted(starts))
        for name, radius in (("cut-14rg", 14.0), ("strong-field", 5.0), ("photon-sphere", 3.1)):
            tau = TIMELINE.proper_time_at(shots[name].start, FALL)
            self.assertAlmostEqual(FALL.radius_at_time(tau), radius, places=5)
        self.assertAlmostEqual(shots["ramp"].start, shots["strong-field"].start - 3.0)
        self.assertTrue(all(s.end <= 300.0 for s in shots.values()))

    def test_frame_range_stays_inside_the_shot(self):
        shot = Shot("x", 181.41, 185.41)
        frames = frame_range(shot, 60.0)
        self.assertGreaterEqual(frames.start / 60, shot.start)
        self.assertLessEqual((frames.stop - 1) / 60, shot.end)
        self.assertEqual(len(frames), 240)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class MediaTest(unittest.TestCase):
    def test_streamed_equirectangular_clip_is_tagged(self):
        from cosmic_engine import media
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "clip.mp4"
            encoder = media.Encoder(out, (128, 64), 60.0, "h264-preview", spherical=True)
            for k in range(6):
                frame = np.zeros((64, 128, 3), np.uint8)
                frame[:, (k * 8) % 128] = 255
                encoder.write(frame)
            info = encoder.close()
            self.assertEqual(info["frames"], 6)
            facts = media.probe(out)
            self.assertEqual((facts["codec"], facts["width"], facts["height"], facts["pix_fmt"], facts["frame_rate"]),
                             ("h264", 128, 64, "yuv420p", "60/1"))
            self.assertEqual(facts["color"], ["tv", "bt709", "bt709", "bt709"])
            kinds = {s.get("side_data_type") for s in facts["side_data"]}
            self.assertIn("Spherical Mapping", kinds)
            self.assertTrue(any(p.endswith("/sv3d/proj/equi") for p in facts["spherical_boxes"]))
            self.assertTrue(any(p.endswith("/st3d") for p in facts["spherical_boxes"]))
            self.assertIn("/moov/trak/uuid", facts["spherical_boxes"])
            self.assertFalse((Path(folder) / "clip.partial.mp4").exists())

    def test_aborted_stream_leaves_no_file(self):
        from cosmic_engine import media
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "clip.mp4"
            encoder = media.Encoder(out, (64, 32), 60.0, "h264-preview")
            encoder.write(np.zeros((32, 64, 3), np.uint8))
            with self.assertRaises(ValueError):
                encoder.write(np.zeros((32, 32, 3), np.uint8))
            encoder.abort()
            self.assertFalse(out.exists())
            self.assertFalse((Path(folder) / "clip.partial.mp4").exists())


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class RenderTest(unittest.TestCase):
    """Small frames through the production path (the D09 material on a 512² field)."""

    @classmethod
    def config(cls, **changes):
        base = replace(D09, field_size=512, projection="perspective", width=256, height=144)
        return replace(base, **changes)

    def render(self, config, t=181.9, shot=Shot("cut", 181.41, 185.41)):
        r = OfflineRenderer(config)
        try:
            rgb, meta = r.render(t, shot)
            return rgb, r.scene_linear(t, shot), meta
        finally:
            r.close()

    def test_replay_is_identical(self):
        a, la, meta = self.render(self.config())
        b, lb, _ = self.render(self.config())
        self.assertTrue(np.array_equal(a, b))
        self.assertTrue(np.array_equal(la, lb))
        self.assertEqual(meta["temporal_samples"], 4)
        self.assertEqual(len(meta["sample_film_seconds"]), 4)

    def test_adaptive_follows_texel_size_and_reaches_exact(self):
        # The rule counts displacement in field texels: a 512² field's texels are 8x those of
        # 4096², so the diagnostic clock needs one field here, and four with a tighter bound.
        _, _, meta = self.render(self.config(clock="diagnostic", field_reuse="adaptive"))
        self.assertEqual(len(meta["field_times"]), 1)
        exact, _, _ = self.render(self.config(clock="diagnostic"))
        adaptive, _, meta = self.render(self.config(clock="diagnostic", field_reuse="adaptive", field_texel_bound=0.1))
        self.assertEqual(len(meta["field_times"]), 4)
        self.assertTrue(np.array_equal(exact, adaptive))

    def test_supersampling_keeps_radiance(self):
        _, s0, _ = self.render(self.config(shutter_degrees=0.0))
        _, s1, meta = self.render(self.config(shutter_degrees=0.0, spatial_samples=2))
        self.assertEqual(len(meta["spatial_offsets"]), 4)
        ratio = float(s1.mean() / s0.mean())
        self.assertAlmostEqual(ratio, 1.0, delta=0.03)

    def test_equirectangular_and_legacy(self):
        rgb, linear, _ = self.render(self.config(projection="equirectangular", width=256, height=128, spatial_samples=2))
        self.assertTrue(np.isfinite(linear).all())
        self.assertEqual(rgb.shape, (128, 256, 3))
        legacy, _, meta = self.render(replace(PRESETS["legacy"], projection="perspective", width=256, height=144))
        self.assertEqual(meta["temporal_samples"], 1)
        self.assertGreater(int(legacy.max()), 0)

    def test_segments_resume(self):
        from cosmic_engine.offline import render_segment
        config = self.config(width=128, height=72)
        shot = Shot("cut", 181.41, 185.41)
        frames = range(10885, 10888)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            first = render_segment(config, shot, frames, out)
            self.assertEqual((first["rendered"], first["skipped"]), (3, 0))
            again = render_segment(config, shot, frames, out)
            self.assertEqual((again["rendered"], again["skipped"]), (0, 3))
            (out / "frame_010886.png").unlink()
            resumed = render_segment(config, shot, frames, out)
            self.assertEqual((resumed["rendered"], resumed["skipped"]), (1, 2))
            meta = json.loads((out / "frame_010886.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["film_seconds"], 10886 / 60)
            self.assertEqual(meta["digest"], config.digest())
            other = render_segment(replace(config, exposure=-1.0), shot, frames, out)
            self.assertEqual(other["rendered"], 3)


if __name__ == "__main__":
    unittest.main()
