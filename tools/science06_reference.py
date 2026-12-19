"""SCIENCE-01/06 independent single-ray reference for the stratified-atmosphere transfer.

Written separately from the supplied C++ tracer (tools/science06/atmosphere.cpp) to audit it. It shares only the inputs: the
model table (rho, H, tau_es0, scattering-photosphere height, tau_ff0) and the conventions of the C200 study.

  orbit     u'' = 3u^2 - u by fixed-step RK4 at pi/4096 per step, read between nodes by cubic Hermite interpolation of (u, u')
            (the tracer re-steps RK4 from the nearest node instead).
  geometry  the photon's real momentum, the gas velocity (circular, Omega = rho^-3/2 about the disk normal) and the surface normal
            are built as 3-D vectors in the static orthonormal frame; g = 1/(-p.u) and mu = g (p.n). The tracer uses closed forms.
  light     the Page & Thorne flux of light02_scenario.pt_closed and the CIE 1931 Y of a blackbody at g T from cosmic_engine.spectral,
            tabulated finely in log T (the tracer reads its own 3000-point table).
  transfer  uniform midpoint sampling (65,536 points per plane window), each cell weighted exactly by e^-tau_before (1 - e^-dtau),
            with the scattering coefficient alpha' = tau_es0 sqrt(2/pi) e^(-s^2/2) / H, s = |z| / H, the proper path
            ds' = r^2 dphi / (g L) and the prescribed grey source S = Y(gT) (1 + 2.06 tau_vertical) / (1 + 2.06 * 2/3).
  surface   the first sample inside |z| <= face(rho), refined by bisection on the Hermite orbit; limb law (1 + 2.06 mu) / norm.
  plane     the first plane crossing at 6 <= rho <= 200; limb law at |mu|.

A ray entering through the outer rim rho = 200 where the vertical depth is at least one is flagged ('wall') and not compared.
Usage: python tools/science06_reference.py probes OUT.csv  (reads the supplied ray list and the tracer's values; see compare()).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tools" / "data" / "science06"
INC, ROLL = math.radians(68.0), math.radians(8.0)
NORMAL = np.array([math.sin(ROLL) * math.sin(INC), math.cos(ROLL) * math.sin(INC), math.cos(INC)])
LIMB, NORM = 2.06, 1 + 2.06 * 2 / 3
T_PEAK, INNER, OUTER = 29225.0, 6.0, 200.0


def read_model(path=DATA / "model.dat"):
    with open(path) as f:
        n, peak = f.readline().split()
        rows = np.array([[float(x) for x in f.readline().split()] for _ in range(int(n))])
    return {"rho": rows[:, 0], "H": rows[:, 1], "es": rows[:, 2], "face": rows[:, 3], "ff": rows[:, 4], "peak": float(peak)}


class Light:
    """Y of a blackbody at temperature T (CIE 1931, 1 nm), log-log interpolated on 20,001 temperatures."""

    def __init__(self):
        sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
        from cosmic_engine import spectral as S
        import light02_scenario as LS
        lam = S.grid(1)
        self.logt = np.linspace(math.log(200.0), math.log(5.0e6), 20001)
        y = np.array([S.xyz(lam, S.planck_lam(lam, t))[1] for t in np.exp(self.logt)])
        self.logy = np.log(np.maximum(y, 1e-300))
        self.flux = LS.pt_closed
        self.fmax = float(LS.pt_closed(np.linspace(6.001, 40, 200001)).max())

    def Y(self, rho, g):
        t = T_PEAK * g * np.maximum(self.flux(np.maximum(rho, INNER + 1e-12)) / self.fmax, 0.0) ** 0.25
        out = np.exp(np.interp(np.log(np.maximum(t, 200.0)), self.logt, self.logy))
        return np.where(t > 200.0, out, 0.0)


def frame(alpha, psi):
    """Observer-frame unit vectors: e1 (outward radial), e2 (the orbital-plane tangent of the backward ray), and the disk normal
    in the (e1, e2, e1 x e2) basis."""
    e2 = np.array([math.cos(psi), math.sin(psi), 0.0])
    e1 = np.array([0.0, 0.0, 1.0])
    return np.array([NORMAL @ e1, NORMAL @ e2, NORMAL @ np.cross(e1, e2)])


def orbit(R, alpha, h=math.pi / 4096, phi_max=12 * math.pi):
    """RK4 nodes (phi, u, w) of the backward ray, stopped beyond every source moving out, inside the horizon moving in, or at 12 pi."""
    v = math.sqrt(2 / R)
    ca, sa = math.cos(alpha), math.sin(alpha)
    L = R * sa
    E = 1 + v * ca
    f = lambda u, w: (w, 3 * u * u - u)
    u, w = 1 / R, -(ca + v) / L
    us, ws = [u], [w]
    for _ in range(int(phi_max / h)):
        a1, b1 = f(u, w)
        a2, b2 = f(u + h / 2 * a1, w + h / 2 * b1)
        a3, b3 = f(u + h / 2 * a2, w + h / 2 * b2)
        a4, b4 = f(u + h * a3, w + h * b3)
        u, w = u + h / 6 * (a1 + 2 * a2 + 2 * a3 + a4), w + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
        us.append(u)
        ws.append(w)
        if u <= 0 or (u >= 0.5 and w > 0) or (u < 1 / 230 and w < 0):
            break
    return E, L, h, np.array(us), np.array(ws)


def hermite(us, ws, h, p):
    k = np.clip((p / h).astype(int), 0, us.size - 2)
    t = p / h - k
    u0, u1, w0, w1 = us[k], us[k + 1], ws[k] * h, ws[k + 1] * h
    h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
    dh00, dh10, dh01, dh11 = 6 * t**2 - 6 * t, 3 * t**2 - 4 * t + 1, -6 * t**2 + 6 * t, 3 * t**2 - 2 * t
    return h00 * u0 + h10 * w0 + h01 * u1 + h11 * w1, (dh00 * u0 + dh10 * w0 + dh01 * u1 + dh11 * w1) / h


def kinematics(phi, u, w, E, L, nrm, slope=None, sign=None):
    """g and (if slope is given) mu at orbit angle phi, from vectors in the (e1, e2, e1 x e2) basis."""
    c, s = np.cos(phi), np.sin(phi)
    rhat = np.stack([c, s, np.zeros_like(c)], -1)
    that = np.stack([-s, c, np.zeros_like(c)], -1)
    lapse = np.sqrt(1 - 2 * u)
    p = (L * w / lapse)[:, None] * rhat - (L * u)[:, None] * that           # the real photon, static frame
    cz = rhat @ nrm
    st = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
    az = np.cross(np.broadcast_to(nrm, rhat.shape), rhat) / st[:, None]      # prograde about the normal
    rho = st / u
    v = rho * rho ** -1.5 / lapse
    gam = 1 / np.sqrt(1 - v * v)
    e_emit = gam * (E / lapse - v * np.einsum("ij,ij->i", p, az))
    g = 1 / e_emit
    if slope is None:
        return g, rho, None
    rho_hat = (rhat - cz[:, None] * nrm) / st[:, None]
    grad = sign[:, None] * nrm - slope[:, None] * rho_hat                   # flat gradient of |z| - f(rho)
    theta = (cz[:, None] * rhat - nrm) / st[:, None]
    n = (lapse * np.einsum("ij,ij->i", grad, rhat))[:, None] * rhat + np.einsum("ij,ij->i", grad, theta)[:, None] * theta
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return g, rho, g * np.einsum("ij,ij->i", p, n)


def ray(model, light, R, alpha, psi, samples=65536, window=0.315, ff=0.0, slopes=(), ffmode=0):
    """Plane, surface (vertical electron depth one) and distributed-emission Y for one backward ray. Returns a dict.

    SCIENCE-01/07 additions: slopes, a sequence of limb slopes b evaluated directly on the same samples (keys 'plane@b', 'es@b',
    'volume@b', each with source (1 + b tau) / (1 + 2b/3) or law (1 + b mu) / (1 + 2b/3)); ffmode 1 puts free-free in the extinction
    only (0, the /06 behaviour, also adds it to the vertical depth of the source)."""
    nrm = frame(alpha, psi)
    amp = math.hypot(nrm[0], nrm[1])
    root = math.atan2(nrm[0], -nrm[1])
    E, L, h, us, ws = orbit(R, alpha)
    end = (us.size - 1) * h
    out = {"plane": 0.0, "es": 0.0, "volume": 0.0, "coverP": 0.0, "coverES": 0.0, "wall": 0.0, "muz": np.nan, "mu_es": np.nan,
           "rho_es": np.nan, "g_es": np.nan, "E": E}
    if E <= 0:
        return out
    for b in slopes:
        out["plane@%g" % b] = out["es@%g" % b] = out["volume@%g" % b] = 0.0
    tau, got_es = 0.0, False
    rr, HH, ee, ff_t, fc = model["rho"], model["H"], model["es"], model["ff"], model["face"]
    mid = root
    while mid - window < end:
        if not out["coverP"] and mid <= end:
            u, w = hermite(us, ws, h, np.array([mid]))
            if 1 / 200 <= u[0] <= 1 / 6:
                g, rho, mu = kinematics(np.array([mid]), u, w, E, L, nrm, np.zeros(1), np.ones(1))
                out.update(coverP=1.0, muz=abs(mu[0]), plane=float(light.Y(rho, g)[0] * (1 + LIMB * abs(mu[0])) / NORM))
                for b in slopes:
                    out["plane@%g" % b] = float(light.Y(rho, g)[0] * (1 + b * abs(mu[0])) / (1 + 2 * b / 3))
        lo, hi = max(0.0, mid - window), min(end, mid + window)
        if hi > lo and tau < 30:
            d = (hi - lo) / samples
            p = lo + (np.arange(samples) + 0.5) * d
            u, w = hermite(us, ws, h, p)
            cz = nrm[0] * np.cos(p) + nrm[1] * np.sin(p)
            st = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
            rho = st / np.where(u > 0, u, np.nan)
            z = np.abs(cz) / np.where(u > 0, u, np.nan)
            ok = (u > 0) & (rho >= rr[0]) & (rho <= OUTER)
            if ok.any():
                i = np.flatnonzero(ok)
                ro, zz = rho[i], z[i]
                Hh, col, face, cff = np.interp(ro, rr, HH), np.interp(ro, rr, ee), np.interp(ro, rr, fc), np.interp(ro, rr, ff_t)
                s = zz / Hh
                from math import erfc
                verfc = np.vectorize(erfc)
                tv = col * verfc(s / math.sqrt(2)) + (ff * cff * verfc(s) if ffmode == 0 else 0.0)
                # entering through the outer rim inside the photosphere: an opaque, unlit wall (flagged; the tracer does the same)
                if i[0] > 0 and rho[i[0] - 1] > OUTER and tv[0] >= 1 and tau < 30:
                    out["wall"] = math.exp(-tau)
                    tau = 40
                    break
                g, _, _ = kinematics(p[i], u[i], w[i], E, L, nrm)
                k = (col * math.sqrt(2 / math.pi) * np.exp(-s * s / 2) + ff * cff * 2 / math.sqrt(math.pi) * np.exp(-s * s)) / Hh
                dt = k * d / (g * L * u[i] ** 2)
                before = tau + np.cumsum(dt) - dt
                yy = light.Y(ro, g)
                att = np.exp(-before) * -np.expm1(-dt)
                src = yy * (1 + LIMB * tv) / NORM
                out["volume"] += float(np.sum(src * att))
                for b in slopes:
                    out["volume@%g" % b] += float(np.sum(yy * (1 + b * tv) / (1 + 2 * b / 3) * att))
                tau += float(dt.sum())
                if not got_es:
                    inside = np.flatnonzero((zz <= face) & (face > 0))
                    if inside.size:
                        j = inside[0]
                        a = p[i[j]] - d if i[j] == 0 or j == 0 else p[i[j] - 1]
                        b = p[i[j]]
                        for _ in range(60):
                            m = 0.5 * (a + b)
                            um, _ = hermite(us, ws, h, np.array([m]))
                            czm = nrm[0] * math.cos(m) + nrm[1] * math.sin(m)
                            rm = math.sqrt(1 - czm * czm) / um[0]
                            if abs(czm) / um[0] <= np.interp(rm, rr, fc) and rr[0] <= rm <= OUTER:
                                b = m
                            else:
                                a = m
                        ub, wb = hermite(us, ws, h, np.array([b]))
                        czb = nrm[0] * math.cos(b) + nrm[1] * math.sin(b)
                        rb = math.sqrt(1 - czb * czb) / ub[0]
                        jj = np.clip(np.searchsorted(rr, rb) - 1, 0, rr.size - 2)
                        slope = (fc[jj + 1] - fc[jj]) / (rr[jj + 1] - rr[jj])
                        g, rho_b, mu = kinematics(np.array([b]), ub, wb, E, L, nrm, np.array([slope]), np.array([1.0 if czb > 0 else -1.0]))
                        got_es = True
                        out.update(coverES=1.0, mu_es=float(mu[0]), rho_es=float(rho_b[0]), g_es=float(g[0]),
                                   es=float(light.Y(rho_b, g)[0] * (1 + LIMB * mu[0]) / NORM))
                        for bb in slopes:
                            out["es@%g" % bb] = float(light.Y(rho_b, g)[0] * (1 + bb * mu[0]) / (1 + 2 * bb / 3))
        if got_es and tau > 30 and out["coverP"]:
            break
        mid += math.pi
    out["coverV"] = 1 - math.exp(-min(tau, 700))
    return out


def compare(probe_file, tracer_csv, out_csv, samples=65536):
    """Reference values for each (R, alpha, psi) in probe_file next to the tracer's probe-mode rows."""
    import csv
    model, light = read_model(), Light()
    probes = np.loadtxt(probe_file, ndmin=2)
    tr = np.genfromtxt(tracer_csv, delimiter=",", names=True)
    rows = []
    for (R, a, p), t in zip(probes, tr):
        r = ray(model, light, R, a, p, samples=samples)
        rows.append([R, a, p, t["plane"], r["plane"], t["es"], r["es"], t["volume"], r["volume"], t["coverP"], r["coverP"], t["coverES"],
                     r["coverES"], t["wall"], r["wall"], r["muz"], r["mu_es"]])
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["R", "alpha", "psi", "plane_cpp", "plane_ref", "es_cpp", "es_ref", "vol_cpp", "vol_ref", "cp_cpp", "cp_ref", "ce_cpp",
                    "ce_ref", "wall_cpp", "wall_ref", "muz_ref", "mu_es_ref"])
        w.writerows(rows)
    return np.array(rows)


if __name__ == "__main__":
    if sys.argv[1] == "probes":
        compare(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 65536)
