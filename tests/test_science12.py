"""SCIENCE-01/12: column-consistent row blending, the column multiplier, the /11 clarifications (CPU).

1. Interpolation: on a synthetic table whose thin skin moves between rows, the anchored map gives g(0) = 1, int k ds = 1, k = -dg/ds and
   tau_es = 1 on the interpolated face; the /11 aligned map loses column there.
2. Column: C = 1 reproduces the /11 solution; at the row nearest 14.14945 r_g the depth-one heights for C = 0.1 match the review's values
   (uniform 0.70: 3.348383 H; skin70-t10: 3.228746 H); the local derivative d(z1/H)/df at f = 0.70 is 11.19.
3. Tracer (when built, tools/science12/build.bat): without vblend=2 the /12 tracer reproduces the /11 tracer bit for bit; with vblend=2 it
   agrees with the independent reference on lit rays.
4. Clarifications: the f70 against hg70 V comparison reproduces from the /11 compact evidence when present.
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
import science12_interp as I  # noqa: E402

D6 = ROOT / "tools" / "data" / "science06"
ATM11 = ROOT / "tools" / "science11" / "build" / "atm11.exe"
ATM12 = ROOT / "tools" / "science12" / "build" / "atm12.exe"
S11 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "11"


def synthetic(d):
    header, rows, tail = ST.read_model(D6 / "model.dat")
    x = np.arange(0, 6 + ST.DX / 2, ST.DX)
    n = len(rows)
    sh = np.where(np.arange(n) % 2 == 0, 0.0, 0.3)
    w = 0.02
    lg = np.empty((n, x.size))
    lk = np.empty((n, x.size))
    for j in range(n):
        y = (x - 1.0 - sh[j]) / w
        # a slab of uniform density up to the skin, then the erfc skin; column normalised to 1
        slab = 1.0 + sh[j]
        g = np.where(x < slab, 1 - (x / slab) * (1 - 0.5), 0.5 * np.array([math.erfc(v) for v in y]))
        k = np.where(x < slab, 0.5 / slab, np.exp(-y * y) / (w * math.sqrt(math.pi)))
        lg[j], lk[j] = np.log(np.maximum(g, 1e-300)), np.log(np.maximum(k, 1e-300))
    lg, lk = np.maximum(lg, -690), np.maximum(lk, -690)
    new = rows.copy()
    new[:, 3] = np.array([ST.face_of(lg[j], x, rows[j, 2]) * rows[j, 1] for j in range(n)])
    ST.write_model(Path(d) / "t.dat", header, new, tail)
    ST.write_table(Path(d) / "t.vprof", rows[:, 0], lg, lk, np.zeros_like(lk), 5.9)
    return Path(d) / "t.dat", Path(d) / "t.vprof"


class Interpolation(unittest.TestCase):
    def test_anchored_column(self):
        with tempfile.TemporaryDirectory() as d:
            dat, vp = synthetic(d)
            rows, t = ST.read_model(dat)[1], ST.read_table(vp)
            s = np.arange(0, 5.9, 2.5e-4)
            worst_al = 0.0
            for r in (8.11, 14.05, 20.3, 33.3):
                g, k, info = I.blend(rows, t, r, s, "anchored")
                self.assertAlmostEqual(g[0], 1.0, places=12)
                gf, kf, _ = I.blend(rows, t, r, s, "fixed")                 # same quadrature on the steep skin: the reference error
                self.assertLess(abs(np.trapezoid(k, s) - 1), abs(np.trapezoid(kf, s) - 1) + 1e-3)
                self.assertLess(abs(info["tau0"] * np.interp(info["F"], s, g) - 1), 1e-3)
                above = np.concatenate([np.cumsum(0.5 * (k[1:] + k[:-1])[::-1] * np.diff(s)[::-1])[::-1], [0.0]])
                af = np.concatenate([np.cumsum(0.5 * (kf[1:] + kf[:-1])[::-1] * np.diff(s)[::-1])[::-1], [0.0]])
                # k = -dg/ds in integral form, to the same quadrature error as the unshifted rows
                self.assertLess(np.max(np.abs(above - g)), np.max(np.abs(af - gf)) + 1e-3)
                ga, ka, _ = I.blend(rows, t, r, s, "aligned")
                worst_al = max(worst_al, abs(ga[0] - 1))
            self.assertGreater(worst_al, 1e-3)                                  # the /11 clamp loses column here

    def test_map_monotone(self):
        s = np.linspace(0, 3, 3001)
        for F, fj in ((1.0, 1.4), (1.0, 0.5), (1.0, 0.2), (2.0, 2.0)):
            sj, dj = I.anchored_map(s, F, fj)
            self.assertTrue(np.all(np.diff(sj) > 0))
            self.assertAlmostEqual(sj[0], 0.0)
            self.assertAlmostEqual(float(np.interp(F, s, sj)), fj, places=6)
            away = (np.abs(s - F) > 0.01) & (s > 0.01) & (s < 2.99)          # the fallback map has a kink at the face
            self.assertTrue(np.allclose(np.gradient(sj, s)[away], dj[away], atol=2e-2))


class Column(unittest.TestCase):
    def test_reviewer_heights(self):
        rows = V.model_rows()
        j = int(np.argmin(np.abs(rows[:, 0] - 14.14945)))
        for C, fu, fs in ((1.0, 3.423589, 3.240399), (0.1, 3.348383, 3.228746)):
            a = V.annuli(rows[[j], 0], rows[[j], 1], rows[[j], 2] * C)
            t0 = float(a["tau0"][0])
            b = S.solve_bvp(a, S.Support(1, 0.0), n=3000)
            g = (b["zeta"], np.log(b["P"]))
            lam = list(np.linspace(0.05, 1, 20))
            for sup, want in ((S.Support(1, 0.70), fu), (S.Support(1, 0.0, 0.70, np.array([10.0]), np.array([t0]), 2.0), fs)):
                s = S.solve_bvp(a, sup, n=3000, guess=g, lam_steps=lam)
                h = float(np.interp(math.log(1 / t0), np.log(s["mu"][:, 0]), s["zeta"][:, 0]))
                self.assertAlmostEqual(h, want, places=4)

    def test_local_derivative(self):
        rows = V.model_rows()
        j = int(np.argmin(np.abs(rows[:, 0] - 14.14945)))
        a = V.annuli(rows[[j], 0], rows[[j], 1], rows[[j], 2])
        t0 = float(a["tau0"][0])
        b = S.solve_bvp(a, S.Support(1, 0.0), n=3000)
        s70 = S.solve_bvp(a, S.Support(1, 0.70), n=3000, guess=(b["zeta"], np.log(b["P"])), lam_steps=list(np.linspace(0.05, 1, 20)))
        g = (s70["zeta"], np.log(s70["P"]))

        def h(f):
            s = S.solve_bvp(a, S.Support(1, f), n=3000, guess=g, lam_steps=[1.0])
            return float(np.interp(math.log(1 / t0), np.log(s["mu"][:, 0]), s["zeta"][:, 0]))
        self.assertAlmostEqual((h(0.7001) - h(0.6999)) / 2e-4, 11.19, places=1)


def probe(rows, model, exe, opts=(), ds=0.005):
    with tempfile.TemporaryDirectory() as d:
        lst = Path(d) / "l.txt"
        np.savetxt(lst, rows, fmt="%.17g")
        r = subprocess.run([str(exe), str(model), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", "2", "0", "1e-12", "0", "0", "0", "1", *opts],
                           input=lst.read_bytes(), capture_output=True)
        if r.returncode:
            raise RuntimeError(r.stderr.decode())
        (Path(d) / "o.csv").write_text(r.stdout.decode())
        return np.genfromtxt(Path(d) / "o.csv", delimiter=",", names=True)


@unittest.skipUnless(ATM11.exists() and ATM12.exists(), "build tools/science11 and tools/science12 first")
class Tracer(unittest.TestCase):
    rows = np.array([[0.750363429512, a, q] for a in np.linspace(0.2, 1.4, 5) for q in np.linspace(0, 6.2, 5)] +
                    [[2.0, a, q] for a in (0.4, 0.9, 1.3) for q in (0.5, 2.5)] + [[14.0, a, q] for a in (0.05, 0.1, 0.15) for q in (1.0, 3.0)])

    @classmethod
    def setUpClass(cls):
        import science11_structure as T
        cls.d = tempfile.TemporaryDirectory()
        T.table(cls.d.name, "f", {"f": 0.5, "inner": (20.0, 10.0)}, n=1500, xmax=8.0)
        cls.dat, cls.vp = Path(cls.d.name) / "f.dat", Path(cls.d.name) / "f.vprof"

    @classmethod
    def tearDownClass(cls):
        cls.d.cleanup()

    def test_defaults_are_11(self):
        for b in ("0", "1"):
            o = ("vprof=" + str(self.vp), "vsplit=1", "vblend=" + b)
            a, c = probe(self.rows, self.dat, ATM11, o, ds=0.02), probe(self.rows, self.dat, ATM12, o, ds=0.02)
            for col in a.dtype.names:
                np.testing.assert_array_equal(a[col], c[col], err_msg=col)

    def test_anchored_against_reference(self):
        import science06_reference as SR
        import science10_reference as R10
        import science12_reference as R12
        R12.install()
        vt = R12.anchored(ST.read_table(self.vp), self.dat)
        model, var = R10.setup(self.dat, 2.0)
        light = SR.Light()
        rays = np.array([[2.0, 1.490839974252, 5.660718543642], [2.0, 1.68735212057, 3.153864499893], [2.0, 2.405323150567, 3.309307886399],
                         [1.25, 1.379154513227, 5.728002636322], [0.750363429512, 2.137814285875, 3.636557121148], [1.25, 1.769477483832, 3.129320807287]])
        t = probe(rays, self.dat, ATM12, ("vprof=" + str(self.vp), "vsplit=1", "vblend=2"))
        lit = np.flatnonzero(t["volume"] > 1e-6 * t["volume"].max())
        self.assertGreater(len(lit), 3)
        for i in lit:
            r = R10.ray(model, light, var, *rays[i], samples=65536, vt=vt)
            self.assertEqual(bool(t["ce"][i] > 0), bool(r["coverES"] > 0))
            for c in ("es", "volume"):
                if r[c] > 1e-6 * t["volume"].max():
                    self.assertLess(abs(t[c][i] / r[c] - 1), 5e-3, (c, i))


@unittest.skipUnless((S11 / "analysis" / "compact-rgb16-last.npz").exists(), "the /11 outputs are local only")
class Clarifications(unittest.TestCase):
    def test_f70_hg70(self):
        import science12_clarifications as CL
        r = CL.images()
        self.assertTrue(r["last"]["E_identical"])
        self.assertAlmostEqual(r["last"]["over_10_percent"], 1.51874, places=4)
        self.assertAlmostEqual(r["1.25rg"]["over_10_percent"], 1.01277, places=4)


if __name__ == "__main__":
    unittest.main()
