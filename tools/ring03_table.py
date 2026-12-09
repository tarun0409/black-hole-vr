"""RING-01/03: float64 orbit tables for near-critical escaping rays, and their float32 lookup (numpy emulation).

For a radially falling observer at radius r the orbit of a ray depends only on its launch angle alpha, i.e. on
the signed critical distance delta = alpha_c - alpha (escaping side delta > 0). The table stores, on a grid in
l = ln(delta) (uniform) and an orbit-angle coordinate y (uniform), four float64 quantities computed from the
closed form of tools/ring02_orbit.py and stored as float32:
    u           inverse radius
    u_phi       du/dphi at fixed delta
    d1, d2      du/dl and d^2u/dl^2 at fixed phi      (w = du/dalpha = -d1 / delta, v = (d2 - d1) / delta^2)
and a 1D table phi_end(l): the orbit angle at escape (u = 0). A crossing at phi is valid when phi < phi_end.
Two orbit-angle coordinates are compared:
    plain   y = phi
    shear   y = phi + l   (the strong-deflection shift: the departing leg is nearly a function of phi + ln delta)
Lookups are bilinear in (l, y) with float32 weights (the GPU's arithmetic), against float64 truth.
Scope: the escaping side only (where higher-order crossings meet the disk; RING-01/02 section 2); captured and
excluded rays, and every ordinary ray, keep the RK4 solver.
"""
from math import pi
import time

import numpy as np

import ring02_orbit as orb

DEFAULT = dict(n_l=512, n_y=4096, delta_min=1e-12, delta_max=0.05, y_max=34.0, mode="plain")


def exact(r, alpha_c, delta, phi):
    """Float64 u at (delta, phi) arrays of the same shape, and phi_end per delta."""
    delta = np.asarray(delta, float)
    phi = np.asarray(phi, float)
    o = orb.Orbits(r, (alpha_c - delta).ravel(), alpha_c)
    u = o.u_at(phi.reshape(delta.size, -1) if phi.size != delta.size else phi.ravel())
    return u.reshape(phi.shape), o.phi_end.reshape(delta.shape), o


def build(r, n_l=512, n_y=4096, delta_min=1e-12, delta_max=0.05, y_max=34.0, mode="plain", h_l=1e-3, h_phi=1e-4):
    began = time.perf_counter()
    alpha_c = orb.critical_alpha(r)
    l = np.linspace(np.log(delta_min), np.log(delta_max), n_l)
    if mode == "shear":   # y = phi + l spans [l_min, max(phi_end + l)]
        pe = orb.Orbits(r, alpha_c - np.exp(l), alpha_c).phi_end
        y = np.linspace(l[0], float(np.max(pe + l)) + 0.25, n_y)
    else:
        y = np.linspace(0.0, y_max, n_y)
    L, Y = np.meshgrid(l, y, indexing="ij")
    phi = Y - (L if mode == "shear" else 0.0)

    def u_of(ls, ph):
        o = orb.Orbits(r, alpha_c - np.exp(ls), alpha_c)
        return o.u_at(ph), o.phi_end

    u0, phi_end = u_of(l, phi)
    up, _ = u_of(l + h_l, phi)
    um, _ = u_of(l - h_l, phi)
    uf, _ = u_of(l, phi + h_phi)
    ub, _ = u_of(l, phi - h_phi)
    t_cpu = time.perf_counter() - began
    table = np.stack((u0, (uf - ub) / (2 * h_phi), (up - um) / (2 * h_l), (up - 2 * u0 + um) / h_l ** 2), -1)
    meta = dict(r=float(r), alpha_c=alpha_c, l0=float(l[0]), dl=float(l[1] - l[0]), y0=float(y[0]), dy=float(y[1] - y[0]),
                n_l=n_l, n_y=n_y, mode=mode, delta_min=delta_min, delta_max=delta_max, y_max=y_max, cpu_s=t_cpu)
    return table, phi_end, meta


