"""SCIENCE-01/14: the analytic free-free emissivity, the feasibility bound, the thermal-balance solver and the review clarifications (CPU).

1. Emissivity: 4 pi int kappa_ff B dnu = A rho sqrt(T) with A = 4.3401708e13 (SI), numerically to 1e-7.
2. Quadrature: the Simpson ln-nu grid integrates the Planck function to sigma T^4 / pi within 1e-6 at T_eff, and its upper edge grows with
   the column's own bound T_min = (q/(A rho))^2.
3. Linearisation: the fixed-J derivative of (cooling - absorption) used by the temperature correction matches a finite difference.
4. Feasibility at 14.14945 r_g reproduces the reviewer's independent checks (skin70-C0.1 above tau_es 0.0101, mass 4.24e-5; skinmu-C0.1
   two intervals, mass 0.00269, T_min(0.3) = 3.44e6 K; moved power 0.00520 and 0.00333 for the rho control).
5. Balance: f70-C1 at 14.14945 r_g with both controls closes F_surface/F0 within 1e-3 and the depth flux within 3e-3 F0, with every layer in
   local balance to 1e-2; iteration 0 (the /13 fixed temperature) reproduces the refined fixed-T flux 1.3949.
6. Compton diagnostic: the exchange vanishes for a Planck field at the gas temperature and changes sign about it.
7. The memoised ray set-up of the V sampler gives the same V as the /13 integrator (when the tables exist).
8. Clarifications: the /13 depth survey's emitted-550 nm and 2 um thermalisation depths match the review table (when the /13 outputs exist).
"""
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science14_balance as BL  # noqa: E402
import science14_rt as RT  # noqa: E402

S13 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "13"


class Emissivity(unittest.TestCase):
    def test_A(self):
        self.assertAlmostEqual(BL.A_FF / 4.3401708e13, 1.0, places=7)
        for rho, T in ((1e-6, 3e4), (1e-9, 1e6), (1e-3, 5e3)):
            self.assertAlmostEqual(BL.check_A(rho, T), 1.0, places=6)


class Quadrature(unittest.TestCase):
    def test_planck(self):
        T = 26473.9
        nu, wn = RT.freq_grid(T)
        self.assertAlmostEqual(float((wn * A.planck_nu(nu, T)).sum()) / (A.SB * T ** 4 / math.pi), 1.0, places=6)

    def test_derivative(self):
        rho = np.array([1e-7, 1e-5])
        T = np.array([2e4, 8e4])
        nu, wn = RT.freq_grid(3e4)
        J = 0.5 * A.planck_nu(nu[:, None], np.array([2.5e4, 7e4])[None, :])
        _, _, Em, Ab, D = RT.emis_abs(nu, wn, rho, T, J)
        h = 1e-4
        _, _, Em2, Ab2, _ = RT.emis_abs(nu, wn, rho, T * (1 + h), J)
        fd = ((Em2 - Ab2) - (Em - Ab)) / (T * h)
        np.testing.assert_allclose(D, fd, rtol=2e-3)


class Feasibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.st = {c: A.structure(*BL.CASES[c], r=BL.R14, n=3000) for c in ("skin70-C0.1", "skinmu-C0.1")}

    def test_skin70(self):
        f, _ = BL.feasibility(self.st["skin70-C0.1"], "uniform")
        lv = f["levels"]["1e+06"]
        self.assertAlmostEqual(f["q0_W_per_kg"] / 3.9505e6, 1.0, places=3)
        self.assertEqual(len(lv["tau_es_intervals"]), 1)
        self.assertAlmostEqual(lv["tau_es_intervals"][0][1], 0.01016, delta=0.0005)
        self.assertAlmostEqual(lv["mass_fraction"] / 4.24e-5, 1.0, delta=0.02)
        self.assertAlmostEqual(BL.feasibility(self.st["skin70-C0.1"], "rho")[0]["moved_fraction"], 0.00520, delta=5e-5)

    def test_skinmu(self):
        f, _ = BL.feasibility(self.st["skinmu-C0.1"], "uniform")
        lv = f["levels"]["1e+06"]
        self.assertEqual(len(lv["tau_es_intervals"]), 2)
        self.assertAlmostEqual(lv["tau_es_intervals"][1][0], 0.10338, delta=0.002)
        self.assertAlmostEqual(lv["tau_es_intervals"][1][1], 0.72541, delta=0.006)
        self.assertAlmostEqual(lv["mass_fraction"] / 0.00269, 1.0, delta=0.01)
        self.assertAlmostEqual(f["Tmin_at_tau_es_0.3"] / 3.44e6, 1.0, delta=0.01)
        self.assertAlmostEqual(BL.feasibility(self.st["skinmu-C0.1"], "rho")[0]["moved_fraction"], 0.00333, delta=5e-5)

    def test_grid_reaches_bound(self):
        st = self.st["skinmu-C0.1"]
        o = RT.solve_balance(st, "rho", iters=0)
        self.assertGreaterEqual(o["freq_hi"] * st["Teff"], 30 * min(max(o["T_bound_max"], 1e5), 1e8) * 0.999)


