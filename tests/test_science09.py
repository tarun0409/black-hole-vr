"""SCIENCE-01/09: disk-edge interventions, edge diagnostics and the corrected film classification (CPU).

1. Horizon membership: the scheduled horizon frame 24,975 (R = 1.9999999999998) is neither interior nor exterior; the strict interior is
   frames 24,976-26,999 (2,024 frames).
2. Edge tables: the ramp is monotone and C2 at its ends; a zero-width taper is the original table; rows outside the band are copied exactly;
   inside it the depth-one height follows the tapered column, is zero where tau0 < 1 and ends on an inserted tau0 = 1 row; the
   removed-column displacement reproduces the removed column.
3. Tracer (when built, tools/science09/build.bat): the defaults reproduce the /08 tracer's 44 fields; explicit default options, a zero-width
   taper table and a wider search window leave the light unchanged; the radial bins close on V; a displaced sharp edge gives unlit wall hits;
   a source mask over the whole support leaves only transmission; occultation is 1 - exp(-depth); the crossing scan counts are consistent.
4. Survey accounting: every crossing cross-tabulation partitions the totals; the baseline groups cover every ray.
5. Independent ray agreement: the reference and the tracer agree on sample rays for the baseline and a taper.
6. Corrections: the /08 inner-flag overlap reproduces from the kept /08 rays when present."""
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science09_edges as ED  # noqa: E402

D6 = ROOT / "tools" / "data" / "science06"
ATM = ROOT / "tools" / "science09" / "build" / "atm09.exe"
ATM8 = ROOT / "tools" / "science08" / "build" / "atm08.exe"
SAMPLE = [0, 50, 161, 214, 321, 377, 481, 524, 672, 737]
S08 = ROOT / "renders" / "refinements" / "SCIENCE-01" / "08" / "cpu" / "surveys"


def probe(rows, model=D6 / "model.dat", exe=ATM, opts=(), ds=0.02, p=2):
    with tempfile.TemporaryDirectory() as d:
        lst = Path(d) / "l.txt"
        np.savetxt(lst, rows, fmt="%.17g")
        out = subprocess.run([str(exe), str(model), "probe", "4", "1024", repr(ds), "0", "0", "2.06", "0.5", str(p), "0", "1e-12", "0", "0", "0", "1", *opts],
                             input=lst.read_bytes(), capture_output=True, check=True).stdout.decode()
        (Path(d) / "o.csv").write_text(out)
        return np.genfromtxt(Path(d) / "o.csv", delimiter=",", names=True)


class Horizon(unittest.TestCase):
    def test_strict_interior(self):
        import science09_film as F
        fr = F.frames()
        ext, inside = F.masks(fr)
        self.assertEqual(int(inside.sum()), 2024)
        self.assertEqual(int(ext.sum()), 24975)
        self.assertFalse(ext[F.HORIZON_FRAME] or inside[F.HORIZON_FRAME])
        self.assertLess(abs(fr[F.HORIZON_FRAME] - 2), 1e-10)
        self.assertLess(fr[F.HORIZON_FRAME], 2.0)          # the reason "R < 2" counted it as interior in /08
        self.assertEqual(int(np.flatnonzero(inside)[0]), 24976)

    def test_estimators_on_a_constant_ratio(self):
        import science09_film as F
        R = np.array([300.0, 2.0, 0.75])
        L = {"P": np.array([1.0, 2.0, 3.0]), "E": np.array([1.0, 2.0, 3.0]), "V": 1.01 * np.array([1.0, 2.0, 3.0])}
        e = F.estimates_from(R, L)
        for k in ("frame_mean", "integral_ratio", "interior_frame_mean", "exterior_frame_mean"):
            self.assertAlmostEqual(e[k]["V/E"], 0.01, places=12)