def lookup(table, phi_end, meta, delta, phi, storage=np.float32, weights=np.float32):
    """Bilinear lookup as the shader does it: float32 table, float32 cell fractions (or float64 for separation)."""
    t = table.astype(storage)
    delta = np.asarray(delta, float)
    phi = np.asarray(phi, float)
    l = np.log(np.clip(delta, meta["delta_min"], meta["delta_max"]))
    y = phi + (l if meta["mode"] == "shear" else 0.0)
    fl = ((l - meta["l0"]) / meta["dl"]).astype(weights)
    fy = ((y - meta["y0"]) / meta["dy"]).astype(weights)
    i = np.clip(np.floor(fl).astype(int), 0, meta["n_l"] - 2)
    j = np.clip(np.floor(fy).astype(int), 0, meta["n_y"] - 2)
    a, b = (fl - i).astype(weights), (fy - j).astype(weights)
    a, b = a[..., None], b[..., None]
    v = (t[i, j] * (1 - a) * (1 - b) + t[i + 1, j] * a * (1 - b) + t[i, j + 1] * (1 - a) * b + t[i + 1, j + 1] * a * b)
    pe = np.interp(l, meta["l0"] + meta["dl"] * np.arange(meta["n_l"]), phi_end.astype(storage).astype(float))
    return v.astype(float), pe


def build_split(r, n_l=256, n_p=1024, n_s=1024, delta_min=1e-12, delta_max=0.05, h_l=1e-3, h_phi=1e-4):
    """Two tables sharing the l rows: plain (y = phi) for phi < phi_end / 2 (the incoming leg, where u depends on
    phi alone) and sheared (y = phi + l) for phi >= phi_end / 2 (the departing leg, where u depends on phi + l).
    The split lies inside the winding, where u ~ 1/3 and both are accurate."""
    began = time.perf_counter()
    alpha_c = orb.critical_alpha(r)
    l = np.linspace(np.log(delta_min), np.log(delta_max), n_l)
    pe = orb.Orbits(r, alpha_c - np.exp(l), alpha_c).phi_end
    mid = 0.5 * pe
    yp = np.linspace(0.0, float(mid.max()) + 0.25, n_p)
    ys = np.linspace(float((mid + l).min()) - 0.25, float((pe + l).max()) + 0.25, n_s)
    out = []
    for y, shear in ((yp, False), (ys, True)):
        L, Y = np.meshgrid(l, y, indexing="ij")
        phi = Y - (L if shear else 0.0)

        def u_of(ls, ph):
            return orb.Orbits(r, alpha_c - np.exp(ls), alpha_c).u_at(ph)
        u0, up, um = u_of(l, phi), u_of(l + h_l, phi), u_of(l - h_l, phi)
        uf, ub = u_of(l, phi + h_phi), u_of(l, phi - h_phi)
        out.append(np.stack((u0, (uf - ub) / (2 * h_phi), (up - um) / (2 * h_l), (up - 2 * u0 + um) / h_l ** 2), -1))
    meta = dict(r=float(r), alpha_c=alpha_c, l0=float(l[0]), dl=float(l[1] - l[0]), yp0=float(yp[0]), dyp=float(yp[1] - yp[0]),
                ys0=float(ys[0]), dys=float(ys[1] - ys[0]), n_l=n_l, n_p=n_p, n_s=n_s, delta_min=delta_min, delta_max=delta_max,
                mode="split", cpu_s=time.perf_counter() - began)
    return out, pe, meta


def lookup_split(tables, phi_end, meta, delta, phi, storage=np.float32, weights=np.float32):
    delta = np.asarray(delta, float)
    phi = np.asarray(phi, float)
    l = np.log(np.clip(delta, meta["delta_min"], meta["delta_max"]))
    pe = np.interp(l, meta["l0"] + meta["dl"] * np.arange(meta["n_l"]), phi_end.astype(storage).astype(float))
    shear = phi >= 0.5 * pe
    res = np.zeros(delta.shape + (4,))
    for k, (tab, y, y0, dy, n) in enumerate(((tables[0], phi, meta["yp0"], meta["dyp"], meta["n_p"]),
                                             (tables[1], phi + l, meta["ys0"], meta["dys"], meta["n_s"]))):
        sel = shear if k else ~shear
        t = tab.astype(storage)
        fl = ((l[sel] - meta["l0"]) / meta["dl"]).astype(weights)
        fy = ((y[sel] - y0) / dy).astype(weights)
        i = np.clip(np.floor(fl).astype(int), 0, meta["n_l"] - 2)
        j = np.clip(np.floor(fy).astype(int), 0, n - 2)
        a, b = (fl - i).astype(weights)[:, None], (fy - j).astype(weights)[:, None]
        res[sel] = (t[i, j] * (1 - a) * (1 - b) + t[i + 1, j] * a * (1 - b) + t[i, j + 1] * (1 - a) * b + t[i + 1, j + 1] * a * b)
    return res, pe
