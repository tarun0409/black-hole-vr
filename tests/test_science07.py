"""SCIENCE-01/07: the source-slope study (CPU).

1. Two-basis reconstruction: the stored /07 tracer probes reconstruct the /06 tracer's values at slope 2.06, and the independent NumPy
   reference evaluated directly at a held-out slope (0.8) agrees with (A + 0.8 B)/(1 + 1.6/3) on sample rays. When the /07 tracer is
   built (tools/science07/build.bat) its direct evaluation at 0.8 and a small survey are rerun.
2. The film estimator reproduces the reviewed reintegration of the /06 21-state survey (+6.30453%, +5.17905%, +1.00468%).
3. The Milne solver recovers classical constants: H(1) = 2.9078 and q = 0.7104 (isotropic), 11.71% limb polarisation and unit flux
   (Thomson).
4. The compact lossless display evidence round-trips exactly."""
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science06_reference as SR  # noqa: E402
import science07_display as SD  # noqa: E402
import science07_film as SF  # noqa: E402
import science07_milne as SM  # noqa: E402

D6 = ROOT / "tools" / "data" / "science06"
D7 = ROOT / "tools" / "data" / "science07"
ATM = ROOT / "tools" / "science07" / "build" / "atm07.exe"
SAMPLE = [0, 50, 161, 214, 321, 377, 481, 524, 672, 737]


def rec(t, m, b):
    return (t[m + "A"] + b * t[m + "B"]) / (1 + 2 * b / 3)


def read(path):
    return np.genfromtxt(path, delimiter=",", names=True)


class Basis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.new = read(D7 / "probes" / "p800-.02.csv")
        cls.old = read(D6 / "probes" / "p800-.02.csv")
        cls.P = np.loadtxt(D6 / "probes" / "p800.txt")

    def test_reconstruction_reproduces_the_06_tracer(self):
        for m, name in (("p", "plane"), ("e", "es"), ("v", "volume")):
            a, b = rec(self.new, m, 2.06), self.old[name]
            np.testing.assert_allclose(a, b, rtol=2e-15, atol=0)

    def test_held_out_slope_against_the_reference(self):
        model, light = SR.read_model(), SR.Light()
        for k in SAMPLE:
            r = SR.ray(model, light, *self.P[k], samples=65536, slopes=(0.8,))
            for m, name, tol in (("p", "plane", 1e-5), ("e", "es", 1e-5), ("v", "volume", 3e-3)):
                c = rec(self.new[k:k + 1], m, 0.8)[0]
                if r[name + "@0.8"] == 0:
                    self.assertEqual(c, 0.0)
                else:
                    self.assertLess(abs(c / r[name + "@0.8"] - 1), tol, (k, name))

    def test_stored_reference_slopes_match_the_basis(self):
        ref = read(D7 / "probes" / "ref800-slopes.csv")
        for b in (0.0, 1.5, 2.06):
            for m, name in (("p", "plane"), ("e", "es"), ("v", "volume")):
                c = rec(self.new, m, b)
                r = ref[name + ("%g" % b).replace(".", "")]          # genfromtxt drops '@' and '.' from "plane@1.5"
                for R in np.unique(self.P[:, 0]):
                    s = np.abs(self.P[:, 0] - R) < 1e-9
                    if r[s].sum() > 0:
                        self.assertLess(abs(c[s].sum() / r[s].sum() - 1), 3e-4, (b, name, R))

    @unittest.skipUnless(ATM.exists(), "the /07 tracer is not built (tools/science07/build.bat)")
    def test_built_tracer_direct_slope_equals_basis(self):
        with tempfile.TemporaryDirectory() as d:
            lst = Path(d) / "l.txt"
            np.savetxt(lst, self.P[SAMPLE], fmt="%.17g")
            out = subprocess.run([str(ATM), str(D6 / "model.dat"), "probe", "4", "1024", "0.02", "0", "0", "0.8", "0.5"], input=lst.read_bytes(),
                                 capture_output=True, check=True).stdout.decode()
            Path(d, "o.csv").write_text(out)
            t = read(Path(d) / "o.csv")
        for m, name in (("p", "plane"), ("e", "es"), ("v", "volume")):
            np.testing.assert_allclose(rec(t, m, 0.8), t[name], rtol=1e-14, atol=0)
            np.testing.assert_allclose(t[m + "A"], self.new[m + "A"][SAMPLE], rtol=1e-14, atol=0)

    @unittest.skipUnless(ATM.exists(), "the /07 tracer is not built (tools/science07/build.bat)")
    def test_small_survey_reduces_consistently(self):
        import science07_survey as SV
        x = SV.run_rays(5.0, 32, 256, 0.04)
        s = SV.summarise(x, 5.0, 32)
        w = SV.col(x, "w")
        self.assertAlmostEqual((s["sum_vA"] + 2.06 * s["sum_vB"]) / (1 + 2 * 2.06 / 3) / float((w * SV.col(x, "volume")).sum()), 1.0, places=12)
        self.assertAlmostEqual(s["weight_sum"], 1.0, delta=0.01)


class Film(unittest.TestCase):
    def test_reviewed_reintegration_of_the_06_survey(self):
        t = read(D6 / "results" / "windows" / "main.csv")
        R = t["R"]
        f = lambda z: float(SF.interp(R, z).mean())
        self.assertAlmostEqual(100 * f(t["volume"] / t["plane"] - 1), 6.30453, places=4)
        self.assertAlmostEqual(100 * f(t["es"] / t["plane"] - 1), 5.17905, places=4)
        self.assertAlmostEqual(100 * f(t["volume"] / t["es"] - 1), 1.00468, places=4)

    def test_stored_main_survey_estimates(self):
        e = SF.estimates(D7 / "surveys" / "main.json")
        self.assertAlmostEqual(100 * e["slopes"]["2.06"]["frame_mean"]["V/E"], 1.00468, places=4)
        self.assertAlmostEqual(e["slope_shifts"]["V/E 1.5-2.06"]["frame_mean_pp"], -0.0139, places=3)


class Milne(unittest.TestCase):
    def test_classical_constants(self):
        iso, th = SM.law("isotropic", 16, (1e-6, 1e4, 300)), SM.law("thomson", 16, (1e-6, 1e4, 300))
        fi, ft, mu = np.array(iso["f"]), np.array(th["f"]), np.array(th["mu"])
        self.assertAlmostEqual(fi[-1] / fi[0], 2.9078, delta=2e-3)
        self.assertAlmostEqual(iso["q_inf_estimate"], 0.7104, delta=2e-3)
        self.assertAlmostEqual(th["polarisation"][0], 0.1171, delta=3e-4)
        self.assertAlmostEqual(float(2 * np.trapezoid(ft * mu, mu)), 1.0, delta=1e-4)
        self.assertLess(float(np.max(np.abs(ft / ((1 + 2.06 * mu) / (1 + 2.06 * 2 / 3)) - 1))), 0.04)


class Evidence(unittest.TestCase):
    def test_compact_round_trip(self):
        rng = np.random.default_rng(7)
        base = rng.integers(0, 65536, (1024, 2048, 3), dtype=np.uint16)
        fr = {"es@2.06": base, "volume@2.06": base + 3, "es@1.5": base - 5, "volume@1.5": rng.integers(0, 65536, base.shape, dtype=np.uint16)}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.npz"
            np.savez_compressed(p, **SD.pack_compact(fr))
            back = SD.decode(p)
        for k in fr:
            self.assertTrue(np.array_equal(back[k], fr[k]))


if __name__ == "__main__":
    unittest.main()