class Tables(unittest.TestCase):
    def test_ramp(self):
        x = np.linspace(0, 1, 10001)
        r = ED.ramp(x)
        self.assertTrue(np.all(np.diff(r) >= 0))
        self.assertEqual(float(r[0]), 0.0)
        self.assertEqual(float(r[-1]), 1.0)
        h = 1e-4
        for a in (0.0, 1.0):     # first and second derivatives vanish at both ends
            self.assertLess(abs(float(ED.ramp(np.array(a + h)) - ED.ramp(np.array(a - h)))) / (2 * h), 1e-6)

    def test_zero_width_is_the_original(self):
        m = ED.read()
        t = ED.taper(m, 0.0, 0.0)
        np.testing.assert_array_equal(t["rows"], m["rows"])

    def test_taper_rows(self):
        m = ED.read()
        r0 = m["rows"]
        for wi, wo in ((0.25, 0.0), (0.0, 5.0), (1.0, 20.0)):
            t = ED.taper(m, wi, wo)["rows"]
            out = ~(((r0[:, 0] >= 6) & (r0[:, 0] <= 6 + wi)) | ((r0[:, 0] >= 200 - wo) & (r0[:, 0] <= 200)))
            for row in r0[out]:
                j = np.flatnonzero(t[:, 0] == row[0])
                self.assertEqual(j.size, 1)
                np.testing.assert_array_equal(t[j[0]], row)
            band = ((t[:, 0] >= 6) & (t[:, 0] <= 6 + wi)) | ((t[:, 0] >= 200 - wo) & (t[:, 0] <= 200))
            for x, H, tau, face, _ in t[band]:
                if tau > 1:
                    self.assertAlmostEqual(tau * math.erfc(face / H / math.sqrt(2)), 1.0, places=9)
                else:
                    self.assertEqual(face, 0.0)
            self.assertTrue((t[:, 2] == 1.0).any())
            np.testing.assert_allclose(t[band, 2], ED.column(r0, t[band, 0]) * ED.taper_of(t[band, 0], wi, wo), rtol=1e-12)

    def test_removed_column_displacement(self):
        m = ED.read()
        r = ED.removed(m, 1.0, 20.0)
        x = np.linspace(m["rows"][0, 0], 6 + r["inner"]["displacement"], 200001)
        self.assertAlmostEqual(float(np.trapezoid(ED.column(m["rows"], x) * x, x)) / r["inner"]["removed_column"], 1.0, delta=2e-3)
        x = np.linspace(200 - r["outer"]["displacement"], 200, 200001)
        self.assertAlmostEqual(float(np.trapezoid(ED.column(m["rows"], x) * x, x)) / r["outer"]["removed_column"], 1.0, delta=2e-3)


