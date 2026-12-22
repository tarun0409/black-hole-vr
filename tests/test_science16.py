"""SCIENCE-01/16: H/He ionisation, bound-free opacity, edge-aligned cells, the coupled column with changing electrons, and the V path (CPU).

1. Charge balance against an independent bisection; species and charge sums; neutral and fully ionised limits.
2. Cross-sections: exact H I threshold, zero below every threshold, helium fits against the hydrogenic scale at n = 3.
3. Kirchhoff: emissivity = net absorption x Planck, stimulated emission once; the recombination rate from the Milne relation.
4. Level truncation: 40, 60 and 120 levels agree; high levels are suppressed as the density rises; the partition sum stays finite where electrons vanish.
5. Model A is the /13-/15 opacity; on the /15 grid the exchange equals /15's; derivatives match finite differences.
6. Edge-aligned cells: every edge is a face; photon number, Bose equilibrium and the energy identity on unequal cells.
7. Spectra between edges: interpolation never crosses an edge; a jump survives with both sides exact.
8. A small coupled column with bound-free opacity: surface flux, layer balance, positive photons, the same photosphere from a hot and a cool start.
9. V reader: unit scattering and no absorption is the prescribed extinction; the flat-slab limit returns the emergent table (local tables).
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
import science15_compton as C15  # noqa: E402
import science16_column as C  # noqa: E402
import science16_ion as I  # noqa: E402

RHO = np.array([1e-9, 1e-6, 1e-4, 1e-2, 1e-6, 1e-6, 1e-3, 1e-7])
T = np.array([6e3, 7e3, 9e3, 1.2e4, 2.5e4, 6e4, 4e4, 5e5])


class Gas(unittest.TestCase):
    def test_charge_root(self):
        p = I.populations(RHO, T)
        N = p["N"]
        SH, S1, S2 = I.saha(T, p["UH"], 1.0, I.CHI_H), I.saha(T, p["U1"], p["U2"], I.CHI_HE1), I.saha(T, p["U2"], 1.0, I.CHI_HE2)
        for k in range(T.size):                                               # bisection on n_e itself, no shared code
            lo, hi = 0.0, 0.85 * N[k]
            for _ in range(200):
                e = 0.5 * (lo + hi)
                d = e * e + S1[k] * e + S1[k] * S2[k]
                f = 0.7 * N[k] * SH[k] / (e + SH[k]) + 0.075 * N[k] * (S1[k] * e + 2 * S1[k] * S2[k]) / d - e
                lo, hi = (e, hi) if f > 0 else (lo, e)
            self.assertAlmostEqual(p["ne"][k] / e, 1.0, delta=1e-9)
        self.assertLess(np.max(np.abs((p["HII"] + p["HeII"] + 2 * p["HeIII"]) / p["ne"] - 1)), 1e-9)
        self.assertLess(np.max(np.abs((p["HI"] + p["HII"]) / (0.7 * N) - 1)), 1e-12)
        self.assertLess(np.max(np.abs((p["HeI"] + p["HeII"] + p["HeIII"]) / (0.075 * N) - 1)), 1e-12)

    def test_limits(self):
        hot = I.populations(np.array([1e-9]), np.array([1e6]))
        self.assertAlmostEqual(float(hot["ne"][0] / (0.85 * hot["N"][0])), 1.0, delta=1e-6)
        self.assertAlmostEqual(float(I.particles(hot)[0]), 1.0, delta=1e-6)
        for t in (300.0, 1000.0, 3000.0):
            cold = I.populations(np.array([1e-6]), np.array([t]))
            self.assertTrue(all(np.isfinite(cold[k]).all() for k in ("ne", "HI", "HeI", "UH", "U1", "U2")))
            self.assertLess(float(cold["HII"][0] / cold["N"][0]), 1e-4)
            self.assertAlmostEqual(float(I.particles(cold)[0]), 0.775 / 1.625, delta=1e-3)

    def test_levels(self):
        nu = np.array([I.C_L / 550e-9, I.C_L / 2e-6])
        k = [I.Continuum(nu, I.Levels(n)).opacity(RHO[1:7], T[1:7], "C")[0] for n in (40, 60, 120)]
        self.assertLess(np.max(np.abs(k[1] / k[2] - 1)), 5e-3)
        self.assertLess(np.max(np.abs(k[0] / k[2] - 1)), 2e-2)
        w = I.occupation(np.arange(1, 61), np.array([1e10, 1e14, 1e17]), np.array([1e4, 1e4, 1e4]))
        self.assertTrue((np.diff(w[:, 1:], axis=1) <= 1e-12).all())           # higher levels are never more likely
        self.assertTrue((np.diff(w[:, 10:], axis=0) <= 0).all())              # nor denser gas
        self.assertGreater(w[2, 0], 0.999)
        self.assertLess(w[2, 19], 1e-3)


class Opacity(unittest.TestCase):
    def test_thresholds(self):
        self.assertAlmostEqual(float(I.sigma_h(1, np.array([I.NU_H * (1 + 1e-9)]))[0, 0]) / 6.304e-18, 1.0, delta=2e-3)
        for n in (1, 2, 3, 4, 5, 8):
            th = I.NU_H / n ** 2
            s = I.sigma_h(n, np.array([th * (1 - 1e-9), th * (1 + 1e-9)]))[0]
            self.assertEqual(s[0], 0.0)
            self.assertAlmostEqual(s[1] / (7.907e-18 * n), 1.0, delta=0.21)      # Kramers threshold value times the Gaunt factor (0.80 at n = 1)
        for _, _, _, th, _ in I.HE1:
            s = I.sigma_he1(np.array([th * (1 - 1e-6), th * (1 + 1e-6)]))
            j = [x[3] for x in I.HE1].index(th)
            self.assertEqual(s[j, 0], 0.0)
            self.assertGreater(s[j, 1], 1e-19)
        self.assertAlmostEqual(float(I.sigma_he1(np.array([I.HE1[0][3] * (1 + 1e-6)]))[0, 0]) / 7.4e-18, 1.0, delta=0.03)

    def test_kirchhoff(self):
        nu = np.geomspace(1e13, 1e16, 60)
        c = I.Continuum(nu)
        ka, kB, _, ku, _ = c.opacity(RHO[1:7], T[1:7], "D")
        B = A.planck_nu(nu[None], T[1:7, None])
        s = B > 1e-200
        self.assertLess(np.max(np.abs(kB[s] / (ka * B)[s] - 1)), 1e-10)
        x = I.H_PL * nu[None] / (I.KB * T[1:7, None])
        self.assertLess(np.max(np.abs(ka / (ku * -np.expm1(-x)) - 1)), 1e-12)

    def test_model_a(self):
        nu = np.geomspace(1e13, 1e16, 40)
        ka, _, kes, _, _ = I.Continuum(nu).opacity(RHO, T, "A")
        self.assertLess(np.max(np.abs(ka / A.kappa_ff(nu[None], RHO[:, None], T[:, None]) - 1)), 1e-12)
        self.assertLess(np.max(np.abs(kes / A.KAPPA_ES - 1)), 1e-15)
        hot = I.Continuum(nu).opacity(np.array([1e-8]), np.array([1e6]), "B")
        full = I.Continuum(nu).opacity(np.array([1e-8]), np.array([1e6]), "A")
        self.assertLess(np.max(np.abs(hot[0] / full[0] - 1)), 1e-5)

    def test_derivatives(self):
        c = I.Continuum(np.geomspace(2e13, 8e15, 30))
        ka, dka, kB, dkB, ks, dks, _ = c.derivatives(RHO[1:7], T[1:7], "D")
        e = 3e-5
        a, b = c.opacity(RHO[1:7], T[1:7] * (1 + e), "D"), c.opacity(RHO[1:7], T[1:7] * (1 - e), "D")
        t = T[1:7]
        for f, v, d in ((0, ka, dka), (1, kB, dkB)):
            fd = (a[f] - b[f]) / (2 * e)
            s = v > 1e-250
            self.assertLess(np.max(np.abs(fd - d * t[:, None])[s] / (np.abs(fd) + v)[s]), 1e-4)
        self.assertLess(np.max(np.abs((a[2] - b[2]) / (2 * e) - dks * t) / ks), 1e-4)


class Cells(unittest.TestCase):
    def setUp(self):
        self.k = C.KB * 26474 / C.H_PL
        self.f, self.nu, self.h, self.e = I.frequency_cells(1e-2 * self.k, 500 * self.k)

    def test_faces(self):
        for v in I.edges()[0]:
            if self.f[0] * 1.02 < v < self.f[-1] / 1.02:
                self.assertLess(np.min(np.abs(self.f / v - 1)), 1e-12)
        self.assertLessEqual(self.h.max(), 0.08 + 1e-12)
        self.assertAlmostEqual(self.h.sum(), math.log(self.f[-1] / self.f[0]), places=10)
        self.assertTrue(((self.nu > self.f[:-1]) & (self.nu < self.f[1:])).all())

    def test_exchange(self):
        y, h, ths = self.nu / self.k, self.h, 4.5e-6
        n = 0.3 * np.exp(-((np.log(y) - 1.5) / 0.7) ** 2) + 0.02 / np.expm1(y / 3)
        K, P = C.exchange(n, y, h, np.array(1.7), ths)
        self.assertLess(abs((y ** 3 * h * K).sum()) / (y ** 3 * h * np.abs(K)).sum(), 1e-12)
        E = (y ** 4 * h * K).sum()
        self.assertAlmostEqual(E / -(np.diff(y) * P).sum(), 1.0, delta=1e-10)       # the discrete energy identity
        exact, size = (ths * (y ** 4 * h * n * (4 * 1.7 - s * y * (1 + n))).sum() for s in (1, -1))
        self.assertLess(abs(E - exact) / size, 1.5e-2)
        for t, eta in ((1.0, 0.0), (0.3, 0.0), (40.0, 0.0), (2.0, 6.0)):
            n = 1 / np.expm1(np.minimum(y / t + eta, 700))
            K, _ = C.exchange(n, y, h, np.array(t), ths)
            self.assertLess(np.max(np.abs(K) / (ths * y * t * (n + 1e-300) / h ** 2 * (1 + y / t) + 1e-290)), 1e-10)

    def test_equal_cells_are_15(self):
        y = 1e-3 * np.exp(np.arange(160) * 0.08)
        n = 0.5 / np.expm1(y / 2) + 1e-6 * y
        a, b = C.exchange(n, y, np.full(y.size, 0.08), np.array(1.3), 4.5e-6, True), C15.exchange(n, y, np.array(1.3), 4.5e-6, True)
        for u, v in zip(a, b):
            self.assertLess(np.max(np.abs(u - v)) / np.max(np.abs(v)), 1e-9)


class Coupled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.st = A.structure(*BL.CASES["skin70-C0.1"], r=BL.R14, n=3000)

    def col(self, model):
        return C.Column(self.st, lambda mu, rho: np.ones_like(mu), model, grid=C15.depth_grid(self.st, per_decade=6, dense=12, dlnrho=0.4, mid=14), dlny=0.16, y_hi=5000.0)

    def test_two_starts(self):
        T = []
        for t in (4e4, 2e5):
            c = self.col("C")
            with np.errstate(all="ignore"):
                c.solve(np.maximum(c.T12, t), iters=60)
            self.assertTrue(c.converged)
            self.assertLess(abs(c.hist[-1]["Fs"] - 1), 1e-5)
            self.assertLess(c.hist[-1]["int_abs"], 1e-8)
            self.assertGreater(c.J.min(), 0)
            T.append(c.T)
        s = A.KAPPA_ES * c.m > 0.05
        self.assertLess(np.max(np.abs(np.log(T[0] / T[1]))[s]), 1e-2)

    def test_within(self):
        import science16_solve as S
        c = self.col("C")
        step = np.searchsorted(np.sort(c.edge), c.nu).astype(float)
        ly = 0.3 * np.log(c.nu / 1e14) - 1.7 * step
        x = np.sort(np.concatenate([c.edge * (1 - 1e-7), c.edge * (1 + 1e-7), np.geomspace(c.nu[0], c.nu[-1], 50)]))
        want = 0.3 * np.log(x / 1e14) - 1.7 * np.searchsorted(np.sort(c.edge), x)
        self.assertLess(np.max(np.abs(S.within(c, ly[None], x)[0] - want)), 1e-9)


class Acceptance(unittest.TestCase):
    def entry(self, **k):
        d = {"converged": True, "start": "warm9", "tried": [{"start": "warm9", "dlnT": 1e-7}], "field_recheck": 1e-7, "int_abs_residual/F0": 1e-8, "surface_flux/F0-1": 0.0, "emergent_formal/F0-1": 0.0, "depth_flux_error/F0": 0.0}
        return d | k

    def test_failures(self):
        import science16_tables as T
        self.assertEqual(T.failures(self.entry()), [])
        self.assertEqual(T.failures(self.entry(converged=False)), [])                       # settled: only the full-step rule is missed
        self.assertEqual(T.failures(self.entry(converged=False, tried=[{"start": "warm9", "dlnT": 0.2}])), ["not converged"])
        self.assertEqual(T.failures(self.entry(converged=False, **{"int_abs_residual/F0": 1e-5})), ["not converged"])
        self.assertEqual(len(T.failures(self.entry(**{"emergent_formal/F0-1": -0.0011}))), 1)     # a settled or accepted state still has to meet the flux targets
        self.assertEqual(len(T.failures(self.entry(**{"depth_flux_error/F0": float("nan")}))), 1)

    def test_run(self):
        import science16_tables as T
        r = [6.0, 9.0, 13.0, 15.0, 30.0, 60.0]
        self.assertEqual(T.run(r, [1, 0, 1, 1, 1, 0]), [13.0, 30.0])                       # stops at the first failed radius on each side
        self.assertIsNone(T.run(r, [1, 1, 0, 1, 1, 1]))


    def test_spikes(self):
        import science16_tables as T
        lam = np.sort(np.concatenate([np.geomspace(100, 8000, 60), [364.6, 364.6 * (1 + 1e-6)]]))
        k = int(np.searchsorted(lam, 364.6))
        y = (lam / 500) ** -2.0 * np.where(np.arange(lam.size) > k, 1.3, 1.0)               # a power law with a jump at the edge is clean on both sides
        self.assertLess(T.spikes(lam, y[:, None]).max(), 1e-9)
        for j in (k, k + 1, 20):
            w = y.copy()
            w[j] *= 1.1
            self.assertGreater(T.spikes(lam, w[:, None])[j], 0.09)


TAB = ROOT / "renders/refinements/SCIENCE-01/16/source/uniform-C/skin70-C0.1.npz"


@unittest.skipUnless(TAB.exists(), "the source tables are local only")
class Path16(unittest.TestCase):
    def test_slab(self):
        import science16_vray as V
        r = np.load(TAB)["main_r"]
        for x in (6.6, 14.768, 50.3):
            e = V.slab(TAB, int(np.argmin(abs(r - x))), 0.5)
            self.assertLess(max(abs(q) for v in e.values() for q in v), 1.5e-2)

    def test_scan(self):
        import tempfile

        import science16_tables as T
        with tempfile.TemporaryDirectory() as t:
            s = T.scan(t)
        self.assertEqual(s["invalid_cells_in_the_film_range"], 0)
        self.assertLess(s["largest_spike_in_them"], 0.03)

    def test_reader(self):
        import science16_vray as V
        s = V.Source(TAB)
        r, tv = np.array([7.0, 14.0, 60.0]), np.array([0.01, 1.0, 5.0])
        s.lnk[:], s.es[:] = -690.0, 1.0
        x, e = s.extinction(r, tv, np.full((3, s.obs.size), 550.0))
        self.assertLess(np.max(np.abs(x - 1)), 1e-12)
        self.assertLess(np.max(np.abs(e - 1)), 1e-12)


if __name__ == "__main__":
    unittest.main()
