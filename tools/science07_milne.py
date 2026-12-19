"""SCIENCE-01/07 Milne benchmark: the emergent angular law of a conservative, semi-infinite, plane-parallel scattering atmosphere.

Solved numerically here (no tables are read), by the Feautrier method on the azimuth-averaged transfer equation:

  isotropic   S(tau)      = 1/2 int_-1^1 I dmu'
  Thomson     S_l(tau, mu) = 3/8 int_-1^1 { [2 (1 - mu^2)(1 - mu'^2) + mu^2 mu'^2] I_l(mu') + mu^2 I_r(mu') } dmu'
  (Rayleigh   S_r(tau, mu) = 3/8 int_-1^1 { mu'^2 I_l(mu') + I_r(mu') } dmu'
   matrix)    I = I_l + I_r; polarisation (I_r - I_l) / I.  Both kernels conserve energy exactly.

  u = (I(+mu) + I(-mu)) / 2 on double-Gauss nodes, mu^2 u'' = u - S, no incident light at tau = 0 (mu u' = u), and the diffusion limit
  I -> c (tau + q + mu), unpolarised, at the base. Second-order boundary conditions. The emergent intensity at any mu is the formal
  solution of the converged source, int S(tau, mu) e^(-tau/mu) dtau / mu, with exact weights for a piecewise linear source.

Checks against classical results (Chandrasekhar 1960), printed by main(): for isotropic scattering the emergent law is proportional to
H(mu) with H(1) = 2.9078 and the Hopf constant q(inf) = 0.7104; for Thomson scattering the limb polarisation is 11.71% at mu = 0.
The flux-normalised law f(mu) = I(mu) / (2 int_0^1 I mu dmu) has 2 int f mu dmu = 1, like the linear laws (1 + b mu) / (1 + 2b/3).
Usage: python tools/science07_milne.py OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np


def nodes(m):
    """Double-Gauss: Gauss-Legendre with m points on (0, 1)."""
    x, w = np.polynomial.legendre.leggauss(m)
    return 0.5 * (x + 1), 0.5 * w


def kernel(mu, w, kind):
    """Matrix K so that S(at mu) = K @ u over nodes (u stacked l then r for Thomson)."""
    m = mu.size
    if kind == "isotropic":
        return np.broadcast_to(w, (m, m)).copy()
    ll = 0.75 * w[None, :] * (2 * (1 - mu[:, None] ** 2) * (1 - mu[None, :] ** 2) + mu[:, None] ** 2 * mu[None, :] ** 2)
    lr = 0.75 * w[None, :] * mu[:, None] ** 2 * np.ones((m, m))
    rl = 0.75 * w[None, :] * mu[None, :] ** 2 * np.ones((m, m))
    rr = 0.75 * w[None, :] * np.ones((m, m))
    return np.block([[ll, lr], [rl, rr]])


def source_at(mu_out, mu, w, u, kind):
    """Source at arbitrary cosines mu_out from node u (depth x n)."""
    m = mu.size
    if kind == "isotropic":
        s = u @ w
        return np.repeat(s[:, None], mu_out.size, 1), None
    ul, ur = u[:, :m], u[:, m:]
    a = 0.75 * (ul @ (w * 2 * (1 - mu ** 2)))
    bq = 0.75 * (ul @ (w * mu ** 2))
    c = 0.75 * (ur @ w)
    sl = a[:, None] * (1 - mu_out[None, :] ** 2) + (bq[:, None] + c[:, None]) * mu_out[None, :] ** 2
    sr = np.repeat((bq + c)[:, None], mu_out.size, 1)
    return sl, sr


def solve(kind="thomson", m=24, depth=(1e-6, 1e4, 600)):
    mu, w = nodes(m)
    tau = np.concatenate([[0.0], np.geomspace(*depth)])
    n = m if kind == "isotropic" else 2 * m
    mus = mu if kind == "isotropic" else np.concatenate([mu, mu])
    K = kernel(mu, w, kind)
    D = tau.size
    I = np.eye(n)
    M2 = np.diag(mus ** 2)
    # block tridiagonal: A_k u_{k-1} + B_k u_k + C_k u_{k+1} = r_k
    A = np.zeros((D, n, n)); B = np.zeros((D, n, n)); C = np.zeros((D, n, n)); r = np.zeros((D, n))
    d0 = tau[1] - tau[0]
    # top: u1 = u0 + d u0/mu + d^2/(2 mu^2) (u0 - S0)  ->  (I + d/mu + d^2/(2mu^2)(I - K)) u0 - u1 = 0
    B[0] = I + np.diag(d0 / mus) + np.diag(d0 ** 2 / (2 * mus ** 2)) @ (I - K)
    C[0] = -I
    for k in range(1, D - 1):
        dm, dp = tau[k] - tau[k - 1], tau[k + 1] - tau[k]
        f = 2 / (dm + dp)
        A[k] = -M2 * f / dm
        C[k] = -M2 * f / dp
        B[k] = M2 * f * (1 / dm + 1 / dp) + (I - K)
    # base: u_{D-1} = u_D - d c/2 + d^2/(2 mu^2)(u_D - S_D) per component (c = 1); isotropic: whole intensity, u' = c
    dl = tau[-1] - tau[-2]
    grad = 1.0 if kind == "isotropic" else 0.5
    A[-1] = -I
    B[-1] = I + np.diag(dl ** 2 / (2 * mus ** 2)) @ (I - K)
    r[-1] = dl * grad * np.ones(n)
    # block Thomas
    for k in range(1, D):
        f = A[k] @ np.linalg.inv(B[k - 1])
        B[k] = B[k] - f @ C[k - 1]
        r[k] = r[k] - f @ r[k - 1]
    u = np.zeros((D, n))
    u[-1] = np.linalg.solve(B[-1], r[-1])
    for k in range(D - 2, -1, -1):
        u[k] = np.linalg.solve(B[k], r[k] - C[k] @ u[k + 1])
    return {"kind": kind, "mu": mu, "w": w, "tau": tau, "u": u}


def emergent(sol, mu_out):
    """Formal solution I(0, mu) = int S e^(-tau/mu) dtau/mu, piecewise linear S, exact weights; returns I, I_l, I_r."""
    tau, kind = sol["tau"], sol["kind"]
    sl, sr = source_at(mu_out, sol["mu"], sol["w"], sol["u"], kind)
    out = []
    for S in ([sl] if kind == "isotropic" else [sl, sr]):
        total = np.zeros(mu_out.size)
        for j, m in enumerate(mu_out):
            x = tau / m
            e = np.exp(-x)
            dx = np.diff(x)
            # int over a segment of (S0 (1 - s) + S1 s) e^-x dx, s = (x - x0)/dx
            e0, e1 = e[:-1], e[1:]
            small = dx < 1e-6
            w1 = np.where(small, e0 * dx * 0.5, (e0 - e1) / np.where(small, 1, dx) - e1)
            w0 = np.where(small, e0 * dx * 0.5, (e0 - e1) - w1)
            total[j] = np.sum(w0 * S[:-1, j] + w1 * S[1:, j]) + e[-1] * S[-1, j]
        out.append(total)
    if kind == "isotropic":
        return out[0], None, None
    return out[0] + out[1], out[0], out[1]


def law(kind="thomson", m=24, depth=(1e-6, 1e4, 600), grid=2001):
    sol = solve(kind, m, depth)
    mu = np.linspace(0, 1, grid)
    mu[0] = 1e-9
    I, Il, Ir = emergent(sol, mu)
    x, wq = np.polynomial.legendre.leggauss(64)
    xq = 0.5 * (x + 1)
    Iq, _, _ = emergent(sol, xq)
    flux2 = 2 * np.sum(0.5 * wq * Iq * xq)
    res = {"kind": kind, "m": m, "depth": list(depth), "mu": mu.tolist(), "f": (I / flux2).tolist()}
    if Il is not None:
        res["polarisation"] = ((Ir - Il) / I).tolist()
    # Hopf constant from the deep solution: J = 3/4 c (tau + q) with c from the base gradient
    u = sol["u"]
    if kind == "isotropic":
        J = u @ sol["w"]
        res["q_inf_estimate"] = float(J[-1] / 1.0 - sol["tau"][-1])
    return res


def linear(mu, b):
    return (1 + b * np.asarray(mu)) / (1 + 2 * b / 3)


def main(out=None):
    iso = law("isotropic")
    th = law("thomson")
    mu = np.array(iso["mu"])
    fi, ft = np.array(iso["f"]), np.array(th["f"])
    # H(1)/H(0) for isotropic; Thomson limb polarisation; best linear slope by least squares of f against (1 + b mu)/(1 + 2b/3)
    def best_b(f):
        bs = np.linspace(0, 4, 40001)
        err = [np.sum((f - linear(mu, b)) ** 2) for b in bs[::100]]
        b0 = bs[::100][int(np.argmin(err))]
        fine = np.linspace(b0 - 0.02, b0 + 0.02, 4001)
        return float(fine[int(np.argmin([np.sum((f - linear(mu, b)) ** 2) for b in fine]))])
    summary = {
        "isotropic_I1_over_I0": float(fi[-1] / fi[0]),
        "isotropic_q_inf": iso["q_inf_estimate"],
        "thomson_I1_over_I0": float(ft[-1] / ft[0]),
        "thomson_limb_polarisation": float(th["polarisation"][0]),
        "thomson_flux_check": float(2 * np.trapezoid(ft * mu, mu)),
        "thomson_best_linear_slope": best_b(ft),
        "thomson_vs_2.06_max_rel": float(np.max(np.abs(ft / linear(mu, 2.06) - 1))),
        "thomson_vs_1.5_max_rel": float(np.max(np.abs(ft / linear(mu, 1.5) - 1))),
        "thomson_vs_2.06_at": {str(m): float(np.interp(m, mu, ft) / linear(m, 2.06) - 1) for m in (0.0, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0)},
    }
    res = {"summary": summary, "isotropic": iso, "thomson": th}
    if out:
        Path(out).write_text(json.dumps(res, allow_nan=False), encoding="utf-8")
    for k, v in summary.items():
        print(k, v)
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