@unittest.skipUnless(ATM.exists(), "the /09 tracer is not built (tools/science09/build.bat)")
class Tracer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = np.loadtxt(D6 / "probes" / "p800.txt")[SAMPLE]
        cls.base = probe(cls.P)

    @unittest.skipUnless(ATM8.exists(), "the /08 tracer is not built")
    def test_defaults_reproduce_08(self):
        old = probe(self.P, exe=ATM8)
        for c in old.dtype.names:
            np.testing.assert_array_equal(self.base[c], old[c], err_msg=c)

    def test_zero_perturbation(self):
        for opts, model in ((("rin=6", "rout=200", "pad=1", "srcin=0", "srcout=0"), D6 / "model.dat"), ((), None)):
            if model is None:
                with tempfile.TemporaryDirectory() as d:
                    mp = Path(d) / "m.dat"
                    ED.write(ED.taper(ED.read(), 0.0, 0.0), mp)
                    t = probe(self.P, model=mp)
            else:
                t = probe(self.P, opts=opts)
            for c in ("plane", "es", "volume", "ce", "depth"):
                np.testing.assert_array_equal(t[c], self.base[c], err_msg=c)

    def test_padding_leaves_light(self):
        t = probe(self.P, opts=("pad=1.5",))
        for c in ("plane", "es", "volume", "ce"):
            np.testing.assert_allclose(t[c], self.base[c], rtol=1e-9, atol=1e-12 * max(1.0, float(np.max(self.base[c]))), err_msg=c)
        for c in ("xgIn", "xsIn", "xmIn", "xgOut", "xsOut", "xmOut", "nmid"):    # the crossing scan does not depend on the window
            np.testing.assert_array_equal(t[c], self.base[c], err_msg=c)

    def test_bins_close(self):
        np.testing.assert_allclose(self.base["binsum"], self.base["volume"], rtol=1e-12, atol=1e-300)
        hit = (self.base["ce"] > 0) & (self.base["dark"] == 0)
        np.testing.assert_allclose(self.base["binBsum"][hit], self.base["vbefore"][hit], rtol=1e-9, atol=1e-12 * float(self.base["volume"].max()))

    def test_transmission(self):
        np.testing.assert_allclose(self.base["occ"], 1 - np.exp(-self.base["depth"]), rtol=1e-12, atol=1e-15)

    def test_displaced_edge_and_wall(self):
        # rays from the last frame and the horizon that hit E near the inner edge
        rows = np.array([[0.750363429512, a, q] for a in np.linspace(0.2, 1.0, 9) for q in np.linspace(0, 6.2, 9)])
        b = probe(rows)
        d = probe(rows, opts=("rin=6.4971",))
        self.assertTrue(np.all(d["plane"] == b["plane"]))                     # P keeps the original support
        # two last-frame rays that meet the displaced inner wall inside the depth-one height (from the /09 baseline survey)
        wall = np.array([[0.750363429512, 1.17647068, 5.24007837], [0.750363429512, 1.01079699, 4.72466083]])
        w = probe(wall, opts=("rin=6.4971",), ds=0.0125)
        np.testing.assert_array_equal(w["dark"], [1.0, 1.0])
        np.testing.assert_array_equal(w["es"], [0.0, 0.0])                      # wall hits are unlit
        self.assertTrue(np.all(w["volume"] > 0))                                # the wall's gas still emits in V
        s = probe(rows, opts=("srcin=194",))                                    # the whole support masked
        np.testing.assert_array_equal(s["volume"], 0 * s["volume"])
        np.testing.assert_array_equal(s["es"], 0 * s["es"])
        np.testing.assert_array_equal(s["depth"], b["depth"])                    # opacity kept

    def test_black_inner_wall_control(self):
        # iwall=1 mirrors the black outer-wall rule at rin: a no-op on the baseline (its inner column starts at tau < 1) ...
        rows = np.array([[0.750363429512, a, q] for a in np.linspace(0.2, 1.0, 9) for q in np.linspace(0, 6.2, 9)])
        b, i = probe(rows), probe(rows, opts=("iwall=1",))
        for k in ("plane", "es", "volume", "depth", "wall"):
            np.testing.assert_array_equal(i[k], b[k])
        # ... and on the displaced inner edge the wall rays become opaque and black in V
        wall = np.array([[0.750363429512, 1.17647068, 5.24007837], [0.750363429512, 1.01079699, 4.72466083]])
        hot = probe(wall, opts=("rin=6.4971",), ds=0.0125)
        cold = probe(wall, opts=("rin=6.4971", "iwall=1"), ds=0.0125)
        np.testing.assert_array_equal(cold["depth"], [40.0, 40.0])
        self.assertTrue(np.all(cold["volume"] < 1e-3 * hot["volume"]))
        np.testing.assert_array_equal(cold["es"], hot["es"])

    def test_crossing_scan(self):
        import science08_probes as P8
        rows = np.array([[0.750363429512, a, q] for a in np.linspace(0.05, 0.99 * P8.crit(0.750363429512), 7) for q in np.linspace(0, 6.2, 7)])
        t = probe(rows)
        esc = (t["term"] == 0) | (t["term"] == 2)          # escaped (u <= 0, or beyond 230 moving out)
        self.assertGreater(int(esc.sum()), 20)
        self.assertTrue(np.all(t["xgIn"][esc] % 2 == 1))                       # from inside rho = 6 to infinity: an odd number of crossings
        self.assertTrue(np.all(t["xsIn"] <= t["xgIn"]) and np.all(t["xmIn"] <= t["xgIn"]))
        self.assertTrue(np.all((t["xfgIn"] == -1) | ((t["xfgIn"] >= 0) & (t["xfgIn"] <= 1))))


