"""SCIENCE-01/10: force check, grey hydrostatic vertical structure, tabulated profiles in the tracer, /09 corrections (CPU).

1. Force check: the analytic and numerical support deficits agree and fall in 0.3703-0.3727 at the rows nearest 8, 10, 14, 16, 20, 30 and
   40 r_g; the one-zone recomputation reproduces the model table's H and tau0 there.
2. Solver: the isothermal gas-only problem (radiation off) gives the analytic Gaussian; the column ends at the midplane with zero height and
   zero force there; the force balance holds on the returned arrays; the second method (shooting from the midplane in height) gives the
   same depth-one height and RMS height; the solution converges under mesh and top-boundary refinement.
3. Tables: the tabulated Gaussian is erfc to table accuracy, its depth-one heights equal the /09 model table's, and g and k are consistent.
4. Tracer (when built, tools/science10/build.bat): without vprof the /10 tracer reproduces the /09 tracer bit for bit; the tabulated Gaussian
   reproduces it to 1e-6; vprof refuses a non-Gaussian exponent; on a solved table the tracer agrees with the independent reference.
5. Corrections: the /09 combined-taper maxima, interaction and radial shares reproduce when the /09 outputs are present.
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
import science10_structure as ST  # noqa: E402
import science10_vertical as V  # noqa: E402

D6 = ROOT / "tools" / "data" / "science06"
ATM10 = ROOT / "tools" / "science10" / "build" / "atm10.exe"
ATM9 = ROOT / "tools" / "science09" / "build" / "atm09.exe"
S9 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "09"


def probe(rows, model, exe, opts=(), ds=0.02, p=2):
    with tempfile.TemporaryDirectory() as d:
        lst = Path(d) / "l.txt"
        np.savetxt(lst, rows, fmt="%.17g")
        r = subprocess.run([str(exe), str(model), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", str(p), "0", "1e-12", "0", "0", "0", "1", *opts],
                           input=lst.read_bytes(), capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode())
        (Path(d) / "o.csv").write_text(r.stdout.decode())
        return np.genfromtxt(Path(d) / "o.csv", delimiter=",", names=True)


def seven():
    rows = V.model_rows()
    idx = V.nearest_rows(rows)
    return rows, idx, V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2])


class ForceCheck(unittest.TestCase):
    def test_deficit(self):
        rows, idx, a = seven()
        fc = V.force_check(a, n=20001)
        np.testing.assert_allclose(fc["deficit"], fc["deficit_num"], rtol=0, atol=2e-6)
        self.assertTrue(np.all((fc["deficit"] > 0.3703) & (fc["deficit"] < 0.3727)), fc["deficit"])

    def test_one_zone_inputs(self):
        import light02_scenario as LS
        rows, idx, a = seven()
        for j in range(len(idx)):
            v = LS.vertical(V.M_SUN, float(a["r"][j]), float(a["F0"][j]))[-1]
            self.assertAlmostEqual(v["H_over_r"] * a["r"][j] / a["H_rg"][j], 1.0, places=9)
            self.assertAlmostEqual(v["tau_es"] / a["tau0"][j], 1.0, places=9)


class Solver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.idx, cls.a = seven()
        cls.s = V.solve(cls.a, n=3000, iters=60)

    def test_isothermal_gaussian(self):
        s = V.solve(self.a, radiation=False, isothermal=3e4, n=3000, iters=60)
        for j in range(len(self.idx)):
            sub = {k: (v[j] if isinstance(v, np.ndarray) else v) for k, v in self.a.items()}
            e = float(V.eps_of(sub, 0.5, isothermal=3e4))
            mu, z = s["mu"][:, j], s["zeta"][:, j]
            an = np.array([math.erfc(x / math.sqrt(2 * e)) for x in z])
            sel = mu > 1e-8
            self.assertLess(np.max(np.abs(mu[sel] / an[sel] - 1)), 1e-8)

    def test_boundaries_and_balance(self):
        s = self.s
        self.assertFalse(s["failed"].any() or s["unsupported"].any())
        f, _ = V.heating("linear")
        for j in range(len(self.idx)):
            mu, z, P = s["mu"][:, j], s["zeta"][:, j], s["P"][:, j]
            self.assertEqual(mu[-1], 1.0)
            self.assertLess(abs(z[-1]), 1e-6)
            dP = np.gradient(P, mu)
            sel = (mu > 1e-6) & (mu < 1 - 1e-6)
            self.assertLess(np.max(np.abs(dP[sel] - (z[sel] - s["gamma"][j] * f(mu[sel])))), 1e-5)
            self.assertTrue(np.all(np.diff(z) < 0))                       # height falls monotonically with column

    def test_second_method(self):
        D = V.derived(self.s, self.a)
        for j in (0, 4):
            z = V.solve_z(self.a, j, n=40000, iters=50)
            mu, zz = z["mu"], z["zeta"]
            h1 = float(np.interp(math.log(1 / self.a["tau0"][j]), np.log(mu[::-1]), zz[::-1]))
            self.assertAlmostEqual(h1, D[j]["heights_over_H"]["1"], places=4)
            self.assertAlmostEqual(math.sqrt(-np.trapezoid(zz ** 2, mu)), D[j]["rms_over_H"], places=4)

    def test_convergence(self):
        a = self.s
        b = V.solve(self.a, n=6000, iters=60, tau_top=1e-12)
        Da, Db = V.derived(a, self.a), V.derived(b, self.a)
        for x, y in zip(Da, Db):
            self.assertLess(abs(x["heights_over_H"]["1"] - y["heights_over_H"]["1"]), 1e-6)
            self.assertLess(abs(x["rms_over_H"] - y["rms_over_H"]), 1e-5)


class Tables(unittest.TestCase):
    def test_gaussian_table(self):
        x = np.arange(0, 9, ST.DX)
        lg, lk = ST.gauss_shapes(x)
        self.assertLess(np.max(np.abs(np.exp(lg[:5]) - np.array([math.erfc(v / math.sqrt(2)) for v in x[:5]]))), 1e-15)
        k = np.exp(lk)
        tail = np.concatenate([np.cumsum(0.5 * (k[1:] + k[:-1])[::-1] * ST.DX)[::-1], [0.0]])
        g = np.exp(lg)
        sel = g > 1e-9
        self.assertLess(np.max(np.abs(tail[sel] / g[sel] - 1)), 1e-5)
        rows = V.model_rows()
        for j in (20, 80, 150):
            f = ST.face_of(lg, x, rows[j, 2]) * rows[j, 1]
            self.assertAlmostEqual(f / rows[j, 3], 1.0, places=6)


@unittest.skipUnless(ATM10.exists() and ATM9.exists(), "build tools/science09 and tools/science10 first")
class Tracer(unittest.TestCase):
    rows = np.array([[0.750363429512, a, q] for a in np.linspace(0.2, 1.4, 7) for q in np.linspace(0, 6.2, 7)] +
                    [[2.0, a, q] for a in (0.4, 0.9, 1.3) for q in (0.5, 2.5, 4.5)] + [[14.0, a, q] for a in (0.05, 0.1, 0.15) for q in (1.0, 3.0, 5.0)])

    def test_defaults_are_09(self):
        a = probe(self.rows, D6 / "model.dat", ATM9)
        b = probe(self.rows, D6 / "model.dat", ATM10)
        for c in a.dtype.names:
            np.testing.assert_array_equal(a[c], b[c], err_msg=c)

    def test_tabulated_gaussian(self):
        with tempfile.TemporaryDirectory() as d:
            ST.table(d, "g", gauss=True)
            a = probe(self.rows, D6 / "model.dat", ATM9)
            b = probe(self.rows, Path(d) / "g.dat", ATM10, ("vprof=" + str(Path(d) / "g.vprof"),))
            for c in ("plane", "es", "volume", "depth"):
                sel = np.abs(a[c]) > 1e-12 * np.abs(a[c]).max()
                self.assertLess(np.max(np.abs(b[c][sel] / a[c][sel] - 1)), 1e-6, c)
            np.testing.assert_array_equal(a["ce"], b["ce"])
            r = subprocess.run([str(ATM10), str(Path(d) / "g.dat"), "probe", "4", "1024", "0.02", "0", "0", "2.06", "0.5", "3", "0", "1e-12", "0", "0", "0",
                                "1", "vprof=" + str(Path(d) / "g.vprof")], input=b"0.75 0.5 1\n", capture_output=True)
            self.assertNotEqual(r.returncode, 0)                            # a tabulated profile needs p = 2, unmatched

    def test_solved_against_reference(self):
        import science06_reference as SR
        import science10_reference as R10
        with tempfile.TemporaryDirectory() as d:
            ST.table(d, "s", n=1500)
            vt = ST.read_table(Path(d) / "s.vprof")
            model, var = R10.setup(Path(d) / "s.dat", 2.0)
            light = SR.Light()
            rows = np.array([[0.750363429512, 0.6, 1.0], [0.750363429512, 1.2, 4.0], [2.0, 0.9, 2.5], [14.0, 0.1, 3.0]])
            t = probe(rows, Path(d) / "s.dat", ATM10, ("vprof=" + str(Path(d) / "s.vprof"), "vsplit=1"), ds=0.005)
            for i, (R, al, q) in enumerate(rows):
                r = R10.ray(model, light, var, R, al, q, samples=65536, vt=vt)
                self.assertEqual(bool(t["ce"][i] > 0), bool(r["coverES"] > 0))
                for c in ("es", "volume"):
                    if r[c] > 0:
                        self.assertLess(abs(t[c][i] / r[c] - 1), 5e-3, (c, i))


@unittest.skipUnless((S9 / "tables" / "state_integrals.json").exists(), "the /09 outputs are local only")
class Corrections(unittest.TestCase):
    def test_reproduce(self):
        import science10_corrections as C
        with tempfile.TemporaryDirectory() as d:
            r = C.main(Path(d) / "c.json")
        g = r["combined_taper_max"]
        self.assertEqual((g["gaussian"]["state"], round(g["gaussian"]["max"], 5)), ("1rg", 0.06016))
        self.assertEqual((g["p15"]["state"], round(g["p15"]["max"], 5)), ("1.25rg", 0.10081))
        self.assertEqual((g["p3"]["state"], round(g["p3"]["max"], 5)), ("last", 0.03532))
        self.assertAlmostEqual(g["gaussian"]["seven_checks"]["min"], 0.05564, places=5)
        self.assertAlmostEqual(g["gaussian"]["seven_checks"]["max"], 0.07239, places=5)
        self.assertAlmostEqual(abs(r["interaction_max"]["p15"]["value"]), 1.43e-5, delta=0.01e-5)
        self.assertAlmostEqual(r["display"]["value_percent"], 0.04224, places=5)
        self.assertAlmostEqual(r["radial"]["last"]["nohit_V_share_8_40"], 92.39, places=2)
        self.assertAlmostEqual(r["radial"]["last"]["net_share_8_40"], 83.46, places=2)
        self.assertAlmostEqual(r["radial"]["horizon"]["nohit_V_share_8_40"], 80.26, places=2)
        self.assertAlmostEqual(r["radial"]["horizon"]["net_share_8_40"], 83.66, places=2)
        self.assertEqual(r["survey"]["rays_per_state"], 768 ** 2)


if __name__ == "__main__":
    unittest.main()
