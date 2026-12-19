import numpy as np, sys
x = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
f = np.genfromtxt(sys.argv[2], delimiter=',', names=True)   # tracer at .005
print('rays', len(x), 'walls cpp/ref', int((x['wall_cpp'] > 0).sum()), int((x['wall_ref'] > 0).sum()))
for R in np.unique(x['R']):
    s = x['R'] == R
    line = []
    for a, b in [('plane_cpp', 'plane_ref'), ('es_cpp', 'es_ref'), ('vol_cpp', 'vol_ref')]:
        A, B = x[a][s], x[b][s]
        tot = abs(A.sum() / B.sum() - 1) if B.sum() else 0
        rel = np.abs(A - B) / np.maximum(B, 1e-300); rel[(A == 0) & (B == 0)] = 0
        line.append('%s sum %.2e max %.2e zeromis %d' % (a[:-4], tot, rel.max(), int(((A > 0) != (B > 0)).sum())))
    vf = f['volume'][s]; B = x['vol_ref'][s]
    line.append('vol.005 sum %.2e max %.2e' % (abs(vf.sum() / B.sum() - 1), np.max(np.abs(vf - B) / np.maximum(B, 1e-300) * (B > 0))))
    print('R %.3f' % R, ' | '.join(line))
bad = np.argsort(-np.abs(x['vol_cpp'] - x['vol_ref']) / np.maximum(x['vol_ref'], 1e-300))[:8]
np.set_printoptions(linewidth=220, precision=6, suppress=False)
for i in bad:
    print(i, x['R'][i], x['alpha'][i], x['psi'][i], 'vol', x['vol_cpp'][i], x['vol_ref'][i], f['volume'][i], 'es', x['es_cpp'][i], x['es_ref'][i], 'cover', x['ce_cpp'][i], x['ce_ref'][i], 'muz', x['muz_ref'][i])
print('cover mismatches P/ES', int((x['cp_cpp'] != x['cp_ref']).sum()), int((x['ce_cpp'] != x['ce_ref']).sum()))
