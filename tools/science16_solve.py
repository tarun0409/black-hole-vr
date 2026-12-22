"""SCIENCE-01/16 driver: cached states of the matched controls (tools/science16_column), spectra between the continuum edges, and the checks of every state.

  state(case, r, model, law="uniform", **options)   solve or load STATES/KEY.npz; KEY hashes the solver sources, inputs and options
  solve OUT CASE LAW MODELS R[,R...]                solve, check, write OUT/CASE-LAW-MODEL-R.json
  refine OUT CASE MODEL R NAME                      one entry of REFINE at one radius against the main state
  starts OUT CASE MODEL R                           distinct initial temperatures and continuation from neighbours; branches told apart by ln T
  stability OUT CASE MODEL R[,R...] [LAW]           growth rates of the temperature with quasi-static radiation, local criteria, balances at fixed radiation
Models: A fully ionised free-free, B ionisation balance, C = B + H I bound-free, D = C + He I and He II bound-free, N = D + H-.
Electron-scattering coordinate: 'tau_old' = 0.034 m (the /12-/15 coordinate) labels depths; 'tau_es_new' = int kappa_es dm follows the free electrons.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science10_vertical as V  # noqa: E402
import science15_solve as S15  # noqa: E402
import science16_column as C  # noqa: E402

I, A, C15 = C.I, C.A, C.C15
KB, H_PL, C_L, KES = C.KB, C.H_PL, C.C_L, C.KES
BASE = ROOT / "renders/refinements/SCIENCE-01/16"
STATES = BASE / "states"
SRC_HASH = hashlib.sha256(b"".join((ROOT / "tools" / f).read_bytes() for f in ("science16_column.py", "science16_ion.py", "science15_compton.py", "science13_atmos.py", "science11_structure.py", "science12_column.py"))).hexdigest()
R14 = 14.149450944479696
R68 = 68.37623628738322
clean, write, heat = S15.clean, S15.write, S15.heat

def flush_denormals():
    """Results below 1e-308 become zero in this thread (Windows C runtime). The frozen-factor radiation solves are full of them and ran 4.5 times slower; the solutions are bit-identical."""
    try:
        ctypes.CDLL("ucrtbase")._controlfp(0x01000000, 0x03000000)
    except OSError:
        pass


flush_denormals()
OPTS = {"grid": None, "dlny": 0.08, "nmu": 8, "y_lo": 1e-2, "y_scale": 1.0, "n_edge": I.N_EDGE, "nmax": I.NMAX, "w_model": "hhl", "pseudo": False, "gaunt": True, "es_norm": 1.0, "edges": True, "tails": (0.05, 40.0)}
WARM = 9000.0


def main_radii():
    import science13_source as SO
    return SO.radii()


EXTRA = np.array([6.07, 6.15, 6.2, 6.45, 6.8, 46.0, 54.0, 63.4, 74.0, 86.0, 100.0])


def structure(case, r):
    """The /12 column: /15's cached file where it exists, otherwise solved the same way and kept under /16 (nothing is written into earlier iterations)."""
    old, new = S15.STATES / "structures" / f"{case}-{r:.10g}.npz", BASE / "structures" / f"{case}-{r:.10g}.npz"
    if not old.exists() and not new.exists():
        st = A.structure(*S15.BL.CASES[case], r=r, n=3000)
        new.parent.mkdir(parents=True, exist_ok=True)
        t = new.with_suffix(f".{os.getpid()}.npz")
        np.savez_compressed(t, **{k: st[k] for k in ("m", "rho", "T", "z", "x", "mu", "m0", "F0", "Teff", "H", "tau0", "r", "residual")}, Q=st["a"]["Q"][0])
        t.replace(new)
    with np.load(old if old.exists() else new) as z:
        return {k: (z[k] if z[k].ndim else float(z[k])) for k in z.files}


def column(case, r, model, law, o):
    st = structure(case, r)
    w = heat(law, st)
    lv = None if (o["nmax"], o["w_model"]) == (I.NMAX, "hhl") else I.Levels(o["nmax"], o["w_model"])
    c = C.Column(st, w, model, grid=C15.depth_grid(st, **(o["grid"] or {})), y_lo=o["y_lo"], y_hi=S15.top_y(st, law, 1.0) * o["y_scale"], dlny=o["dlny"], nmu=o["nmu"], edges=o["edges"],
                    tails=o["tails"], n_edge=o["n_edge"], lv=lv, pseudo=o["pseudo"], gaunt=o["gaunt"], es_norm=o["es_norm"])
    c.w_heat = w
    return c


def start_T(col, case, r, model, law):
    """Default initial temperatures (name, T, start), tried in order. A: the /12 temperatures with local balance above the thermalisation depth, as /15. Others: the A state;
    with bound-free opacity not below WARM (a cool transparent start lets the hot interior shine through and the first steps overshoot), then warmer and colder variants."""
    if model == "A":
        out = [("balance", col.T12, "balance"), ("/12", col.T12, "none")]
        m, h = main_radii()
        if case in ("skin70-C0.1", "skinmu-C0.1", "none-C1") and min(abs(np.concatenate([m, h]) - r)) < 1e-9:
            a = S15.state(case, r, law, iters=20, save=False)               # cached by /15
            out.insert(0, ("/15", np.exp(np.interp(np.log(col.m), np.log(a.m), np.log(a.T))), "none"))
        return out
    a = state(case, r, "A", law)
    T = np.exp(np.interp(np.log(col.m), np.log(a.m), np.log(a.T)))
    if model == "B":
        return [("A", T, "none"), ("warm12", np.maximum(T, 12000.0), "none"), ("cold", np.minimum(T, col.T12), "none")]
    return [("warm9", np.maximum(T, WARM), "none"), ("warm12", np.maximum(T, 12000.0), "none"), ("A", T, "none"), ("warm7", np.maximum(T, 7000.0), "none"), ("cold", np.minimum(T, col.T12), "none")]