class Compton(unittest.TestCase):
    def test_equilibrium(self):
        import science14_checks as CK
        nu, wn = RT.freq_grid(26473.9)
        T = np.array([2e4, 6e4, 2e5])
        J = A.planck_nu(nu[:, None], T[None, :])
        C, TC, Jb = CK.compton(nu, wn, J, T)
        np.testing.assert_allclose(TC, T, rtol=1e-5)
        gross = A.KAPPA_ES * 4 * T / BL.T_REL * Jb
        self.assertLess(np.max(np.abs(C / gross)), 1e-5)
        np.testing.assert_allclose(CK.compton(nu, wn, J, 2 * T)[0] / gross, 1.0, rtol=1e-4)


S14 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "14"


@unittest.skipUnless((S14 / "source" / "rho" / "skin70-C0.1.npz").exists(), "the /14 tables are local only")
class RayCache(unittest.TestCase):
    def test_identical(self):
        import science13_film as FI
        import science13_vray as VR
        import science14_film as F
        old, saved = VR.SRC, (VR.SR.Light, VR.ST.read_table, VR.R10.setup, VR.R12.anchored)
        try:
            VR.SRC = S14 / "source" / "rho"
            src, tab = VR.Source("skin70-C0.1"), str(FI.TABLE["skin70-C0.1"])
            with np.load(S14 / "cpu" / "rays" / "skin70-C0.1" / "horizon.npz") as z:
                k = np.argsort(-z["w"] * z["volume"])[[0, 5000, 20000]]
                picks = [(float(z["alpha"][i]), float(z["psi"][i])) for i in k]
            f = lambda: [VR.ray(src, tab + ".dat", tab + ".vprof", 2.0, a, p, samples=2048) for a, p in picks]
            a = f()
            F.cache_ray_setup()
            self.assertEqual(a, f())
            self.assertEqual(a, f())
            self.assertGreater(max(x["V_old"] for x in a), 0)
        finally:
            VR.SRC = old
            VR.SR.Light, VR.ST.read_table, VR.R10.setup, VR.R12.anchored = saved
            F._CACHED = False


class Balance(unittest.TestCase):
    def test_f70(self):
        st = A.structure("f70", 1.0, r=BL.R14, n=3000)
        for law in ("rho", "ramp"):
            o = RT.solve_balance(st, law, iters=300)
            h = o["hist"][-1]
            self.assertLess(abs(h["Fsurf/F0"] - 1), 1e-3)
            self.assertLess(h["max_depth_err"], 3e-3)
            self.assertLess(h["max_local_rel"], 1e-2)
            self.assertLess(abs(o["Fbol_formal"] / o["F0"] - 1), 2e-3)
            self.assertAlmostEqual(o["hist"][0]["Fsurf/F0"], 1.3949, delta=2e-3)


@unittest.skipUnless((S13 / "depths" / "depths.json").exists(), "the /13 outputs are local only")
class Clarifications(unittest.TestCase):
    def test_depths(self):
        d = json.loads((S13 / "depths" / "depths.json").read_text(encoding="utf-8"))
        ref = {"C1/none": (1.6884, 0.4671), "C1/f70": (2.2862, 0.6532), "C0.1/skin70-t10": (9.0837, 1.6226), "C0.1/skin70-mu": (5.1446, 2.5624),
               "C0.04/f70": (4.1053, 1.0134)}
        for k, (a, b) in ref.items():
            e = [x for x in d[k] if abs(x["r"] - BL.R14) < 1e-3][0]
            self.assertAlmostEqual(e["ff"]["550nm"]["unity"]["tau_es"], a, delta=2e-4)
            self.assertAlmostEqual(e["ff"]["2000nm"]["unity"]["tau_es"], b, delta=2e-4)


if __name__ == "__main__":
    unittest.main()