@unittest.skipUnless(ATM.exists(), "the /09 tracer is not built (tools/science09/build.bat)")
class Accounting(unittest.TestCase):
    def test_crosstab_partitions(self):
        import science09_survey as SV
        v = {"model": str(D6 / "model.dat"), "p": 2.0, "matched": 0, "eps": 1e-12, "rin": 6.0, "rout": 200.0, "pad": 1.0, "srcin": 0.0, "srcout": 0.0}
        x, bins, _ = SV.run_rays(0.750363429512, 32, 256, 0.04, v)
        s = SV.reduce(x, bins, 0.750363429512, 32)
        for lev, tab in s["crosstab"].items():
            for k, tot in (("V", s["sum_V"]), ("E", s["sum_E"]), ("abs_VE", s["abs_VE"])):
                self.assertAlmostEqual(sum(tab[a][b][k] for a in tab for b in tab[a]) / tot, 1.0, places=12, msg=lev + k)
            self.assertAlmostEqual(sum(tab[a][b]["weight"] for a in tab for b in tab[a]), s["weight_sum"], places=12)
        self.assertAlmostEqual(sum(g["V"] for g in s["group_sums"].values()) / s["sum_V"], 1.0, places=12)
        self.assertLess(abs(s["radial"]["closure_V"]), 1e-6)
        self.assertLess(abs(s["radial"]["closure_V_field"]), 1e-12)


@unittest.skipUnless(ATM.exists(), "the /09 tracer is not built (tools/science09/build.bat)")
class Reference(unittest.TestCase):
    def test_independent_rays(self):
        import science06_reference as SR
        import science09_reference as S9
        light = SR.Light()
        rows = np.array([[0.750363429512, 0.6, 1.0], [0.750363429512, 1.2, 4.0], [2.0, 0.9, 2.5]])
        with tempfile.TemporaryDirectory() as d:
            mp = Path(d) / "t.dat"
            ED.write(ED.taper(ED.read(), 1.0, 20.0), mp)
            for model, opts in ((None, ()), (mp, ())):
                m, var = S9.setup(model, 2.0)
                t = probe(rows, model=model or D6 / "model.dat", ds=0.005)
                for (R, a, q), i in zip(rows, range(len(rows))):
                    r = S9.ray(m, light, var, R, a, q, samples=16384)
                    for c in ("es", "volume"):
                        if r[c] > 0:
                            self.assertLess(abs(t[c][i] / r[c] - 1), 3e-3, (c, i, model))
                    self.assertEqual(bool(t["ce"][i] > 0), bool(r["coverES"] > 0))


@unittest.skipUnless((S08 / "base-last-rays.npz").exists(), "the /08 per-ray records are local only")
class Corrections(unittest.TestCase):
    def test_inner_flag_overlap(self):
        import science09_corrections as C
        o = C.flag_overlap(np.load(S08 / "base-last-rays.npz"))
        self.assertEqual(o["inner_class_luminous_rays"], 12766)
        self.assertEqual(o["inner_class_luminous_with_outer_flag"], 10270)
        self.assertAlmostEqual(o["net_share"]["both"], 0.5387887, places=6)
        self.assertAlmostEqual(o["net_share"]["outer_only"], 0.1243412, places=6)


if __name__ == "__main__":
    unittest.main()