def key_of(case, r, model, law, o, start):
    k = json.dumps([SRC_HASH, case, repr(float(r)), model, law, {a: b for a, b in o.items() if b != OPTS[a]}, start], sort_keys=True, default=list)
    return STATES / f"{case}-{law}-{model}-{r:.8g}-{hashlib.sha256(k.encode()).hexdigest()[:16]}.npz", k


def formal_flux(col):
    """Emergent flux of the exact formal solution at the discrete source, over F0, minus 1."""
    chi, S = col.source(col.J, col.T)
    Ie = A.formal({"tau": cum_tau(col, chi).T, "S": S.T}, col.mu)
    return 2 * math.pi * float((col.wn[:, None] * Ie * col.mu * col.w).sum()) / col.F0 - 1


def on_grid(col, g):
    c = C.Column(col.st, col.w_heat, col.model, grid=g, lv=col.cont.lv, pseudo=col.cont.pseudo, es_norm=col.es_norm)
    for k in ("nu", "h", "y", "wn", "bn", "faces", "edge", "mu", "w", "cont"):
        setattr(c, k, getattr(col, k))
    return c


def load(col, f):
    with np.load(f) as z:
        if "grid_m" in z.files:
            col = on_grid(col, {k: z["grid_" + k] for k in ("m", "rho", "T", "z")})
        col.J, col.T, col.lam, col.seconds, col.start = z["J"], z["T"], 1.0, float(z["seconds"]), str(z["start"])
        col.hist, col.tried = json.loads(str(z["hist"])), json.loads(str(z["tried"]))
    col.converged = C.accepted(col.hist)
    return col


def settled(h):
    """Balanced to 1e-6 F0 with steps below 1e-5, but not accepted by /15's rule: the last joint step was not taken in full, because it left negative photon numbers in cells that hold no energy."""
    return bool(h["dlnT"] is not None and h["int_abs"] is not None and h["J_resid"] is not None and h["dlnT"] < 1e-5 and h["int_abs"] < 1e-6 and h["J_resid"] < 1e-5)


def state(case, r, model, law="uniform", T0=None, tag="", save=True, iters=70, tries=3, **opt):
    """T0: function of the column giving one initial temperature (tag names it); otherwise the default sequence, stopping at the first accepted state."""
    o = OPTS | opt
    col = column(case, r, model, law, o)
    f, key = key_of(case, r, model, law, o, tag)
    if f.exists():
        return load(col, f)
    starts = [(tag, T0(col), "none")] if T0 is not None else start_T(col, case, r, model, law)[:tries]
    if law != "uniform" and T0 is None and model != "A":
        starts.append(("uniform law", None, "none"))
    tried, best = [], None
    for name, T, kind in starts:
        try:
            if T is None:
                a = state(case, r, model)
                T = np.exp(np.interp(np.log(col.m), np.log(a.m), np.log(a.T)))
            with np.errstate(all="ignore"):
                col.solve(T, iters=iters, start=kind)
        except np.linalg.LinAlgError as e:                                    # opacities beyond double range in a cold start: the next start is tried
            tried.append({"start": name, "converged": False, "iterations": None, "int_abs": None, "dlnT": None, "seconds": None, "error": str(e)})
            continue
        h = clean(col.hist)
        tried.append({"start": name, "converged": C.accepted(h) if h[-1]["dlnT"] is not None else False, "iterations": h[-1]["it"], "int_abs": h[-1]["int_abs"], "dlnT": h[-1]["dlnT"], "seconds": col.seconds})
        good = tried[-1]["int_abs"] is not None and np.isfinite(col.T).all() and np.isfinite(col.J).all()
        if good and (best is None or tried[-1]["converged"] or tried[-1]["int_abs"] < best[3]):
            best = (col.J, col.T, h, tried[-1]["int_abs"], name)
        if tried[-1]["converged"] or settled(h[-1]):
            break
    if best is None:
        raise RuntimeError(f"no finite state for {case} {model} {law} {r}")
    col.J, col.T, col.hist, col.start = best[0], best[1], best[2], best[4]
    col.converged, col.lam, grid = C.accepted(col.hist), 1.0, {}
    for _ in range(2):                                                        # nodes added at a front the depth grid does not resolve
        if not col.converged or abs(formal_flux(col)) < 3e-4:
            break
        g = C.refined_grid(col, col.T, most=900)
        if g is None:
            break
        c = on_grid(col, g[0])
        with np.errstate(all="ignore"):
            c.solve(np.exp(np.interp(np.log(c.m), np.log(col.m), np.log(col.T))), iters=iters)
        h = clean(c.hist)
        tried.append({"start": "refined depth", "converged": C.accepted(h) if h[-1]["dlnT"] is not None else False, "iterations": h[-1]["it"], "int_abs": h[-1]["int_abs"], "dlnT": h[-1]["dlnT"], "seconds": c.seconds, "D": c.m.size})
        if not tried[-1]["converged"]:
            break
        c.w_heat, c.hist, c.start, c.converged = col.w_heat, h, col.start, True
        col, grid = c, {"grid_" + k: g[0][k] for k in ("m", "rho", "T", "z")}
    col.tried, col.seconds = tried, sum(t["seconds"] or 0 for t in tried)
    if save:
        f.parent.mkdir(parents=True, exist_ok=True)
        t = f.with_suffix(f".{os.getpid()}.npz")
        np.savez_compressed(t, J=col.J, T=col.T, seconds=col.seconds, hist=json.dumps(col.hist), tried=json.dumps(clean(tried)), start=col.start, key=key, **grid)
        t.replace(f)
    return col


