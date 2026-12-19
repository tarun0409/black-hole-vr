import numpy as np, math, sys
rng = np.random.default_rng(606)
out = []
for R in [13.999398917638914, 8.000724688505851, 5.000304393592051, 1.9999999999997964, 0.7503634295124912]:
    v = math.sqrt(2 / R); sq = 27 / R**2
    crit = math.acos(np.clip(((3 - R) * math.sqrt((R + 6) / R**3) - sq * v) / (1 + sq * v * v), -1, 1)) if R <= 3 else math.pi
    # 120 uniform in solid angle (within the escape cone for R <= 3)
    cmin = math.cos(crit)
    for _ in range(120):
        out.append((R, math.acos(rng.uniform(cmin, 1)), rng.uniform(0, 2 * math.pi)))
    # 40 near the cone edge or the disk's apparent rim (alpha within 2% of crit / of pi/2 + small)
    for _ in range(40):
        a = crit * (1 - 0.02 * rng.uniform()) if R <= 3 else rng.uniform(0, math.pi)
        out.append((R, a, rng.uniform(0, 2 * math.pi)))
np.savetxt(sys.argv[1], np.array(out), fmt='%.17g')
print(len(out))
