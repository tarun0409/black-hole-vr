"""Compare /07 probe output (direct 2.06 and basis reconstruction) with the /06 tracer's probe CSV. Usage: check_identity.py NEW.csv OLD.csv [slope]"""
import sys, numpy as np
n = np.genfromtxt(sys.argv[1], delimiter=',', names=True)
o = np.genfromtxt(sys.argv[2], delimiter=',', names=True)
b = float(sys.argv[3]) if len(sys.argv) > 3 else 2.06
k = 1 + 2 * b / 3
def rel(a, c):
    d = np.abs(a - c) / np.maximum(np.abs(c), 1e-300); d[(a == 0) & (c == 0)] = 0; return d.max()
for m, (A, B), old in [('plane', ('pA', 'pB'), 'plane'), ('es', ('eA', 'eB'), 'es'), ('volume', ('vA', 'vB'), 'volume')]:
    rec = (n[A] + b * n[B]) / k
    print('%-6s direct vs /06 max rel %.3e | basis vs direct %.3e | exact equal %d/%d' % (m, rel(n[m], o[old]), rel(rec, n[m]), int((n[m] == o[old]).sum()), len(n)))
for c in ['coverP', 'coverES', 'coverV', 'wall']:
    nn = {'coverP': 'cp', 'coverES': 'ce', 'coverV': 'occ', 'wall': 'wall'}[c]
    print(c, 'max abs diff', np.abs(n[nn] - o[c]).max())
print('dark surface entries', int(n['dark'].sum()), 'rays', len(n))
