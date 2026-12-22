"""SCIENCE-01/15: the conservative Compton exchange, the coupled atmosphere and the converged V path (CPU).

1. Photon number: sum y^2 dy K telescopes to rounding for an arbitrary spectrum; energy equals the analytic moment with second-order convergence.
2. Equilibrium: K vanishes for Planck and for Bose-Einstein spectra at the gas temperature, also on a coarse grid.
3. Drift: dilute narrow lines gain energy below 4 k T and lose it above, at the rate 4 theta_e - h nu/m_e c^2 per scattering.
4. The derivatives used by Newton match finite differences.
5. Relaxation in a closed box conserves photons near rounding, stays positive and ends in the Bose-Einstein state with that photon number and energy.
6. lam = 0 reproduces the /14 transfer solver's field; the coupled solution closes the surface flux identically and balances every layer.
7. The adaptive V path agrees with the cached tracer where the /14 uniform path did not (when the local ray files exist).
8. The prescribed source passed through the table reader of the V integrator returns its exact ray integral (the /13-/14 reading lost 0.3-0.7%).
"""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science14_balance as BL  # noqa: E402
import science15_compton as C  # noqa: E402

THS = 4.5e-6


def grid(h=0.08, lo=1e-3, hi=500.0):
    return lo * np.exp(np.arange(int(math.log(hi / lo) / h) + 1) * h)


def sums(y, K):
    h = math.log(y[1] / y[0])
    return (y ** 3 * h * K).sum(-1), (y ** 4 * h * K).sum(-1)


class Exchange(unittest.TestCase):
    def test_number_and_energy(self):
        err = []
        for h in (0.08, 0.04, 0.02):
            y = grid(h)
            n = 0.3 * np.exp(-((np.log(y) - 1.5) / 0.7) ** 2) + 0.02 / np.expm1(y / 3)
            K, P = C.exchange(n, y, np.array(1.7), THS)
            N, E = sums(y, K)
            gross = (y ** 3 * h * np.abs(K)).sum()
            self.assertLess(abs(N) / gross, 1e-12)
            exact = THS * (y ** 4 * h * n * (4 * 1.7 - y * (1 + n))).sum()                 # int y^3 K dy = th* int y^3 n (4 t - y (1 + n)) dy
            size = THS * (y ** 4 * h * n * (4 * 1.7 + y * (1 + n))).sum()                 # gross cooling plus heating (the net nearly cancels)
            err.append(abs(E - exact) / size)
        self.assertLess(err[0], 1.5e-2)
        self.assertLess(err[2], err[0] / 14)

    def test_equilibrium(self):
        for h in (0.08, 0.4):
            y = grid(h)
            for t, eta in ((1.0, 0.0), (0.3, 0.0), (40.0, 0.0), (2.0, 0.5), (2.0, 6.0)):
                n = 1 / np.expm1(np.minimum(y / t + eta, 700))
                K, _ = C.exchange(n, y, np.array(t), THS)
                gross = THS * y * t * (n + 1e-300) / h ** 2
                self.assertLess(np.max(np.abs(K) / (gross * (1 + y / t) + 1e-290)), 1e-10)

    def test_drift(self):
        y = grid(0.01, 1e-2, 1e3)
        for y0, t in ((1.0, 2.0), (4.0, 2.0), (30.0, 2.0)):
            n = 1e-9 * np.exp(-((np.log(y / y0)) / 0.05) ** 2)
            K, _ = C.exchange(n, y, np.array(t), THS)
            N, E = sums(y, K)
            rate = E / (y ** 4 * 0.01 * n).sum() / THS
            mean = (y ** 5 * 0.01 * n).sum() / (y ** 4 * 0.01 * n).sum()
            self.assertAlmostEqual(rate / (4 * t - mean), 1.0, delta=2e-3)
            self.assertEqual(np.sign(rate), np.sign(4 * t - mean))

    def test_derivatives(self):
        y = grid(0.2)
        n = 0.5 / np.expm1(y / 2) + 1e-6 * y
        t = np.array(1.3)
        K, _, L, D, U, DT = C.exchange(n, y, t, THS, True)
        rng = np.random.default_rng(0)
        d = n * rng.normal(size=n.size)
        e = 1e-6
        fd = (C.exchange(n + e * d, y, t, THS)[0] - C.exchange(n - e * d, y, t, THS)[0]) / (2 * e)
        an = D * d
        an[1:] += L[1:] * d[:-1]
        an[:-1] += U[:-1] * d[1:]
        self.assertLess(np.max(np.abs(fd - an) / (np.abs(an) + 1e-6 * np.abs(D * d) + 1e-300)), 1e-4)
        fd = (C.exchange(n, y, t * (1 + e), THS)[0] - C.exchange(n, y, t * (1 - e), THS)[0]) / (2 * e * t)
        self.assertLess(np.max(np.abs(fd - DT)) / np.max(np.abs(DT)), 1e-5)

    def test_closed_box(self):
        """Implicit relaxation at fixed electron temperature: photons conserved, positive, Bose-Einstein end state."""
        y = grid(0.08, 1e-3, 300.0)
        h, F = 0.08, y.size
        n0 = 0.05 * np.exp(-((np.log(y) - 0.5) / 0.4) ** 2)
        n, t = n0.copy(), np.array(1.5)
        for step in np.geomspace(1e2, 1e8, 60):                                          # step in scatterings (backward Euler, Newton)
            old = n.copy()
            for _ in range(40):
                K, _, L, D, U, _ = C.exchange(n, y, t, THS, True)
                M = np.diag(1 - step * D) - step * (np.diag(L[1:], -1) + np.diag(U[:-1], 1))
                s = np.maximum(n, 1e-250)
                d = np.linalg.solve(M * s, old + step * K - n) * s
                n = np.where(n + d > 0, n + d, 0.1 * n)
                if np.max(np.abs(d) / s) < 1e-12:
                    break
        vol = y ** 3 * h
        self.assertGreater(n.min(), 0)
        self.assertLess(abs((vol * n).sum() / (vol * n0).sum() - 1), 1e-9)
        eta = np.log1p(1 / n) - y / t
        sel = (y > 0.01) & (y < 60)
        self.assertLess(np.ptp(eta[sel]), 1e-6)