# ---------------------------------------------------------------- spectra: smooth interpolation inside each segment between edges
def segments(col):
    """First and last+1 cell of every segment between edges."""
    b = np.concatenate([[0], np.searchsorted(col.faces, col.edge * (1 - 1e-9)), [col.nu.size]]).astype(int)
    return np.unique(b)


def within(col, ly, nu):
    """Lagrange interpolation of ly (.., F) in ln nu with up to four cells of the segment that holds nu (extrapolated by half a cell to the edges)."""
    b, lx = segments(col), np.log(col.nu)
    x = np.log(nu)
    out = np.empty(ly.shape[:-1] + (x.size,))
    for j, v in enumerate(x):
        s = int(np.clip(np.searchsorted(b, np.searchsorted(col.faces, nu[j], side="right") - 1, side="right") - 1, 0, b.size - 2))
        i0, i1 = b[s], b[s + 1]
        n = min(4, i1 - i0)
        k = int(np.clip(np.searchsorted(lx[i0:i1], v) - n // 2, 0, i1 - i0 - n)) + i0
        p = lx[k:k + n]
        w = [np.prod([(v - p[q]) / (p[m] - p[q]) for q in range(n) if q != m]) for m in range(n)]
        out[..., j] = sum(wk * ly[..., k + m] for m, wk in enumerate(w))
    return out


def spectrum(col, lam_nm, parts=False):
    """chi, S, ka, J (D, L) at wavelengths lam_nm: opacities and thermal emission exact at the wavelength, J and the relative exchange interpolated inside the segment."""
    nu = C_L / (np.asarray(lam_nm, float) * 1e-9)
    X = col.bn * col.exch(col.J, col.T)[0]
    q = np.clip(nu, col.faces[0], col.faces[-1] * (1 - 1e-12))
    inside = nu <= col.faces[-1]
    J = np.where(inside, np.exp(np.clip(within(col, np.log(np.maximum(col.J, 1e-300)), q), -690, 690)), 1e-300)
    J = np.where(nu < col.faces[0], J * (nu / col.faces[0]) ** 2, J)
    rel = np.where(inside, within(col, X / np.maximum(col.J, 1e-300), q), 0.0)
    cont = I.Continuum(nu, col.cont.lv, col.cont.pseudo)
    ka, kB, ks, ku, p = cont.opacity(col.rho, col.T, col.model)
    ks = (ks * col.es_norm)[:, None]
    chi = ka + ks
    out = chi, (kB + ks * J * (1 + rel)) / chi, ka, J
    return out + (cont, p, ks) if parts else out


def cum_tau(col, chi):
    return np.concatenate([np.zeros((1, chi.shape[1])), np.cumsum(0.5 * (chi[1:] + chi[:-1]) * col.dmf[:, None], 0)])


def emergent(col, lam_nm, u, sp=None):
    chi, S = (sp or spectrum(col, lam_nm))[:2]
    return A.formal({"tau": cum_tau(col, chi).T, "S": S.T}, np.maximum(np.asarray(u, float), 1e-4))


def edge_pairs(lo, hi, eps=1e-7):
    e, k = I.edges()
    lam = C_L / e * 1e9
    s = (lam > lo) & (lam < hi)
    return np.sort(np.concatenate([lam[s] * (1 - eps), lam[s] * (1 + eps)]))


LAMO = np.arange(362.5, 830.0, 5.0)
_YB = None


def band_ratio(col, g, us):
    """Observer CIE Y at Doppler factor g over the prescribed source's, for every u; trapezoid on 5 nm plus both sides of every edge in the band."""
    global _YB
    import science13_source as SO
    l_, c_, _ = SO.cmf()
    e = edge_pairs(360 * g, 830 * g) / g
    lam = np.sort(np.concatenate([LAMO, e]))
    y = np.interp(lam, l_, c_[:, 1]) / (lam * 1e-9) ** 2
    nu = C_L / (lam * g * 1e-9)
    E = emergent(col, lam * g, us)
    us = np.asarray(us, float)
    pre = A.planck_nu(nu, col.Teff)[:, None] * (1 + 2.06 * us) / (1 + 2.06 * 2 / 3)
    return np.trapezoid(E * y[:, None], lam, axis=0) / np.trapezoid(pre * y[:, None], lam, axis=0)


# ---------------------------------------------------------------- where the light forms
LAMN = C_L / I.NU_H * 1e9
VIEWS = {"550": 550.0, "2000": 2000.0, "Balmer-": 4 * LAMN * (1 - 1e-6), "Balmer+": 4 * LAMN * (1 + 1e-6), "Paschen-": 9 * LAMN * (1 - 1e-6), "Paschen+": 9 * LAMN * (1 + 1e-6),
         "obs550 g4.4": 2420.0, "obs550 g7": 3850.0}


def h2_fraction(T, nH1):
    """n(H2)/n(H I) in LTE for neutral atoms of density nH1 (cm^-3): D0 = 4.478 eV, rigid rotor B = 60.85 cm^-1, harmonic 4401 cm^-1 (an estimate good to tens of percent)."""
    T = np.asarray(T, float)
    hc_k = 1.438777
    z = 0.5 * T / (hc_k * 60.85) / -np.expm1(-hc_k * 4401 / T)
    lam3 = (H_PL ** 2 / (2 * math.pi * 0.5 * A.MP * KB * T)) ** 1.5 * 1e6
    return nH1 * lam3 * z / 4 * np.exp(np.minimum(4.478 * I.EV / (KB * T), 600))


def rayleigh(nu, p, rho):
    """H I Rayleigh scattering per mass (m^2/kg) below 1/2 of the Lyman-alpha frequency: 5.799e-13/l^4 + 1.422e-6/l^6 + 2.784/l^8 cm^2 (l in Angstrom, Dalgarno)."""
    l = np.maximum(C_L / nu * 1e10, 2432.0)
    return (p["HI"] * 0.1 / (rho * 1e-3))[:, None] * (5.799e-13 / l ** 4 + 1.422e-6 / l ** 6 + 2.784 / l ** 8)


def departure(col, p):
    """b_n estimate for H I n = 1, 2, 3 with the solved J: photoionisation and radiative recombination of each level alone plus collisional ionisation (Seaton 1962 impact form)."""
    nu, s = col.nu, 4 * math.pi * col.h
    out = {}
    em = np.exp(-np.minimum(H_PL * nu[None, :] / (KB * col.T[:, None]), 700))
    for n in (1, 2, 3):
        sg = col.cont.sH[n - 1]
        x = I.CHI_H / n ** 2 / col.T
        Rp = (s * sg * col.J).sum(1) * 1e-4 / H_PL
        Rr = (s * sg * (col.bn + col.J) * em).sum(1) * 1e-4 / H_PL
        s0 = I.sigma_h(n, np.array([I.NU_H / n ** 2 * (1 + 1e-9)]))[0, 0]
        cc = p["ne"] * 1.55e13 / np.sqrt(col.T) * (0.1 if n == 1 else 0.2 if n == 2 else 0.3) * s0 * np.exp(-np.minimum(x, 700)) / x
        out[n] = (Rr + cc) / np.maximum(Rp + cc, 1e-300)
    return out


def formation(col, lam_nm, u=1.0, sp=None):
    """Depths and contribution-weighted gas at lam_nm for direction u. Weights are S exp(-tau/u) dtau (last interaction of the emergent light)."""
    sp = sp or spectrum(col, lam_nm, parts=True)
    chi, S, ka, _, cont, p, ks = sp
    if col.model == "A":                                                    # what the Saha balance says at model A's own density and temperature
        p = I.populations(col.rho, col.T, col.cont.lv)
    tn = cum_tau(col, chi)
    ta = np.stack([A.cumulative(np.sqrt(3 * ka[:, k] * chi[:, k]), col.m) for k in range(ka.shape[1])], 1)
    told, tnew = KES * col.m, np.concatenate([[0], np.cumsum(0.5 * (ks[1:, 0] + ks[:-1, 0]) * col.dmf)])
    e0, e1 = np.exp(-np.minimum(tn[:-1] / u, 700)), np.exp(-np.minimum(tn[1:] / u, 700))
    Sm = 0.5 * (S[1:] + S[:-1])
    w = Sm * (e0 - e1)
    w = np.concatenate([w, (S[-1] * e1[-1])[None]], 0)
    w /= w.sum(0)
    mid = lambda v: np.append(0.5 * (v[1:] + v[:-1]), v[-1])
    Tm = mid(col.T)
    hii = mid(p["HII"] / (I.X_H * p["N"]))
    hm = cont.negative(col.rho, col.T, p)
    x = H_PL * cont.nu[None, :] / (KB * col.T[:, None])
    khm = sum(hm.values()) * -np.expm1(-x)
    pr, _, _ = cont.parts(col.rho, col.T, "D", p)
    st = -np.expm1(-x)
    he = sum(v for k, v in pr.items() if k.startswith("He")) * st
    hbf = pr["H bf"] * st
    ray = rayleigh(cont.nu, p, col.rho)
    f = lambda v: (w * np.apply_along_axis(mid, 0, v)).sum(0)
    out = []
    for k, l_ in enumerate(np.atleast_1d(lam_nm)):
        cf = np.concatenate([[0], np.cumsum(w[:-1, k])])
        q = lambda y: float(np.interp(y, cf, told)) if cf[-1] > y else None
        ex = lambda t, y: float(np.exp(np.interp(math.log(y), np.log(np.maximum(t[1:], 1e-300)), np.log(told[1:])))) if t[-1] > y else None
        d1 = ex(tn[:, k], 1.0)
        g = lambda v: float((w[:, k] * v).sum())
        out.append({"lam_nm": float(l_), "tau_old_where_total_1": d1, "tau_old_where_thermal_1": ex(ta[:, k], 1.0), "tau_es_new_where_total_1": float(np.interp(d1, told, tnew)) if d1 else None,
                    "contribution_10_50_90": [q(0.1), q(0.5), q(0.9)], "T_mean": g(Tm), "T_at_total_1": float(np.interp(math.log(d1), np.log(told), col.T)) if d1 else None, "HII_mean": g(hii),
                    "light_from_T_below": {t: g(Tm < t) for t in (5000, 6000, 7000, 8000, 10000)}, "light_from_HII_below_0.9": g(hii < 0.9), "light_from_HII_below_0.5": g(hii < 0.5),
                    "Hminus/(ka+Hminus)": float(f(khm / (ka + khm))[k]), "Hminus/ka": float(f(khm / ka)[k]), "He_bf/ka": float(f(he / ka)[k]), "H_bf/ka": float(f(hbf / ka)[k]),
                    "Rayleigh/chi": float(f(ray / chi)[k]), "ka/chi": float(f(ka / chi)[k]), "H2/HI": g(mid(h2_fraction(col.T, p["HI"])))})
    return out


# ---------------------------------------------------------------- the checks of a returned state
def check(col, bands=True):
    T, J, dm = col.T, col.J, col.dm
    F0, q0 = col.F0, col.F0 / col.m0
    told = KES * col.m
    r = col.rates(J, T)
    ks, ka, kB = r["ks"], r["ka"], r["kB"]
    net = r["em"] - r["abs"] + r["compton"]
    cg, hg, TC = col.compton_analytic(J, T, ks)
    res, gross = net - col.q, r["em"] + r["abs"] + cg + hg + col.q
    chi, S = col.source(J, T)
    dt = 0.5 * (chi[1:] + chi[:-1]) * col.dmf[:, None]
    Jf, f, h, Hf, _ = C15.formal(dt, chi * dm[:, None], S, col.mu, col.w)
    F = 4 * math.pi * (col.wn * Hf).sum(1)
    target = F0 - np.cumsum(col.q * dm)[:-1]
    surf = 4 * math.pi * float((col.wn * h * Jf[0]).sum())
    Ie = A.formal({"tau": np.concatenate([np.zeros((1, J.shape[1])), np.cumsum(dt, 0)]).T, "S": S.T}, col.mu)
    ff = 2 * math.pi * float((col.wn[:, None] * Ie * col.mu * col.w).sum())
    X = ks[:, None] * col.bn * r["K"]
    # independent discretisation of the transfer (tools/science13_atmos.solve) with the emissivity held
    Ji, Fi = independent(col, ka, ks, kB + X)
    wJ = J * col.wn
    vol = col.y ** 3 * col.h
    num = (vol * r["K"]).sum(1) / np.maximum((vol * np.abs(r["K"])).sum(1), 1e-300)
    p = I.full(col.rho, T) if col.model == "A" else I.populations(col.rho, T, col.cont.lv)
    npart = I.particles(p)
    pg = col.rho * KB * (T * npart - col.T12) / (V.MU_MOL * A.MP)
    ar = np.interp(col.m, 0.5 * (col.m[1:] + col.m[:-1]), 4 * math.pi * (col.wn * 0.5 * (chi[1:] + chi[:-1]) * Hf).sum(1) / C_L)
    grav = col.st["Q"] * np.maximum(col.z, 0)
    with np.errstate(all="ignore"):
        force = (np.gradient(pg, col.m) + ar - KES * F0 * (1 - col.m / col.m0) / C_L) / grav
    tnew = np.concatenate([[0], np.cumsum(0.5 * (ks[1:] + ks[:-1]) * col.dmf)])
    at_new = lambda y: float(np.interp(y, tnew, told)) if tnew[-1] > y else None
    theta = KB * T / C.MC2
    i = int(np.argmax(np.abs(res) / gross))
    hii = p["HII"] / (I.X_H * p["N"])
    ch = p["HII"] + p["HeII"] + 2 * p["HeIII"]
    out = {"model": col.model, "converged": bool(col.converged), "start": getattr(col, "start", ""), "tried": getattr(col, "tried", []), "iterations": col.hist[-1]["it"], "seconds": col.seconds, "D": T.size, "F": col.y.size,
           "y_range": [col.y[0], col.y[-1]], "surface_flux/F0-1": surf / F0 - 1, "emergent_formal/F0-1": ff / F0 - 1, "depth_flux_error/F0": float(np.max(np.abs(F - target)) / F0),
           "int_abs_residual/F0": float((np.abs(res) * dm).sum() / F0), "int_signed_residual/F0": float((res * dm).sum() / F0),
           "worst_local": {"residual/gross": float(np.abs(res[i]) / gross[i]), "tau_old": told[i], "T": T[i], "max_residual/q0": float(np.max(np.abs(res)) / q0), "max_residual/q": float(np.max(np.abs(res) / col.q))},
           "failed_mass_fraction": float((dm * (np.abs(res) > 1e-3 * np.maximum(col.q, 1e-6 * q0))).sum() / col.m0), "min_J": float(J.min()), "field_recheck": float(np.max(np.abs(Jf - J) * col.wn / wJ.sum(1)[:, None])),
           "independent_J_bol_max_tau_1e-3_up": float(np.max(np.abs((Ji * col.wn).sum(1) / wJ.sum(1) - 1)[told > 1e-3])), "independent_surface_flux/F0-1": Fi / F0 - 1,
           "photon_number_defect_max": float(np.max(np.abs(num))),
           "charge_error_max": float(np.max(np.abs(ch / p["ne"] - 1))), "species_error_max": float(max(np.max(np.abs((p["HI"] + p["HII"]) / (I.X_H * p["N"]) - 1)), np.max(np.abs((p["HeI"] + p["HeII"] + p["HeIII"]) / (I.N_HE * p["N"]) - 1)))),
           "exchange": {"int_C/F0": float((r["compton"] * dm).sum() / F0), "int_abs_C/F0": float((np.abs(r["compton"]) * dm).sum() / F0), "int_abs_C_minus_moment/F0": float((np.abs(r["compton"] - (cg - hg)) * dm).sum() / F0)},
           "T": {"max": T.max(), "min": T.min(), "surface": T[0], "tau_old_at_max": told[int(np.argmax(T))], "inversions": int((np.diff(np.sign(np.diff(T[told > 1e-6]))) != 0).sum()),
                 "largest_step_lnT_tau_1e-5_up": float(np.max(np.abs(np.diff(np.log(T)))[told[1:] > 1e-5])), "largest_step_lnkP": None},
           "ionisation": {"HII_min": float(hii.min()), "tau_old_HII_below_0.5": [float(told[hii < 0.5].min()), float(told[hii < 0.5].max())] if (hii < 0.5).any() else None,
                          "tau_old_HII_below_0.9": [float(told[hii < 0.9].min()), float(told[hii < 0.9].max())] if (hii < 0.9).any() else None, "mass_fraction_HII_below_0.9": float((dm * (hii < 0.9)).sum() / col.m0),
                          "tau_old_where_tau_es_new_1": at_new(1.0), "tau_es_new_total": float(tnew[-1]), "tau_old_total": float(told[-1]), "ne_fraction_min": float((p["ne"] / (I.NE_FULL * p["N"])).min())},
           "validity": {"theta_e_max": theta.max(), "mean_photon_energy_over_mc2_max": float(np.max((wJ * H_PL * col.nu / C.MC2).sum(1) / wJ.sum(1)))}, "rows": {}, "forces": {}}
    kP = (kB * col.wn).sum(1) * math.pi / (A.SB * T ** 4)
    out["T"]["largest_step_lnkP"] = float(np.max(np.abs(np.diff(np.log(kP)))[told[1:] > 1e-5]))
    b = departure(col, p) if col.model != "A" else None
    at = lambda y, x: float(np.interp(math.log(x), np.log(told), y))
    for x in (1e-6, 1e-4, 1e-3, 1e-2, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000):
        if x < told[-1]:
            e = {"T": at(T, x), "T_C": at(TC, x), "HII": at(hii, x), "HeII": at(p["HeII"] / (I.N_HE * p["N"]), x), "HeIII": at(p["HeIII"] / (I.N_HE * p["N"]), x), "ne/full": at(p["ne"] / (I.NE_FULL * p["N"]), x),
                 "ne_cm3": at(p["ne"], x), "tau_es_new": at(tnew, x), "q": at(col.q, x), "compton": at(r["compton"], x), "emission": at(r["em"], x), "absorption": at(r["abs"], x), "kappa_P": at(kP, x)}
            if b:
                e["b1"], e["b2"], e["b3"] = (at(b[n], x) for n in (1, 2, 3))
            out["rows"][f"{x:g}"] = e
    for a_, b_ in ((1e-6, 1e-4), (1e-4, 1e-3), (1e-3, 1e-2), (1e-2, 0.1), (0.1, 1), (1, 10), (10, 100)):
        s = (told >= a_) & (told < b_) & np.isfinite(force)
        if s.any():
            out["forces"][f"{a_:g}-{b_:g}"] = {"max": float(np.abs(force[s]).max()), "median": float(np.median(np.abs(force[s]))), "particles_min": float(npart[s].min())}
    if bands:
        lam = np.array(list(VIEWS.values()))
        fo = formation(col, lam)
        out["formation"] = dict(zip(VIEWS, fo))
        Iu = emergent(col, lam, [0.1, 0.5, 1.0])
        B = A.planck_nu(C_L / (lam * 1e-9), col.Teff)
        for k, n in enumerate(VIEWS):
            out["formation"][n]["I(u=0.1,0.5,1)/B(Teff)"] = (Iu[k] / B[k]).tolist()
            out["formation"][n]["b2_b3"] = [float(np.interp(math.log(fo[k]["contribution_10_50_90"][1] or told[-1]), np.log(told), b[n_])) for n_ in (2, 3)] if b else None
        out["band_ratio"] = {f"{g:g}": dict(zip(("0.1", "0.5", "1"), band_ratio(col, g, [0.1, 0.5, 1.0]).tolist())) for g in (1.0, 4.4, 7.0)}
    return out


def independent(col, ka, ks, em):
    """J (D, F) and the surface flux from tools/science13_atmos.solve, another discretisation (second-order Feautrier on tau) of coherent transfer with the emissivity held."""
    r = A.solve(col.m, ka.T, (em / ka).T, nmu=col.mu.size, kes=ks)
    return r["J"].T, float(4 * math.pi * (col.wn * (r["u"][:, 0] * r["mu"] * r["w"]).sum(-1)).sum())


def name(case, law, model, r):
    return f"{case}-{law}-{model}-{r:.10g}.json"


def line(case, law, model, r, c, e):
    f = e["formation"]
    s = lambda v: "none" if v is None else "%.3g" % v
    return "%-12s %-7s %s r %-8.6g Teff %-6.0f conv %s %s it %d %.0fs | emerg %+.1e depth %.1e |res| %.1e | T %.0f-%.3g HIImin %.3f tes1 %s | 550: d1 %s T %.0f HII %.2f H- %.2f | 2um T %.0f | g1 %.4f g4.4 %.4f g7 %.4f" % (
        case, law, model, r, c.Teff, c.converged, c.start, e["iterations"], c.seconds, e["emergent_formal/F0-1"], e["depth_flux_error/F0"], e["int_abs_residual/F0"], e["T"]["min"], e["T"]["max"], e["ionisation"]["HII_min"],
        s(e["ionisation"]["tau_old_where_tau_es_new_1"]), s(f["550"]["tau_old_where_total_1"]), f["550"]["T_mean"], f["550"]["HII_mean"], f["550"]["Hminus/(ka+Hminus)"], f["2000"]["T_mean"], *(e["band_ratio"][g]["0.5"] for g in ("1", "4.4", "7")))


def solve(out, case, law, models, rs):
    for r in rs:
        for model in models:
            c = state(case, r, model, law)
            e = {"case": case, "r": r, "law": law, "Teff": c.Teff, "tau0": KES * c.m0, **check(c)}
            write(Path(out) / name(case, law, model, r), e)
            print(line(case, law, model, r, c, e), flush=True)


# ---------------------------------------------------------------- refinement, starts, stability
FINE = dict(per_decade=28, dense=56, dlnrho=0.06, mid=72)
REFINE = {"depth": {"grid": FINE}, "frequency": {"dlny": 0.04}, "angles": {"nmu": 16}, "edges32": {"n_edge": 32}, "tails": {"y_lo": 1e-3, "y_scale": 3.0, "tails": None}, "surface": {"grid": dict(tau_top=1e-8)},
          "unaligned": {"edges": False}, "nmax40": {"nmax": 40}, "nmax120": {"nmax": 120}, "cut60": {"w_model": "cut"}, "ground": {"w_model": "ground"}, "gaunt1": {"gaunt": False}, "pseudo": {"pseudo": True},
          "codata": {"es_norm": I.KES_CODATA / KES}}
SPEC = np.geomspace(100.0, 12000.0, 60)


def differs(c, ref):
    """Changes of c against ref: ln T by depth range, emergent spectrum, observer bands."""
    lt = np.log(KES * ref.m)
    d = np.interp(lt, np.log(KES * c.m), np.log(c.T)) - np.log(ref.T)
    top = lambda a, b: float(np.max(np.abs(d[(lt > math.log(a)) & (lt < math.log(b))]), initial=0))
    n = np.nonzero(np.abs(d) > 0.05)[0]
    a, b = emergent(c, SPEC, [0.1, 0.5, 1.0]), emergent(ref, SPEC, [0.1, 0.5, 1.0])
    out = {"max_dlnT": {f"{x:g}-{y:g}": top(x, y) for x, y in ((1e-9, 1e-4), (1e-4, 1e-3), (1e-3, 1e-2), (1e-2, 0.1), (0.1, 1), (1, 10), (10, 300))}, "tau_old_where_dlnT_above_0.05": [float(np.exp(lt[n[0]])), float(np.exp(lt[n[-1]]))] if n.size else None,
           "intensity_max_rel_300-10000nm": float(np.max(np.abs(a / b - 1)[(SPEC > 300) & (SPEC < 1e4)])), "bands": {}, "band_change": {}}
    for g in (1.0, 4.4, 7.0):
        x, y = band_ratio(c, g, [0.1, 0.5, 1.0]), band_ratio(ref, g, [0.1, 0.5, 1.0])
        out["bands"][f"{g:g}"], out["band_change"][f"{g:g}"] = x.tolist(), (x / y - 1).tolist()
    return out


def short(e):
    k = check(e, bands=False)
    return {"converged": k["converged"], "start": k["start"], "iterations": k["iterations"], "D": k["D"], "F": k["F"], "emergent_formal/F0-1": k["emergent_formal/F0-1"], "depth_flux_error/F0": k["depth_flux_error/F0"],
            "int_abs_residual/F0": k["int_abs_residual/F0"], "independent_J": k["independent_J_bol_max_tau_1e-3_up"], "independent_flux": k["independent_surface_flux/F0-1"], "HII_min": k["ionisation"]["HII_min"], "T_steps": k["T"]}


def refine(out, case, model, r, which, law="uniform"):
    ref = state(case, r, model, law)
    if which == "front":                                                      # nodes added where T, kappa_es or the Planck mean change fast
        gd = C.refined_grid(ref, ref.T, most=1000)
        if gd is None:
            print("front: nothing to refine or too many nodes", case, model, r)
            return
        c = C.Column(ref.st, heat(law, ref.st), model, grid=gd[0], y_hi=S15.top_y(ref.st, law, 1.0))
        c.solve(np.exp(np.interp(np.log(c.m), np.log(ref.m), np.log(ref.T))), iters=70)
        c.start, c.tried = "main state", []
    else:
        c = state(case, r, model, law, T0=lambda q: np.exp(np.interp(np.log(q.m), np.log(ref.m), np.log(ref.T))), tag="main", **REFINE[which])
    e = short(c) | differs(c, ref)
    write(Path(out) / f"refine-{case}-{model}-{r:.6g}-{which}.json", {"case": case, "model": model, "r": r, "law": law, "variant": which, "main": short(ref), **e})
    print("%-12s %s r %-7.5g %-10s conv %s D %d F %d emerg %+.1e indJ %.1e | dlnT %s | I %.1e | bands %s" % (case, model, r, which, c.converged, e["D"], e["F"], e["emergent_formal/F0-1"], e["independent_J"],
          " ".join("%.0e" % v for v in e["max_dlnT"].values()), e["intensity_max_rel_300-10000nm"], " ".join("%+.1e" % v[1] for v in e["band_change"].values())), flush=True)


def starts(out, case, model, r, law="uniform"):
    """Distinct initial temperatures, the other models' states (opacity continuation both ways), and the neighbouring radii's states (radius continuation both ways)."""
    ref = state(case, r, model, law)
    lt = lambda c: np.log(KES * c.m)
    mapped = lambda s: (lambda c: np.exp(np.interp(lt(c), lt(s), np.log(s.T))))
    T0 = {"isothermal Teff": lambda c: np.full(c.T12.size, c.Teff), "isothermal 5e5": lambda c: np.full(c.T12.size, 5e5), "isothermal 3e4": lambda c: np.full(c.T12.size, 3e4),
          "/12 temperatures": lambda c: np.maximum(np.minimum(c.T12, ref.T.max()), 3000.0)}
    for m in "ABCD":
        if m != model:
            T0["from " + m] = mapped(state(case, r, m, law))
    m, h = main_radii()
    rs = np.sort(np.concatenate([m, h]))
    for tag, q in (("from inner", rs[rs < r * (1 - 1e-9)][-1]), ("from outer", rs[rs > r * (1 + 1e-9)][0])):
        T0[tag] = mapped(state(case, float(q), model, law))
    res = {"case": case, "model": model, "r": r, "law": law, "reference": short(ref), "starts": {}}
    for k, f in T0.items():
        c = state(case, r, model, law, T0=f, tag="start " + k)
        d = np.log(c.T / ref.T)
        other = np.abs(d) > 0.05
        res["starts"][k] = short(c) | differs(c, ref) | {"layers_on_another_branch": int(other.sum()), "their_mass_fraction": float(c.dm[other].sum() / c.m0), "their_heating_share": float((c.q * c.dm)[other].sum() / c.F0),
                                                        "their_tau_old": [float(KES * c.m[other].min()), float(KES * c.m[other].max())] if other.any() else None}
        e = res["starts"][k]
        print("%-12s %s r %-7.5g %-16s conv %s it %d other-branch layers %d tau %s heat %.1e | bands %s" % (case, model, r, k, c.converged, e["iterations"], other.sum(), e["their_tau_old"], e["their_heating_share"],
              " ".join("%+.1e" % v[1] for v in e["band_change"].values())), flush=True)
        write(Path(out) / f"starts-{case}-{model}-{r:.6g}.json", res)


def local_criteria(col):
    """d(net cooling)/d ln T of each layer at its own fixed radiation, at fixed density and at fixed pressure, and the number of temperatures 3e3-3e6 K that balance the heating there."""
    d = 1e-3
    pr = (lambda rho, T: I.full(rho, T)) if col.model == "A" else (lambda rho, T: I.populations(rho, T, col.cont.lv))

    def net(rho, T):
        ka, kB, ks, _, _ = col.cont.opacity(rho, T, col.model)
        s = 4 * math.pi * col.wn
        K = C.exchange(col.J / col.bn, col.y, col.h, T / col.Teff, col.ths)[0]
        return ((kB - ka * col.J) * s).sum(1) + ks * (col.bn * K * s).sum(1)
    P = lambda rho, T: rho * T * I.particles(pr(rho, T))
    rho, T = col.rho, col.T
    iso_rho = (net(rho, T * (1 + d)) - net(rho, T * (1 - d))) / (2 * d)
    dr = 1e-3
    N_r = (net(rho * (1 + dr), T) - net(rho * (1 - dr), T)) / (2 * dr)
    Pt, Pr = (P(rho, T * (1 + d)) - P(rho, T * (1 - d))) / (2 * d), (P(rho * (1 + dr), T) - P(rho * (1 - dr), T)) / (2 * dr)
    iso_P = iso_rho - N_r * Pt / Pr
    grid = np.geomspace(3e3, 3e6, 49)
    sg = np.array([np.sign(net(rho, np.full(rho.size, t)) - col.q) for t in grid])
    return iso_rho, iso_P, (np.diff(sg, axis=0) != 0).sum(0)


def stability(out, case, model, rs, law="uniform"):
    for r in rs:
        c = state(case, r, model, law)
        R, loc = c.response()
        cv = c.heat_capacity(c.T)
        w, v = np.linalg.eig(-R / cv[:, None])
        i = int(np.argmax(w.real))
        told = KES * c.m
        a, b, n = local_criteria(c)
        lead = np.abs(v[:, i]) ** 2 * c.dm * cv
        rng = lambda s: [float(told[s].min()), float(told[s].max())] if s.any() else None
        e = {"case": case, "model": model, "r": r, "law": law, "converged": bool(c.converged), "growing_modes": int((w.real > 0).sum()), "largest_growth_per_s": float(w.real.max()), "imag_of_it": float(w.imag[i]),
             "slowest_decay_s": float(-1 / w.real.max()) if w.real.max() < 0 else None, "tau_old_of_that_mode": float(np.exp((lead * np.log(told)).sum() / lead.sum())),
             "isochoric_unstable_at_fixed_J": {"layers": int((a < 0).sum()), "tau_old": rng(a < 0), "heating_share": float((c.q * c.dm)[a < 0].sum() / c.F0)},
             "isobaric_unstable_at_fixed_J": {"layers": int((b < 0).sum()), "tau_old": rng(b < 0), "heating_share": float((c.q * c.dm)[b < 0].sum() / c.F0)},
             "layers_with_several_balances_at_fixed_J": {"layers": int((n > 1).sum()), "tau_old": rng(n > 1), "most": int(n.max()), "heating_share": float((c.q * c.dm)[n > 1].sum() / c.F0)}}
        write(Path(out) / f"stability-{case}-{law}-{model}-{r:.6g}.json", e)
        print("%-12s %s %s r %-7.5g conv %s growing %d max %.2e /s at tau %.2g | isochoric %s isobaric %s multiple %s" % (case, law, model, r, c.converged, e["growing_modes"], e["largest_growth_per_s"], e["tau_old_of_that_mode"],
              e["isochoric_unstable_at_fixed_J"]["tau_old"], e["isobaric_unstable_at_fixed_J"]["tau_old"], e["layers_with_several_balances_at_fixed_J"]["tau_old"]), flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "solve":
        solve(a[2], a[3], a[4], a[5], [float(x) for x in a[6].split(",")])
    elif a[1] == "refine":
        for w_ in a[6].split(","):
            refine(a[2], a[3], a[4], float(a[5]), w_)
    elif a[1] == "starts":
        starts(a[2], a[3], a[4], float(a[5]))
    elif a[1] == "stability":
        stability(a[2], a[3], a[4], [float(x) for x in a[5].split(",")], *(a[6:7]))
