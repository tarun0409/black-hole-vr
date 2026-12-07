from argparse import Namespace
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.refinement import LOCKED, compare, read_presets, ROOT


class RefinementTests(unittest.TestCase):
    def test_baseline_covers_interior_and_exterior_poses(self):
        presets = read_presets(ROOT / "configs" / "phase5-baseline.toml", [])
        self.assertGreaterEqual(len(presets), 9)
        self.assertGreater(presets["near-horizon"]["observer_radius"], 2)
        self.assertLess(presets["interior-aft"]["observer_radius"], 2)
        self.assertEqual(presets["edge-on"]["disk_inclination"], presets["face-on"]["disk_inclination"])

    @unittest.skipUnless(find_spec("PIL"), "requires Pillow for image comparison")
    def test_comparison_allows_bloom_change_but_rejects_exposure_change(self):
        from PIL import Image

        with TemporaryDirectory() as directory:
            first, second, output = (Path(directory, name) for name in ("before", "after", "paired"))
            pose = {key: None for key in LOCKED}
            pose.update(resolution=[2, 2], exposure=0, bloom=0.16)
            for folder, color, config in (
                (first, (20, 20, 20), pose),
                (second, (25, 25, 25), {**pose, "bloom": 0.0}),
            ):
                folder.mkdir()
                pixels = Image.new("RGB", (2, 2), color)
                pixels.save(folder / "distant.png")
                entry = {
                    "configuration": config, "png": "distant.png",
                    "rgb_sha256": sha256(pixels.tobytes()).hexdigest(),
                    "renderer": {}, "samples": 48, "warmup_frames": 5,
                    "gpu_median_ms": 1, "cpu_submit_median_ms": 0.05, "offscreen_fps": 900, "memory": {},
                }
                (folder / "manifest.json").write_text(json.dumps({"captures": {"distant": entry}}))
            args = Namespace(before=first, after=second, out=output)
            compare(args)
            report = json.loads((output / "comparison.json").read_text())["distant"]
            self.assertEqual(report["mean_absolute_rgb_delta_8bit"], 5.0)
            self.assertEqual(report["changed_options"], {"bloom": [0.16, 0.0]})
            manifest = second / "manifest.json"
            data = json.loads(manifest.read_text())
            data["captures"]["distant"]["configuration"]["exposure"] = 1
            manifest.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "exposure"):
                compare(args)