class Coupled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.st = A.structure(*BL.CASES["skin70-C0.1"], r=BL.R14, n=3000)

    def col(self, w, **k):
        g = C.depth_grid(self.st, per_decade=6, dense=12, dlnrho=0.4, mid=14)
        return C.Column(self.st, w, grid=g, dlny=0.16, **k)

    def test_coherent_field(self):
        """lam = 0 at fixed T against tools/science13_atmos.solve (a different discretisation) on the same nodes."""
        g = C.depth_grid(self.st, per_decade=16, dense=32)
        c = C.Column(self.st, lambda mu, rho: np.ones_like(mu), grid=g, y_lo=0.05, y_hi=30, dlny=0.4)
        J = c.coherent(c.T12)
        ka, _, _, _ = c.opacity(c.T12)
        ref = A.solve(c.m, ka.T, A.planck_nu(c.nu[:, None], c.T12[None, :]), nmu=8)["J"].T
        s = A.KAPPA_ES * c.m > 1e-3
        self.assertLess(np.max(np.abs(J[s] / ref[s] - 1)), 4e-3)

    def test_coupled_uniform(self):
        c = self.col(lambda mu, rho: np.ones_like(mu), y_hi=5000.0)
        c.solve(c.T12, 1.0, tol=3e-8, iters=25)
        self.assertLess(c.hist[-1]["dlnT"], 1e-6)
        self.assertTrue(c.hist[-1]["joint"])
        self.assertLess(abs(c.hist[-1]["Fs"] - 1), 1e-6)
        self.assertLess(c.hist[-1]["int_abs"], 1e-8)
        self.assertGreater(c.J.min(), 0)
        self.assertLess(c.T.max(), 1e7)


RAYS = ROOT / "renders/refinements/SCIENCE-01/14/cpu/rays/none-C1/last.npz"


@unittest.skipUnless(RAYS.exists(), "the traced rays are local only")
class Path15(unittest.TestCase):
    def test_none(self):
        import science13_film as FI
        import science15_vray as V15
        with np.load(RAYS) as z:
            tab = str(FI.TABLE["none-C1"])
            for i in (165291, 125047):
                a, p, V0 = float(z["alpha"][i]), float(z["psi"][i]), float(z["volume"][i])
                R = float(z["R"])
                new = V15.ray([], tab + ".dat", tab + ".vprof", R, a, p)["V_old"]
                self.assertLess(abs(new / V0 - 1), 5e-4)


@unittest.skipUnless(RAYS.exists() and (ROOT / "renders/refinements/SCIENCE-01/14/source/rho/none-C1.npz").exists(), "the traced rays and tables are local only")
class TableReading(unittest.TestCase):
    def test_prescribed_source_round_trip(self):
        import science13_film as FI
        import science15_vray as V15
        keep, V15.VR.SRC = V15.VR.SRC, ROOT / "renders/refinements/SCIENCE-01/14/source/rho"
        try:
            src = V15.Source("none-C1", control=True)
        finally:
            V15.VR.SRC = keep
        with np.load(RAYS) as z:
            tab, lit = str(FI.TABLE["none-C1"]), np.argsort(-z["w"] * z["volume"])[::4000][:8]
            for i in lit:
                o = V15.ray([src], tab + ".dat", tab + ".vprof", float(z["R"]), float(z["alpha"][i]), float(z["psi"][i]))
                self.assertLess(abs(o["V_new"][0] / o["V_old"] - 1), 6e-4)


if __name__ == "__main__":
    unittest.main()
