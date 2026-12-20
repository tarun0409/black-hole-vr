"""SCIENCE-01/11: the force inversion, the forward solution with added support (relaxation), aligned row blending in the tracer (CPU).

1. Inversion: at tau_es = 1 the Gaussian's required extra acceleration a_req/x is 0.7171-0.7324 over the seven /10 annuli (0.7306 at
   8 r_g); the analytic derivative equals the numerical one; the extra pressure at the midplane over the weight is the /10 deficit.
2. Forward model: with no extra force the relaxation equals the /10 shooting solution; a constant fraction f equals the /10 equations
   with Q replaced by (1 - f) Q; the tail pressure with f = 0 is the /10 tail; the extra pressure balances the total force; forward solving
   with the Gaussian's own required force recovers the Gaussian's depth-one height (manufactured check).
3. Tables: with aligned blending tau_es is exactly 1 on the interpolated E face between rows (independent NumPy evaluation).
4. Tracer (when built, tools/science11/build.bat): without vblend the /11 tracer reproduces the /10 tracer bit for bit; with vblend=1 it
   agrees with the independent reference on a supported table.
5. Clarifications: the /10 review values reproduce when the /10 outputs are present.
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
import science11_support as S  # noqa: E402

D6 = ROOT / "tools" / "data" / "science06"
ATM10 = ROOT / "tools" / "science10" / "build" / "atm10.exe"
ATM11 = ROOT / "tools" / "science11" / "build" / "atm11.exe"
S10 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "10"


def seven():
    rows = V.model_rows()
    idx = V.nearest_rows(rows)
    return rows, idx, V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2])


def one(a, j):
    return {k: (v[j] if isinstance(v, np.ndarray) else v) for k, v in a.items()}


class Inversion(unittest.TestCase):
    def test_gaussian_tau1(self):
        rows, idx, a = seven()
        vals = []
        for j in range(7):
            R = S.inversion(one(a, j), 2.0, n=40001, taus=(1.0,))
            d = R["depths"]["1"]
            vals.append(d["a_req_over_x"])
            self.assertLess(abs(d["a_req_numerical"] / d["a_req"] - 1), 1e-5)
            fc = V.force_check(S.subset(a, [j]), n=20001)
            self.assertLess(abs(R["midplane"]["p_x_total_over_weight"] - fc["deficit"][0]), 2e-4)
        self.assertAlmostEqual(vals[0], 0.7306, places=4)
        self.assertAlmostEqual(min(vals), 0.7171, places=4)
        self.assertAlmostEqual(max(vals), 0.7324, places=4)

    def test_midplane_limit(self):
        rows, idx, a = seven()
        R = S.inversion(one(a, 0), 2.0, n=40001, taus=(1.0,))
        self.assertAlmostEqual(R["midplane"]["a_req_over_x_at_x"]["1e-4"], R["midplane"]["a_req_over_x_limit"], places=3)


class Forward(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows, idx, a = seven()
        cls.a = S.subset(a, [0, 2, 6])
        cls.base = S.solve_bvp(cls.a, S.Support(3, 0.0), n=3000)

    def test_zero_force_is_10(self):
        sh = V.solve(self.a, n=3000, iters=70)
        self.assertLess(np.max(np.abs(self.base["zeta"] - sh["zeta"])), 2e-5)
        self.assertLess(np.max(self.base["residual"]), 1e-10)

    def test_tail(self):
        mu, z, g, e = np.array([1e-14, 1e-13]), np.array([2.0, 3.0]), np.array([0.9, 0.95]), np.array([1e-3, 2e-3])
        np.testing.assert_allclose(S.tail_pressure_f(mu, z, g, e, 0.0), V.tail_pressure(mu, z, g, e), rtol=1e-14)

    def test_constant_fraction_equivalence(self):
        f = 0.6
        s = S.solve_bvp(self.a, S.Support(3, f), n=3000, guess=(self.base["zeta"], np.log(self.base["P"])), lam_steps=list(np.linspace(0.1, 1, 10)))
        ae = dict(self.a, Q=self.a["Q"] * (1 - f))
        e = S.solve_bvp(ae, S.Support(3, 0.0), n=3000, guess=(s["zeta"], np.log(s["P"] / (1 - f))))
        self.assertLess(np.max(np.abs(s["zeta"] - e["zeta"])), 1e-9)
        self.assertLess(np.max(np.abs(s["P"] / ((1 - f) * e["P"]) - 1)), 1e-8)
        for j in range(3):
            b = S.balance(s, j)
            self.assertLess(abs(b["identity_rel"]), 1e-5)
            self.assertAlmostEqual(b["extra_share_of_weight"], f, places=6)

    def test_manufactured_gaussian(self):
        a1 = one(self.a, 1)
        R = S.inversion(a1, 2.0, n=100001)
        arr = R["arrays"]
        sel = arr["x"] > 1e-6
        lm = np.log(arr["mu"][sel])
        o = np.argsort(lm)
        sup = S.Support(1, table=(lm[o], (arr["a_req"][sel] / arr["x"][sel])[o]))
        aj = S.subset(self.a, [1])
        sol = S.solve_bvp(aj, sup, n=3000, guess=(self.base["zeta"][:, [1]], np.log(self.base["P"][:, [1]])), lam_steps=list(np.linspace(0.05, 1, 20)))
        m1 = 1 / a1["tau0"]
        h1 = float(np.interp(math.log(m1), np.log(sol["mu"][:, 0]), sol["zeta"][:, 0]))
        self.assertAlmostEqual(h1, float(S.x_of_mu(2.0, [m1])[0]), places=3)


class Tables(unittest.TestCase):
    def test_aligned_face(self):
        import science11_checks as C
        with tempfile.TemporaryDirectory() as d:
            header, rows, tail = ST.read_model(D6 / "model.dat")
            x = np.arange(0, 6 + ST.DX / 2, ST.DX)
            n = len(rows)
            sh = np.where(np.arange(n) % 2 == 0, 0.0, 0.3)                  # alternate rows shifted: a skin that moves between rows
            w = 0.02
            lg = np.empty((n, x.size))
            lk = np.empty((n, x.size))
            for j in range(n):
                y = (x - 1.0 - sh[j]) / w
                lg[j] = np.log(np.maximum(0.5 * np.array([math.erfc(v) for v in y]), 1e-300))
                lk[j] = np.log(np.maximum(np.exp(-y * y) / (w * math.sqrt(math.pi)), 1e-300))
            lg, lk = np.maximum(lg, -690), np.maximum(lk, -690)
            new = rows.copy()
            new[:, 3] = np.array([ST.face_of(lg[j], x, rows[j, 2]) * rows[j, 1] for j in range(n)])
            ST.write_model(Path(d) / "t.dat", header, new, tail)
            ST.write_table(Path(d) / "t.vprof", rows[:, 0], lg, lk, np.zeros_like(lk), 5.9)
            r = np.linspace(8.0, 40.0, 3000)
            tau_a, _ = C.tau_on_surface(Path(d) / "t.dat", Path(d) / "t.vprof", r, aligned=True)
            tau_p, _ = C.tau_on_surface(Path(d) / "t.dat", Path(d) / "t.vprof", r)
            self.assertLess(np.max(np.abs(np.log(tau_a))), 1e-6)
            self.assertGreater(np.max(np.abs(np.log(tau_p))), 1.0)               # fixed-s blending misplaces the face


def probe(rows, model, exe, opts=(), ds=0.02):
    with tempfile.TemporaryDirectory() as d:
        lst = Path(d) / "l.txt"
        np.savetxt(lst, rows, fmt="%.17g")
        r = subprocess.run([str(exe), str(model), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", "2", "0", "1e-12", "0", "0", "0", "1", *opts],
                           input=lst.read_bytes(), capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode())
        (Path(d) / "o.csv").write_text(r.stdout.decode())
        return np.genfromtxt(Path(d) / "o.csv", delimiter=",", names=True)


@unittest.skipUnless(ATM10.exists() and ATM11.exists(), "build tools/science10 and tools/science11 first")
class Tracer(unittest.TestCase):
    rows = np.array([[0.750363429512, a, q] for a in np.linspace(0.2, 1.4, 5) for q in np.linspace(0, 6.2, 5)] +
                    [[2.0, a, q] for a in (0.4, 0.9, 1.3) for q in (0.5, 2.5)] + [[14.0, a, q] for a in (0.05, 0.1, 0.15) for q in (1.0, 3.0)])

    @classmethod
    def setUpClass(cls):
        import science11_structure as T
        cls.d = tempfile.TemporaryDirectory()
        T.table(cls.d.name, "f", {"f": 0.5}, n=1500, xmax=8.0)
        cls.dat, cls.vp = Path(cls.d.name) / "f.dat", Path(cls.d.name) / "f.vprof"

    @classmethod
    def tearDownClass(cls):
        cls.d.cleanup()

    def test_default_is_10(self):
        o = ("vprof=" + str(self.vp), "vsplit=1")
        a, b = probe(self.rows, self.dat, ATM10, o), probe(self.rows, self.dat, ATM11, o)
        for c in a.dtype.names:
            np.testing.assert_array_equal(a[c], b[c], err_msg=c)

    def test_aligned_against_reference(self):
        import science06_reference as SR
        import science10_reference as R10
        import science11_reference as R11
        R11.install()
        vt = R11.aligned(ST.read_table(self.vp), self.dat)
        model, var = R10.setup(self.dat, 2.0)
        light = SR.Light()
        rows = np.array([[0.750363429512, 0.6, 1.0], [0.750363429512, 1.2, 4.0], [2.0, 0.9, 2.5], [14.0, 0.1, 3.0]])
        t = probe(rows, self.dat, ATM11, ("vprof=" + str(self.vp), "vsplit=1", "vblend=1"), ds=0.005)
        for i, (R, al, q) in enumerate(rows):
            r = R10.ray(model, light, var, R, al, q, samples=65536, vt=vt)
            self.assertEqual(bool(t["ce"][i] > 0), bool(r["coverES"] > 0))
            for c in ("es", "volume"):
                if r[c] > 0:
                    self.assertLess(abs(t[c][i] / r[c] - 1), 5e-3, (c, i))


@unittest.skipUnless((S10 / "tables" / "analysis10.json").exists(), "the /10 outputs are local only")
class Clarifications(unittest.TestCase):
    def test_reproduce(self):
        import science11_clarifications as CL
        with tempfile.TemporaryDirectory() as d:
            r = CL.main(Path(d) / "c.json")
        self.assertAlmostEqual(r["film_V/E"]["solved"]["frame_mean"], 0.02725, places=5)
        self.assertAlmostEqual(r["film_V/E"]["solved"]["interior"], 0.09252, places=5)
        self.assertAlmostEqual(r["film_V/E"]["solved"]["last_V/E-1"], 0.10855, places=5)
        self.assertAlmostEqual(r["film_V/E"]["rel"]["last_V/E-1"], 0.11293, places=5)
        self.assertAlmostEqual(r["last_nohit"]["nohit_share_of_V"], 0.00973, places=5)
        self.assertAlmostEqual(r["last_nohit"]["nohit_share_of_net_V_minus_E"], 8.97, places=2)
        self.assertAlmostEqual(r["last_nohit"]["sum_abs_ray_V_minus_E_over_E"], 0.30159, places=5)
        self.assertAlmostEqual(r["last_nohit"]["N768"]["share_ge100"], 98.09, places=2)
        self.assertAlmostEqual(r["last_nohit"]["N768"]["share_ge180"], 76.71, places=2)
        self.assertAlmostEqual(r["last_nohit"]["n1536"]["share_ge180"], 78.46, places=2)
        self.assertAlmostEqual(r["display"]["last"]["over_10_percent"], 0.00466, places=5)
        self.assertAlmostEqual(r["skin_tail_r8"]["tau_es_at_1.2H"], 0.00452, places=5)


if __name__ == "__main__":
    unittest.main()
