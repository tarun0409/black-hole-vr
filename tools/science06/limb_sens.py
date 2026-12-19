import sys, numpy as np
sys.path.insert(0, 'tools')
import science06_reference as sr
m, l = sr.read_model(), sr.Light()
P = np.loadtxt(sys.argv[1])
res = {}
for coef in (2.06, 1.5, 0.0):
    sr.LIMB, sr.NORM = coef, 1 + coef * 2 / 3
    rows = []
    for k, (R, a, p) in enumerate(P):
        if k % 160 >= 120: continue          # the uniform solid-angle part only
        r = sr.ray(m, l, R, a, p, samples=65536)
        rows.append((R, r['plane'], r['es'], r['volume']))
    res[coef] = np.array(rows)
for coef, x in res.items():
    out = []
    for R in np.unique(x[:, 0])[::-1]:
        s = x[:, 0] == R
        out.append('R %.2f V/P %+.4f E/P %+.4f' % (R, x[s, 3].sum() / x[s, 1].sum() - 1, x[s, 2].sum() / x[s, 1].sum() - 1))
    print('limb coefficient', coef, ' | '.join(out))
