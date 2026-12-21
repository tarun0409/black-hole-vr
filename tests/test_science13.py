"""SCIENCE-01/13: opacities, the finite scattering atmosphere and the spectral film tools (CPU).

1. Opacities: the grey Kramers coefficient in SI equals 6.4e22 rho T^-3.5 cm^2/g converted; the free-free coefficient matches a hand-computed
   cgs value and has the Rayleigh-Jeans low-frequency limit alpha ~ nu^-2.
2. Transfer: pure isothermal absorption through both halves gives B (1 - exp(-2 tau/u)); a linear source gives a + b u exactly; the conservative
   isotropic Milne problem matches tools/science07_milne.py and conserves the flux; in pure scattering with a deep flux the flux moment is
   constant with depth.
3. Reviewer table: at 14.14945 r_g the grey bolometric F/F0 and the 550 nm ratios of f70-C1 reproduce within the measured convergence.
4. Tracer (when built): without mapx the /13 tracer reproduces the /12 tracer bit for bit in rays mode.
5. Clarifications: the skin70 against skinmu comparison reproduces from the /12 outputs when present.
"""
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402

D6 = ROOT / "tools" / "data" / "science06"
ATM12 = ROOT / "tools" / "science12" / "build" / "atm12.exe"
ATM13 = ROOT / "tools" / "science13" / "build" / "atm13.exe"
S12 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "12"


class Opacity(unittest.TestCase):
    def test_kramers_units(self):
        rho, T = 1e-6, 3e4                                            # kg m^-3, K
        cgs = 6.4e22 * (rho * 1e-3) * T ** -3.5                       # cm^2/g
        self.assertAlmostEqual(A.kramers(rho, T) / (cgs * 0.1), 1.0, places=12)

    def test_free_free(self):
        rho, T, nu = 1e-6, 3e4, 5e14
        rc, mp = rho * 1e-3, A.MP * 1e3
        alpha = 3.7e8 * T ** -0.5 * (0.85 * rc / mp) * (rc / mp) * nu ** -3 * (1 - math.exp(-A.H_PL * nu / (A.KB * T)))
        self.assertAlmostEqual(float(A.kappa_ff(nu, rho, T)) / (alpha / rc * 0.1), 1.0, places=12)
        lo = np.array([1e10, 2e10])                                   # h nu << kT: alpha ~ nu^-2
        k = A.kappa_ff(lo, rho, T)
        self.assertAlmostEqual(math.log(k[1] / k[0]) / math.log(2), -2.0, places=4)


class Transfer(unittest.TestCase):
    def test_absorption(self):
        u = np.array([0.1, 0.5, 1.0])
        for tm in (0.3, 3.0):
            m = np.concatenate([[0.0], np.geomspace(1e-6, tm, 300)])
            sol = A.solve(m, np.ones((1, m.size)), np.ones((1, m.size)), nmu=8, kes=0.0)
            np.testing.assert_allclose(A.formal(sol, u)[0], 1 - np.exp(-2 * tm / u), rtol=1e-12)

    def test_linear_source(self):
        tt = np.concatenate([[0.0], np.geomspace(1e-7, 200.0, 3000)])
        I = A.formal({"tau": tt[None, :], "S": (1 + 2.06 * tt)[None, :]}, np.array([0.05, 0.5, 1.0]), mirror=False)[0]
        np.testing.assert_allclose(I, 1 + 2.06 * np.array([0.05, 0.5, 1.0]), rtol=1e-10)

    def test_milne(self):
        import science07_milne as M7
        m = np.concatenate([[0.0], np.geomspace(1e-6, 2e3, 700)])
        sol = A.solve(m, np.zeros((1, m.size)), np.zeros((1, m.size)), nmu=24, kes=1.0, bottom="diffusion", Hdeep=1 / (4 * math.pi))
        I = A.formal(sol, sol["mu"], mirror=False)[0]
        flux = 2 * math.pi * (I * sol["mu"] * sol["w"]).sum()
        self.assertAlmostEqual(flux, 1.0, places=4)
        law = M7.law("isotropic", m=24)
        f = I / (2 * (I * sol["mu"] * sol["w"]).sum())
        ref = np.interp(sol["mu"], np.asarray(law["mu"]), np.asarray(law["f"]))
        self.assertLess(np.max(np.abs(f / ref - 1)), 1e-4)
        H = A.flux_depth(sol)[0]
        self.assertLess(np.max(np.abs(4 * math.pi * H[5:-5] - 1)), 2e-3)  # constant flux in pure scattering


class Coverage(unittest.TestCase):
    def test_doppler_range(self):
        """The band tables must cover the film's Doppler factors (g reaches 8.63 at the last frame, N = 768) and the emitted wavelengths
        830 nm x g; the first /13 pass stopped at g = 4 and 5000 nm and clamped about two thirds of the last frame's E light."""
        import science13_source as SO
        g_film = 8.63
        self.assertGreater(math.exp(SO.LNG[-1]), 1.25 * g_film)
        self.assertGreater(SO.LAM_EM[-1], 830.0 * 1.25 * g_film)
        self.assertLess(SO.LAM_EM[0], 360.0 * 0.3)


class Review(unittest.TestCase):
    def test_f70_table(self):
        st = A.structure("f70", 1.0, row=60, n=3000)
        self.assertAlmostEqual(A.depths(st)["midplane"]["tau_eff_local"], 22.7620, places=2)
        self.assertLess(abs(A.grey_bolometric(st)[0] / 0.981322 - 1), 2e-3)
        self.assertLess(abs(A.flux_550(st, "grey")[0] / 0.108824 - 1), 2e-3)
        self.assertLess(abs(A.flux_550(st, "ff")[0] / 0.534599 - 1), 2e-3)


def rays(exe, opts, R=0.750363429512, N=24):
    model = D6 / "model.dat"
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([str(exe), str(model), "rays", str(N), "1024", "0.0125", "0", "0", "2.06", "0.5", "2", "0", "1e-12", "0", "0", "0.0", "1", *opts],
                           input=(repr(R) + "\n").encode(), capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode())
        return np.frombuffer(r.stdout, "<f8")


@unittest.skipUnless(ATM12.exists() and ATM13.exists(), "build tools/science12 and tools/science13 first")
class Tracer(unittest.TestCase):
    def test_defaults_are_12(self):
        a, b = rays(ATM12, ()), rays(ATM13, ())
        np.testing.assert_array_equal(a, b)


@unittest.skipUnless((S12 / "analysis" / "compact-rgb16-last.npz").exists(), "the /12 outputs are local only")
class Clarifications(unittest.TestCase):
    def test_skin_skinmu(self):
        import science13_clarifications as CL
        with tempfile.TemporaryDirectory() as d:
            r = CL.main(Path(d) / "c.json")
        s = r["skin_vs_skinmu_C0.1_last"]
        self.assertAlmostEqual(s["dE/P_points"], -9.239, places=3)
        self.assertAlmostEqual(s["dV/P_points"], -0.832, places=3)
        self.assertAlmostEqual(s["images"]["last"]["es_skinmu_vs_es_skincr"]["over_10_percent"], 1.33406, places=4)
        self.assertAlmostEqual(s["images"]["last"]["volume_skinmu_vs_volume_skincr"]["over_10_percent"], 0.05837, places=4)
        self.assertEqual(r["f70_C1_vs_11_last"]["V_max_raw"], 32)


if __name__ == "__main__":
    unittest.main()
