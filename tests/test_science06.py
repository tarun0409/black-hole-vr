"""SCIENCE-01/06: the stratified-atmosphere transfer checks (CPU).

1. The prescribed source reproduces the limb law it was chosen for: its plane-parallel formal integral through a deep Gaussian column gives
   (1 + 2.06 mu) / (1 + 2.06 * 2/3) and unit flux; a thin column gives less.
2. The model table regenerates from the repository's sources, and its photosphere sits at vertical electron depth one.
3. The independent single-ray reference reproduces stored tracer values (plane, surface and distributed emission) on sample rays; when the
   tracer has been built (tools/science06/build.bat) it is also rerun on them.
4. The display analysis: the lossless RGB16 and map packings invert exactly, and the solid-angle regions partition the sphere."""
import math
import os
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science06_analysis as SA  # noqa: E402
import science06_reference as SR  # noqa: E402

DATA = ROOT / "tools" / "data" / "science06"
ATM = ROOT / "tools" / "science06" / "build" / "atm.exe"
SAMPLE = [0, 50, 161, 214, 321, 377, 481, 524, 672, 737]       # rays of probes/p800.txt that carry light at five states


def formal(mu, tau0, n=400_000):
    """Emergent I(mu) of S = (1 + 2.06 tau_v) / norm through a Gaussian column of half-depth tau0 (both halves), straight path."""
    s = np.linspace(-12, 12, n + 1)
    mid, ds = 0.5 * (s[1:] + s[:-1]), s[1] - s[0]
    k = tau0 * math.sqrt(2 / math.pi) * np.exp(-mid ** 2 / 2)           # d tau_v / d s, s = z / H
    tv = tau0 * np.array([math.erfc(abs(x) / math.sqrt(2)) for x in mid]) # vertical depth from the nearer face
    order = np.argsort(-mid)                                             # from the top face down: the order a ray meets them
    dt = k[order] * ds / mu
    before = np.cumsum(dt) - dt
    return float(np.sum((1 + SR.LIMB * tv[order]) / SR.NORM * np.exp(-before) * -np.expm1(-dt)))


class Source(unittest.TestCase):
    def test_deep_column_recovers_the_limb_law(self):
        for mu in (1.0, 0.6, 0.25, 0.08):
            self.assertAlmostEqual(formal(mu, 1.0e4), (1 + 2.06 * mu) / (1 + 2.06 * 2 / 3), delta=2e-3)

    def test_limb_law_carries_unit_flux(self):
        mu = (np.arange(20000) + 0.5) / 20000
        self.assertAlmostEqual(float(np.sum(2 * (1 + 2.06 * mu) / (1 + 2.06 * 2 / 3) * mu) / 20000), 1.0, places=8)

    def test_thin_column_is_fainter(self):
        self.assertLess(formal(1.0, 0.5), 0.6 * formal(1.0, 1.0e4))


class Table(unittest.TestCase):
    def test_model_regenerates_from_sources(self):
        import tempfile
        sys.path.insert(0, str(ROOT / "tools" / "science06"))
        import inputs
        with tempfile.TemporaryDirectory() as d:
            inputs.write(ROOT, Path(d) / "model.dat")
            a = np.array(open(Path(d) / "model.dat").read().split(), float)
        b = np.array(open(DATA / "model.dat").read().split(), float)
        self.assertEqual(a.size, b.size)
        self.assertLess(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-300)), 1e-12)

    def test_photosphere_at_unit_vertical_depth(self):
        m = SR.read_model()
        ok = m["face"] > 0
        t = np.array([e * math.erfc(f / h / math.sqrt(2)) for e, f, h in zip(m["es"][ok], m["face"][ok], m["H"][ok])])
        self.assertLess(np.max(np.abs(t - 1)), 1e-9)
        self.assertLess(m["rho"][~ok].max(), 6.0002)      # only the innermost rows, column depth < 1, have none


class Rays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.light = SR.read_model(), SR.Light()
        cls.probes = np.loadtxt(DATA / "probes" / "p800.txt")
        cls.stored = np.genfromtxt(DATA / "probes" / "p800-.005.csv", delimiter=",", names=True)

    def test_reference_matches_stored_tracer(self):
        for i in SAMPLE:
            r = SR.ray(self.model, self.light, *self.probes[i])
            for k in ("plane", "es", "volume"):
                t = self.stored[k][i]
                if t == 0:
                    self.assertLess(r[k], 1e-6 * max(1.0, self.stored["volume"][i]))
                else:
                    self.assertAlmostEqual(r[k] / t, 1.0, delta=2e-5 if k != "volume" else 2e-3, msg="%s ray %d" % (k, i))

    @unittest.skipUnless(ATM.exists() or os.environ.get("SCIENCE06_ATM"), "tracer not built (tools/science06/build.bat)")
    def test_built_tracer_reproduces_stored_values(self):
        exe = os.environ.get("SCIENCE06_ATM", str(ATM))
        text = "".join("%r %r %r\n" % tuple(self.probes[i]) for i in SAMPLE)
        out = subprocess.run([exe, str(DATA / "model.dat"), "probe", "4", "1024", ".005", "0"], input=text.encode(), capture_output=True, check=True).stdout
        rows = [line.split(",") for line in out.decode().splitlines()[1:]]
        for row, i in zip(rows, SAMPLE):
            for j, k in ((1, "plane"), (2, "es"), (3, "volume")):
                self.assertAlmostEqual(float(row[j]), self.stored[k][i], delta=1e-9 * max(1.0, abs(self.stored[k][i])))


class Display(unittest.TestCase):
    def test_rgb16_packing_round_trip(self):
        rng = np.random.default_rng(6)
        f = rng.integers(0, 65536, (SA.H, SA.W, 3), dtype=np.uint16)
        self.assertTrue(np.array_equal(SA._undo(SA.pack_rgb16(f), 3), f))

    def test_runner_packing_is_read_back(self):
        # the runner's own encoder (replay06.raw), reproduced: left differences modulo 2^16, byte planes
        rng = np.random.default_rng(7)
        a = rng.integers(0, 65536, (SA.H, SA.W, 3), dtype=np.uint16)
        val = a.transpose(2, 0, 1).astype("<u2", order="C", copy=True)
        val[:, :, 1:] = val[:, :, 1:] - val[:, :, :-1]
        b = np.ascontiguousarray(val.view("u1").reshape(3, SA.H, SA.W, 2).transpose(3, 0, 1, 2))
        self.assertTrue(np.array_equal(SA._undo(b, 3), a))

    def test_regions_partition_the_sphere(self):
        w, m = SA.pixel_weights(), SA.regions()
        self.assertAlmostEqual(float(w.sum()), 1.0, places=12)
        faces = sum(m[k].astype(int) for k in SA.FACES)
        self.assertTrue(np.all(faces == 1))
        for k in SA.FACES:
            self.assertAlmostEqual(float(w[m[k]].sum()), 1 / 6, delta=2e-3)
        self.assertAlmostEqual(float(w[m["forward100"]].sum()), math.asin(math.sin(math.radians(50)) ** 2) / math.pi, delta=2e-3)

    def test_metrics_thresholds(self):
        a = np.zeros((SA.H, SA.W, 3), np.uint16)
        b = a.copy()
        b[:, : SA.W // 2, 1] = 257 * 5
        m = SA.metrics(a, b, SA.pixel_weights())
        self.assertAlmostEqual(m["over_3"], 0.5, places=9)
        self.assertEqual(m["over_10"], 0.0)
        self.assertAlmostEqual(m["max"], 5.0)


if __name__ == "__main__":
    unittest.main()
