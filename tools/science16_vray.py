"""SCIENCE-01/16 V along a curved ray with the electron density and total extinction of the solved gas (after tools/science15_vray).

/15 used dt_total = dt_es (1 + kappa_ff/kappa_es) with a constant kappa_es = 0.034 m^2/kg. Once hydrogen recombines that constant is only a mass coordinate. Here the
geometry gives the mass per path length through the old coordinate (d tau_old = 0.034 rho ds, exact by construction of the /12 tables), the gas is located by the column
mass m = tau_old/0.034 above the point, and
    d tau_nu = d tau_old [kappa_es(r, m) + kappa_a(r, m, nu)]/0.034,     d tau_es,new = d tau_old kappa_es(r, m)/0.034
with both opacities from the same tables as the source (tools/science16_source). The path is refined until no step that any wavelength can still see has more than dt_max of
ITS OWN total extinction, and it ends when every wavelength of every source is beyond depth 40, not at a fixed electron depth.
Observed wavelengths every 5 nm (LAM). The prescribed source is integrated on the same path with the old electron extinction, as the check against the cached tracer.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_source as SO  # noqa: E402
import science15_vray as V15  # noqa: E402

VR, A = V15.VR, V15.A
WINDOW, LIMB, TAU_END = V15.WINDOW, V15.LIMB, 40.0
geometry, lnplanck = V15.geometry, V15.lnplanck


def grid(step=5.0):
    return np.arange(360.0 + step / 2, 830.0, step)


class Source:
    """One table set; every quantity is read at the ray's column mass (tau_old) in both neighbouring radii, S relative to B(T_eff)."""

    def __init__(self, path, lam_obs=None):
        with np.load(path) as z:
            self.r, self.lam, self.mu = z["main_r"], z["lam_em"], z["mu_s"]
            self.Teff, self.tau0 = z["main_Teff"], A.KAPPA_ES * z["main_m0"]
            self.rel = z["main_lnS"].astype(float) - lnplanck((A.C_L / (self.lam * 1e-9))[None, :], self.Teff[:, None])[:, :, None]
            self.lnk, self.es = z["main_lnk"].astype(float), z["main_es"]
        self.T_film = V15.F14.FI.light()[1]
        self.obs = grid() if lam_obs is None else lam_obs
        lam, c, _ = SO.cmf()
        self.ybar, self.k = np.interp(self.obs, lam, c[:, 1]), SO.convention_constant()
        self.L, self.Lm, self.Ll = np.log(self.r), np.log(self.mu), np.log(self.lam)

    def columns(self, r, tv):
        lr = np.log(np.clip(r, self.r[0], self.r[-1]))
        i = np.clip(np.searchsorted(self.L, lr) - 1, 0, self.L.size - 2)
        f = (lr - self.L[i]) / (self.L[i + 1] - self.L[i])
        out = []
        for d, w in ((0, 1 - f), (1, f)):
            lm = np.log(np.clip(tv / self.tau0[i + d], self.mu[0], 1.0))
            j = np.clip(np.searchsorted(self.Lm, lm) - 1, 0, self.Lm.size - 2)
            out.append((i + d, w, j, (lm - self.Lm[j]) / (self.Lm[j + 1] - self.Lm[j])))
        return out

    def scattering(self, cols):
        """kappa_es/0.034."""
        return sum(w * ((1 - f) * self.es[i, j] + f * self.es[i, j + 1]) for i, w, j, f in cols)

    def read(self, tab, cols, lam_em):
        ll = np.log(np.clip(lam_em, self.lam[0], self.lam[-1]))
        k = np.clip(np.searchsorted(self.Ll, ll) - 1, 0, self.Ll.size - 2)
        fl = (ll - self.Ll[k]) / (self.Ll[k + 1] - self.Ll[k])
        v = 0.0
        for i, w, j, f in cols:
            for dj, wj in ((0, 1 - f), (1, f)):
                q = (w * wj)[:, None]
                v = v + q * ((1 - fl) * tab[i[:, None], k, (j + dj)[:, None]] + fl * tab[i[:, None], k + 1, (j + dj)[:, None]])
        return v

    def extinction(self, r, tv, lam_em):
        """(total, electron) extinction over 0.034 m^2/kg."""
        c = self.columns(r, tv)
        e = self.scattering(c)
        return e[:, None] + np.exp(self.read(self.lnk, c, lam_em)), e

    def source(self, r, tv, lam_em):
        return np.exp(self.read(self.rel, self.columns(r, tv), lam_em) + lnplanck(A.C_L / (lam_em * 1e-9), self.T_film(r)[:, None]))

    def Y(self, Inu):
        return self.k * (Inu * A.C_L / (self.obs * 1e-9) ** 2 * self.ybar).sum(-1) * (self.obs[1] - self.obs[0])


