"""Pure CPU regression cases from the SCIENCE-01/05 review."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools')]


class SurfaceReview(unittest.TestCase):
    def test_falling_observer_sees_top_face_beyond_inner_edge(self):
        import science05_surface as sf
        R = .750363429512
        d = np.array([[-.251739889883906, -.808453760222124, .532005211839082]])
        for subdivisions in (512, 1024):
            ray = sf.trace(R, d, [('C200', 4)], h=np.pi/subdivisions)
            em = sf.emission(R, ray, 0)
            self.assertAlmostEqual(em['rho'][0], 6.363355714, places=6)
            self.assertAlmostEqual(em['z'][0], 4*sf.H(em['rho'][0]), places=11)
            self.assertEqual(int(em['kind'][0]), 1)
            self.assertTrue(0 < em['mu'][0] <= 1)

    def test_bridge_does_not_weight_film(self):
        from science05_film import film_states
        data = {k: dict(observer_radius=r, reference=ref) for k,r,ref in [
            ('14rg',14,'2048'), ('last',.75,'2048'), ('last@1024-s2',.75,'1024-s2'),
            ('14rg@1024',14,'1024'), ('f19813',5.09,'2048')]}
        self.assertEqual(list(film_states(data)), ['14rg','last'])
        with self.assertRaises(ValueError):
            film_states({**data, 'duplicate': data['last']})

    def test_terminal_step_has_a_finite_hit_before_escape(self):
        import science05_surface as sf
        R = .750363429512
        d = np.array([[-.13987551995294872, -.7777605420650885, .6127996231432522]])
        for n in (512, 1024):
            t = sf.trace(R, d, [('C200',0.),('C200',4.)], h=np.pi/n)
            self.assertEqual(int(t['end'][0]), 1)
            self.assertTrue(np.all(t['entries'][:,0] >= 1))
            self.assertAlmostEqual(1/t['u'][0,0,0], 189.71056, delta=.002)
            self.assertTrue(np.isfinite(t['T'][:,0,0]).all())

    def test_pg_clock_on_rapid_outward_step(self):
        import science05_surface as sf
        # Sample row 682. DOP853 at its analytic plane crossing gives this delay.
        R = .750363429512
        d = np.array([[-.872035129955254,-.414990114821885,.259495542782611]])
        t = sf.trace(R, d, [('C200',0.)])
        self.assertAlmostEqual(float(t['T'][0,0,0]), 64.72031070, delta=.00002)

    def test_sky_outside_is_not_a_rim(self):
        import science05_surface as sf
        # A nearly radial outward direction above the disk should never enter it.
        d = np.array([[.05,0.,np.sqrt(1-.05**2)]])
        self.assertEqual(sf.trace(150.,d,[('C200',4)])['entries'][0,0],0)


if __name__ == '__main__':
    unittest.main()
