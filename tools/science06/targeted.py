import sys, math, numpy as np
sys.path[:0] = [sys.argv[1], sys.argv[1] + '/tools']
import science05_surface as sf
rng = np.random.default_rng(6061)
out = []
for R in [13.999398917638914, 5.000304393592051, 0.7503634295124912]:
    n = 60000
    if R <= 3:
        v = math.sqrt(2 / R); sq = 27 / R**2
        crit = math.acos(np.clip(((3 - R) * math.sqrt((R + 6) / R**3) - sq * v) / (1 + sq * v * v), -1, 1))
        ca = rng.uniform(math.cos(crit), 1, n)
    else:
        ca = rng.uniform(-1, 1, n)
    ps = rng.uniform(0, 2 * math.pi, n); sa = np.sqrt(1 - ca * ca)
    d = np.stack([sa * np.cos(ps), sa * np.sin(ps), ca], 1)
    t = sf.trace(R, d, [('C200', 0.)], h=math.pi / 512)
    em = sf.emission(R, t, 0, 0)
    rho, mu, has = em['rho'], np.abs(em['mu']), t['entries'][0] > 0
    for name, sel in [('inner', has & (rho < 6.05)), ('outer', has & (rho > 185)), ('graze', has & (mu < 0.03))]:
        idx = np.flatnonzero(sel)[:20]
        print(R, name, sel.sum(), len(idx))
        out += [(R, math.acos(ca[i]), ps[i]) for i in idx]
np.savetxt(sys.argv[2], np.array(out), fmt='%.17g')
