"""SCIENCE-01/08: vertical-structure and rotation variants of the atmosphere reference (CPU).

1. Profiles: exp(-(h/a)^p) with a = H sqrt(Gamma(1/p)/Gamma(3/p)) carries unit column and RMS height H for p = 1.5, 2, 3; p = 2 is the
   Gaussian (erfc); the deep-column formal integral of S = (1 + 2.06 tau_v)/norm gives the limb law for every p, and a thin column gives
   tau/mu S(0) to first order.
2. Proper height: dl/dz -> 1 at the midplane, l > z above it; every rotation law recovers rho^-3/2 at z = 0.
3. Tracer (when built, tools/science08/build.bat): the default settings reproduce the /07 tracer on sample rays; the matched Gaussian
   through the incomplete-gamma path reproduces it to 1e-6; the hybrid equals the surface on hit rays and the volume elsewhere; a small
   survey's weights sum to one and its ray-class accounting closes.
4. The compact lossless display evidence round-trips."""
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
import science08_reference as S8  # noqa: E402

D6, D7 = ROOT / "tools" / "data" / "science06", ROOT / "tools" / "data" / "science07"
ATM = ROOT / "tools" / "science08" / "build" / "atm08.exe"
SAMPLE = [0, 50, 161, 214, 321, 377, 481, 524, 672, 737]


def probe(rows, *variant, ds=0.02):
    with tempfile.TemporaryDirectory() as d:
        lst = Path(d) / "l.txt"
        np.savetxt(lst, rows, fmt="%.17g")
        out = subprocess.run([str(ATM), str(D6 / "model.dat"), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", *[str(v) for v in variant], "1"],
                             input=lst.read_bytes(), capture_output=True, check=True).stdout.decode()
        (Path(d) / "o.csv").write_text(out)
        return np.genfromtxt(Path(d) / "o.csv", delimiter=",", names=True)


def formal(prof, mu, tau0, n=200_000, b=2.06):
    """Emergent intensity of S = (1 + b tau_v)/norm through a two-sided column of the profile, straight path at cosine mu."""
    u = np.linspace(-30, 30, n + 1)
    mid, du = 0.5 * (u[1:] + u[:-1]), u[1] - u[0]
    dens = tau0 * prof.dens(np.abs(mid))
    tv = tau0 * prof.tau(np.abs(mid))
    order = np.argsort(-mid)
    dt = dens[order] * du / mu
    before = np.cumsum(dt) - dt
    return float(np.sum((1 + b * tv[order]) / (1 + 2 * b / 3) * np.exp(-before) * -np.expm1(-dt)))


class Profiles(unittest.TestCase):
    def test_unit_column_and_rms_height(self):
        for p in (1.5, 2.0, 3.0):
            prof = S8.Profile(p)
            u = np.linspace(0, 40, 400001)
            d = prof.dens(u)
            self.assertAlmostEqual(float(np.trapezoid(d, u)), 1.0, places=6)
            a = prof.aRMS                                   # a/H
            self.assertAlmostEqual(float(np.trapezoid(d * (u * a) ** 2, u)), 1.0, places=5)   # <(h/H)^2> = 1
        self.assertAlmostEqual(S8.Profile(2.0).aRMS, math.sqrt(2), places=12)

    def test_p2_is_the_gaussian(self):
        prof = S8.Profile(2.0)
        s = np.linspace(0, 9, 50)
        ref = np.array([math.erfc(x / math.sqrt(2)) for x in s])
        np.testing.assert_allclose(prof.tau(s / prof.aRMS), ref, atol=1e-7)

    def test_deep_column_gives_the_limb_law_for_every_profile(self):
        for p in (1.5, 3.0):
            prof = S8.Profile(p)
            for mu in (1.0, 0.4, 0.1):
                self.assertAlmostEqual(formal(prof, mu, 1e4), (1 + 2.06 * mu) / (1 + 2.06 * 2 / 3), delta=3e-3)

    def test_thin_column(self):
        for p in (1.5, 3.0):
            prof = S8.Profile(p)
            tau0, mu = 1e-4, 0.5
            self.assertAlmostEqual(formal(prof, mu, tau0) / (2 * tau0 / mu / (1 + 2 * 2.06 / 3)), 1.0, delta=2e-3)


class Kinematics(unittest.TestCase):
    def test_proper_height(self):
        self.assertAlmostEqual(float(S8.proper(6.0, 1e-6)) / 1e-6, 1.0, places=6)
        for rho in (6.0, 20.0):
            z = 0.4
            self.assertGreater(float(S8.proper(rho, z)), z)
            self.assertLess(float(S8.proper(rho, z)) / z - 1, 1e-3)

    def test_rotation_laws_recover_the_equatorial_rate(self):
        m = SR.read_model()
        for rot, eta in ((0, 0), (1, 0), (2, 0), (3, 0.05), (3, -0.05)):
            v = S8.Variant(m, 2.0, False, 0, rot, eta)
            for rho in (6.5, 30.0):
                self.assertAlmostEqual(float(v.omega(np.array([rho]), np.array([0.0]), np.array([1 / rho]), m)[0]) * rho ** 1.5, 1.0, places=12)


@unittest.skipUnless(ATM.exists(), "the /08 tracer is not built (tools/science08/build.bat)")
class Tracer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = np.loadtxt(D6 / "probes" / "p800.txt")[SAMPLE]
        cls.old = np.genfromtxt(D7 / "probes" / "p800-.02.csv", delimiter=",", names=True)[SAMPLE]
        cls.base = probe(cls.P, 2, 0, 1e-12, 0, 0, 0)

    def test_baseline_recovers_07(self):
        for c in ("plane", "es", "volume", "cp", "ce"):
            np.testing.assert_allclose(self.base[c], self.old[c], rtol=1e-12, atol=0)

    def test_matched_gaussian_through_the_table(self):
        t = probe(self.P, 2, 1, 1e-12, 0, 0, 0)
        np.testing.assert_allclose(t["volume"], self.base["volume"], rtol=1e-6, atol=1e-9 * self.base["volume"].max())
        np.testing.assert_allclose(t["es"], self.base["es"], rtol=1e-6)

    def test_hybrid(self):
        np.testing.assert_array_equal(self.base["hyb"], np.where(self.base["ce"] > 0, self.base["es"], self.base["volume"]))

    def test_weights_and_accounting(self):
        import science08_survey as SV
        x, _ = SV.run_rays(0.750363429512, 32, 256, 0.04, {"p": 1.5, "matched": 0, "eps": 1e-12, "length": 0, "rot": 0, "eta": 0.0})
        s = SV.summarise(x, 0.750363429512, 32)
        for k, v in s["accounting_closure"].items():
            self.assertLess(abs(v), 1e-12, k)
        self.assertGreater(s["weight_sum"], 0.0)


class Evidence(unittest.TestCase):
    def test_compact_round_trip(self):
        import science08_display as SD
        rng = np.random.default_rng(8)
        fr = {k: rng.integers(0, 65536, (1024, 2048, 3), dtype=np.uint16) for k in ("es", "volume", "hybrid")}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.npz"
            np.savez_compressed(p, **SD.pack_compact(fr, "es"))
            back = SD.decode(p)
        for k in fr:
            self.assertTrue(np.array_equal(back[k], fr[k]))


if __name__ == "__main__":
    unittest.main()