def refine(ctx, lo, hi, srcs, dt_max, dlk, n0, tau0, told):
    """Edges on [lo, hi]: every step that the prescribed control or any source at one of three wavelengths can still see has depth <= dt_max there."""
    e = np.linspace(lo, hi, n0 + 1)
    for _ in range(14):
        m = 0.5 * (e[1:] + e[:-1])
        G = geometry(ctx, np.concatenate([m, e]))
        km, ke = G["dtdp"][:m.size], G["dtdp"][m.size:]
        d = np.diff(e)
        kmax = np.maximum(km, np.maximum(ke[1:], ke[:-1]))
        live = km > 0
        dt, before = kmax * d, told + np.concatenate([[0.0], np.cumsum(km * d)[:-1]])
        lit = before < TAU_END
        need = np.where(lit, dt, 0.0)
        if live.any():
            r_, g_, t_ = (G[k][:m.size][live] for k in ("ro", "g", "tv"))
            for s, t0 in zip(srcs, tau0):
                j = [0, s.obs.size // 2, s.obs.size - 1]
                x, _ = s.extinction(r_, t_, s.obs[None, j] * g_[:, None])
                for q in range(3):
                    f = np.zeros(m.size)
                    f[live] = x[:, q]
                    see = t0[j[q]] + np.concatenate([[0.0], np.cumsum(km * d * f)[:-1]]) < TAU_END
                    need = np.maximum(need, np.where(see, dt * f, 0.0))
                    lit |= see
        with np.errstate(divide="ignore", invalid="ignore"):
            lk = np.abs(np.log(np.maximum(ke[1:], 1e-300) / np.maximum(ke[:-1], 1e-300)))
        want = np.maximum(need / dt_max, np.where(dt > 1e-9, np.minimum(lk, 20.0) / dlk, 0.0))
        n = np.where(lit, np.clip(np.ceil(want), 1, 16), 1).astype(int)
        n = np.where((before + dt < 1e-12) & (dt <= 1e-9), 1, n)
        if n.max() == 1 or e.size > 400000:
            return e
        idx = np.repeat(np.arange(m.size), n)
        frac = np.arange(idx.size) - np.repeat(np.concatenate([[0], np.cumsum(n)[:-1]]), n)
        e = np.append(e[idx] + d[idx] * frac / n[idx], hi)
    return e


def march(srcs, G, dt, state):
    """Add one window's samples (geometry arrays and d tau_old) to the running intensities. state: dict with told, V_old, I, tnu, tes (lists per source)."""
    light = state["light"]
    bef = state["told"] + np.cumsum(dt) - dt
    s_ = bef < TAU_END
    if s_.any():
        tv, ro, g = (G[k][s_] for k in ("tv", "ro", "g"))
        state["V_old"] += float((light.Y(ro, g) * (1 + LIMB * tv) / (1 + 2 * LIMB / 3) * np.exp(-bef[s_]) * -np.expm1(-dt[s_])).sum())
    for k, s in enumerate(srcs):
        for a in range(0, dt.size, 20000):                                    # blocks bound the memory
            if state["tnu"][k].min() > TAU_END:
                break
            q = slice(a, a + 20000)
            tv, ro, g, d0 = G["tv"][q], G["ro"][q], G["g"][q], dt[q]
            lam = s.obs[None, :] * g[:, None]
            x, es = s.extinction(ro, tv, lam)
            d = d0[:, None] * x
            b = state["tnu"][k] + np.cumsum(d, axis=0) - d
            state["I"][k] += (g[:, None] ** 3 * s.source(ro, tv, lam) * np.exp(-np.minimum(b, 700)) * -np.expm1(-d)).sum(0)
            state["tnu"][k] = state["tnu"][k] + d.sum(0)
            c = state["tes"][k] + np.cumsum(d0 * es)
            if state["one"][k] is None and c[-1] >= 1:                        # where the new electron depth reaches 1 along this ray
                i = int(np.argmax(c >= 1))
                state["one"][k] = {"r": float(ro[i]), "tau_old_vertical": float(tv[i]), "tau_old_path": float(state["told"] + np.cumsum(dt)[a + i])}
            state["tes"][k] = float(c[-1])
    state["told"] += float(dt.sum())


def ray(srcs, model_dat, vprof, R, alpha, psi, dt_max=0.1, dlk=0.4, n0=2048):
    VR.R12.install()
    vt = VR.R12.anchored(VR.ST.read_table(vprof), model_dat)
    model, var = VR.R10.setup(model_dat, 2.0)
    nrm = VR.SR.frame(alpha, psi)
    E, L, h, us, ws = VR.SR.orbit(R, alpha)
    end = (us.size - 1) * h
    st = {"light": VR.SR.Light(), "told": 0.0, "V_old": 0.0, "I": [np.zeros(s.obs.size) for s in srcs], "tnu": [np.zeros(s.obs.size) for s in srcs], "tes": [0.0] * len(srcs), "one": [None] * len(srcs)}
    steps = 0
    if E > 0:
        ctx = (model, var, vt, nrm, E, L, h, us, ws)
        mid = math.atan2(nrm[0], -nrm[1])
        while mid - WINDOW < end and (st["told"] < TAU_END or min(t.min() for t in st["tnu"]) < TAU_END):
            lo, hi = max(0.0, mid - WINDOW), min(end, mid + WINDOW)
            if hi > lo:
                e = refine(ctx, lo, hi, srcs, dt_max, dlk, n0, st["tnu"], st["told"])
                G = geometry(ctx, 0.5 * (e[1:] + e[:-1]))
                dt = G["dtdp"] * np.diff(e)
                keep = np.flatnonzero(dt > 0)
                steps += keep.size
                march(srcs, {k: G[k][keep] for k in ("tv", "ro", "g")}, dt[keep], st)
            mid += math.pi
    return {"V_old": st["V_old"], "V_new": [float(s.Y(i)) for s, i in zip(srcs, st["I"])], "steps": steps, "tau_old": st["told"], "tau_es_new": st["tes"], "tau_es_new_1": st["one"],
            "tau_nu_min": [float(t.min()) for t in st["tnu"]]}


def slab(path, i, u, n=60000):
    """Flat-slab limit at table radius index i and angle u: the straight path through both halves of the slab, same readers, no redshift; I_nu on s.obs*g for g = 1, 4.4, 7
    against the emergent table (log-interpolated in wavelength)."""
    s = Source(path)
    with np.load(path) as z:
        tab, us = z["main_I"][i], z["u"]
    mf = np.concatenate([[0.0], np.geomspace(1e-12, 0.5, n // 4), 1 - np.geomspace(0.5, 1e-7, n // 4)[1:], [1.0]])
    mf = np.concatenate([mf, 2 - mf[-2::-1]])
    mm = 0.5 * (mf[1:] + mf[:-1])
    mh, d0 = np.where(mm <= 1, mm, 2 - mm), np.diff(mf) * s.tau0[i] / u
    ro, tv = np.full(mm.size, s.r[i]), mh * s.tau0[i]
    out = {}
    for g in (1.0, 4.4, 7.0):
        lam = np.broadcast_to(s.obs * g, (mm.size, s.obs.size))
        x, _ = s.extinction(ro, tv, lam)
        d = d0[:, None] * x
        b = np.cumsum(d, 0) - d
        I = (s.source(ro, tv, lam) * np.exp(-np.minimum(b, 700)) * -np.expm1(-d)).sum(0)
        j = int(np.argmin(abs(us - u)))
        ref = np.exp(np.interp(np.log(s.obs * g), s.Ll, np.log(tab[:, j])))
        out[f"{g:g}"] = [float((I / ref - 1).min()), float((I / ref - 1).max())]
    return out
