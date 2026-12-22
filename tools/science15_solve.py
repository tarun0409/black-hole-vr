"""SCIENCE-01/15 driver: cached coupled solutions (tools/science15_compton), the checks of every returned state, and the /14 exchange re-derived.

  state(case, r, law, lam=1, **grid options)      solve or load STATES/KEY.npz; KEY hashes the solver sources, inputs and options, so a changed
                                                  solver or input is never mixed with old results and an interrupted sweep resumes
  solve OUT LAM R[,R...] LAW[,LAW...] CASE ...    solve, check and write OUT/check-CASE-LAW-R[-lam].json
  refine OUT CASE LAW                             the benchmark radius under separate refinements of depth, frequency, angle, both tails, the surface
                                                  cut-off, and a distinct initial state
  oldfield OUT CASE ...                           Compton exchange on the coherent /14 field (rho and ramp temperatures, benchmark), and the tenuous
                                                  limit k(T - T_C)/m_e c^2 = [F0/(4 pi J_bol)]/(4 tau0) at the inner radii
Heating laws: uniform; rho (T_s = 1e6 K); ramp (mu/0.01), as /14, normalised to F0 on the solver's own cells.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science10_vertical as V  # noqa: E402
import science13_atmos as A  # noqa: E402
import science14_balance as BL  # noqa: E402
import science15_compton as C  # noqa: E402

BASE = ROOT / "renders/refinements/SCIENCE-01/15"
STATES = BASE / "states"
S14 = ROOT / "renders/refinements/SCIENCE-01/14"
KES, KB = A.KAPPA_ES, A.KB
SRC_HASH = hashlib.sha256(b"".join((ROOT / "tools" / f).read_bytes() for f in ("science15_compton.py", "science13_atmos.py", "science11_structure.py", "science12_column.py"))).hexdigest()
LAWS = ("uniform", "rho", "ramp")


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return float(x) if math.isfinite(x) else None
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def write(path, d):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(clean(d), indent=1), encoding="utf-8", newline="\n")


def structure(case, r):
    f = STATES / "structures" / f"{case}-{r:.10g}.npz"
    if not f.exists():
        st = A.structure(*BL.CASES[case], r=r, n=3000)
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, **{k: st[k] for k in ("m", "rho", "T", "z", "x", "mu", "m0", "F0", "Teff", "H", "tau0", "r", "residual")}, Q=st["a"]["Q"][0])
    with np.load(f) as z:
        st = {k: (z[k] if z[k].ndim else float(z[k])) for k in z.files}
    return st


def heat(law, st):
    q0 = st["F0"] / st["m0"]
    if law == "uniform":
        return lambda mu, rho: np.ones_like(mu)
    if law.startswith("rho"):
        rt = q0 / (BL.A_FF * math.sqrt(float(law[3:] or 1e6)))
        return lambda mu, rho: rho / (rho + rt)
    s = float(law[4:] or 0.01)
    return lambda mu, rho: np.minimum(1.0, mu / s)


def top_y(st, law, lam):
    """Upper frequency edge: 30 k T of the hottest layer expected (Compton balance in a field 4 pi J = 2 F0, or the free-free bound if lam = 0)."""
    w = heat(law, st)(st["mu"], st["rho"])
    q = w / np.trapezoid(w, st["mu"]) * st["F0"] / st["m0"]
    ff = (q / (BL.A_FF * np.maximum(st["rho"], 1e-300))) ** 2
    hot = np.minimum(ff, 3 * st["Teff"] + q * BL.T_REL / (4 * KES * lam * 2 * st["F0"])) if lam > 0 else np.minimum(ff, 1e8)
    # and the 10 nm table edge, but not beyond h nu = 750 k T_eff in cold columns: there J ~ exp(-h nu/kT) leaves double precision (T <= ~2 T_eff)
    return max(500.0, 30 * float(hot.max()) / st["Teff"], min(750.0, 1.3 * A.H_PL * A.C_L / 10e-9 / (KB * st["Teff"])))


def accepted(hist):
    """The last step was a full joint Newton step (nothing limited, no negative photon number) with |d ln T| < 1e-6 (the error left after a step
    is quadratically smaller; in layers with q -> 0 the step stalls at a rounding floor of 1e-8 to 3e-7), angle-resolved field within 1e-5."""
    h = hist[-1]
    return bool(h["joint"] and not h["negatives"] and h["dlnT"] is not None and h["dlnT"] < 1e-6 and h["J_resid"] is not None and h["J_resid"] < 1e-5)


def state(case, r, law, lam=1.0, grid=None, y_lo=1e-3, y_scale=1.0, dlny=0.08, nmu=8, T0=None, start="balance", tag="", save=True, iters=60):
    grid = grid or {}
    key = json.dumps([SRC_HASH, case, repr(float(r)), law, lam, grid, y_lo, y_scale, dlny, nmu, start, tag], sort_keys=True)
    f = STATES / f"{case}-{law}-{r:.8g}-{hashlib.sha256(key.encode()).hexdigest()[:16]}.npz"
    st = structure(case, r)
    col = C.Column(st, heat(law, st), grid=C.depth_grid(st, **grid), y_lo=y_lo, y_hi=top_y(st, law, lam) * y_scale, dlny=dlny, nmu=nmu)
    fits = False
    if f.exists():
        with np.load(f) as z:
            fits = z["J"].shape == (col.m.size, col.y.size)                                # a state on another frequency range is recomputed
    if fits:
        with np.load(f) as z:
            col.J, col.T, col.lam, col.converged, col.seconds = z["J"], z["T"], float(z["lam"]), bool(z["converged"]), float(z["seconds"])
            col.hist = json.loads(str(z["hist"]))
        col.converged = accepted(col.hist)
        return col
    with np.errstate(all="ignore"):
        col.solve(col.T12 if T0 is None else T0(col), lam, start=start, iters=iters, tol=3e-8)
    col.converged = accepted(clean(col.hist))
    if save:
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, J=col.J, T=col.T, lam=lam, converged=col.converged, seconds=col.seconds, hist=json.dumps(clean(col.hist)), key=key)
    return col


# ---------------------------------------------------------------- the emergent spectrum at any wavelength
def cubic(lx, ly, x):
    """Four-point Lagrange interpolation on a uniform grid lx, along the last axis of ly."""
    h = lx[1] - lx[0]
    i = np.clip(((x - lx[0]) / h).astype(int), 1, lx.size - 3)
    s = (x - lx[i]) / h
    w = (-s * (s - 1) * (s - 2) / 6, (s + 1) * (s - 1) * (s - 2) / 2, -(s + 1) * s * (s - 2) / 2, (s + 1) * s * (s - 1) / 6)
    return sum(wk * ly[..., i + k - 1] for k, wk in enumerate(w))


def spectrum(col, lam_nm):
    """Extinction and source (D, L) at wavelengths lam_nm: thermal terms exact, J and the relative exchange interpolated in ln nu."""
    nu = A.C_L / (np.asarray(lam_nm) * 1e-9)
    X = col.bn * C.exchange(col.J / col.bn, col.y, col.T / col.Teff, col.ths)[0]
    ln, inside = np.log(col.nu), nu <= col.nu[-1]                                         # beyond the grid the field is below e^-400 of its peak
    J = np.where(inside, np.exp(np.clip(cubic(ln, np.log(col.J), np.log(np.minimum(nu, col.nu[-1]))), -690, 690)), 1e-300)
    rel = np.where(inside, cubic(ln, X / col.J, np.log(np.minimum(nu, col.nu[-1]))), 0.0)
    ka = A.kappa_ff(nu[None, :], col.rho[:, None], col.T[:, None])
    chi = ka + KES
    return chi, (ka * A.planck_nu(nu[None, :], col.T[:, None]) + KES * J * (1 + col.lam * rel)) / chi, ka, J


def emergent(col, lam_nm, u):
    chi, S, _, _ = spectrum(col, lam_nm)
    tau = np.concatenate([np.zeros((1, chi.shape[1])), np.cumsum(0.5 * (chi[1:] + chi[:-1]) * col.dmf[:, None], 0)])
    return A.formal({"tau": tau.T, "S": S.T}, np.asarray(u))


LAMO = np.arange(362.5, 830.0, 15.0)
_YB = None


def band_ratio(col, g, u):
    """Observer-band CIE Y at Doppler factor g and angle u over the prescribed source's."""
    global _YB
    if _YB is None:
        import science13_source as SO
        l_, c_, _ = SO.cmf()
        _YB = np.interp(LAMO, l_, c_[:, 1]) / (LAMO * 1e-9) ** 2
    nu = A.C_L / (LAMO * g * 1e-9)
    pre = A.planck_nu(nu, col.Teff) * (1 + 2.06 * u) / (1 + 2.06 * 2 / 3)
    return float((emergent(col, LAMO * g, [u])[:, 0] * _YB).sum() / (pre * _YB).sum())


# ---------------------------------------------------------------- checks of a returned state
def check(col, bands=True):
    T, J, lam, dm = col.T, col.J, col.lam, col.dm
    F0, q0 = col.F0, col.F0 / col.m0
    tes = KES * col.m
    r = col.rates(J, T, lam)
    net = r["ff_em"] - r["ff_abs"] + r["compton"]
    ana, cg, hg, TC = col.compton_analytic(J, T)
    res = net - col.q
    gross = r["ff_em"] + r["ff_abs"] + lam * (cg + hg) + col.q
    chi, S = col.source(J, T, lam)
    dt = 0.5 * (chi[1:] + chi[:-1]) * col.dmf[:, None]
    Jf, f, h, Hf, _ = C.formal(dt, chi * dm[:, None], S, col.mu, col.w)
    F = 4 * math.pi * (col.wn * Hf).sum(1)
    target = F0 - np.cumsum(col.q * dm)[:-1]
    surf = 4 * math.pi * float((col.wn * h * Jf[0]).sum())
    tau = np.concatenate([np.zeros((1, J.shape[1])), np.cumsum(dt, 0)])
    Ie = A.formal({"tau": tau.T, "S": S.T}, col.mu)
    ff = 2 * math.pi * float((col.wn[:, None] * Ie * col.mu * col.w).sum())
    # an independent discretisation (tools/science13_atmos.solve) of coherent transfer with the thermal plus exchange emissivity held
    ka, kB = r["ka"], r["kB"]
    lamX = lam * KES * col.bn * r["K"]
    ind = A.solve(col.m, ka.T, ((kB + lamX) / ka).T, nmu=col.mu.size)
    Ji = ind["J"].T
    wJ = J * col.wn
    vol = col.y ** 3 * math.log(col.y[1] / col.y[0])
    num = (vol * r["K"]).sum(1) / np.maximum((vol * np.abs(r["K"])).sum(1), 1e-300)
    pg = col.rho * KB * (T - col.T12) / (V.MU_MOL * A.MP)
    kf = 0.5 * (chi[1:] + chi[:-1])
    ar = np.interp(col.m, 0.5 * (col.m[1:] + col.m[:-1]), 4 * math.pi * (col.wn * kf * Hf).sum(1) / A.C_L)
    grav = col.st["Q"] * np.maximum(col.z, 0) if "Q" in col.st else np.full(T.size, np.nan)
    with np.errstate(all="ignore"):
        force = (np.gradient(pg, col.m) + ar - KES * F0 * (1 - col.m / col.m0) / A.C_L) / grav
    theta = KB * T / C.MC2
    eps = A.H_PL * col.nu / C.MC2
    i = int(np.argmax(np.abs(res) / gross))
    out = {"converged": col.converged, "iterations": col.hist[-1]["it"], "seconds": col.seconds, "D": T.size, "F": col.y.size, "y_range": [col.y[0], col.y[-1]],
           "surface_flux/F0-1": surf / F0 - 1, "emergent_formal/F0-1": ff / F0 - 1, "depth_flux_error/F0": float(np.max(np.abs(F - target)) / F0),
           "int_abs_residual/F0": float((np.abs(res) * dm).sum() / F0), "int_signed_residual/F0": float((res * dm).sum() / F0),
           "worst_local": {"residual/gross": float(np.abs(res[i]) / gross[i]), "tau_es": tes[i], "T": T[i], "q": col.q[i], "max_residual/q0": float(np.max(np.abs(res)) / q0),
                           "max_residual/q": float(np.max(np.abs(res) / col.q))},
           "failed_mass_fraction": float((dm * (np.abs(res) > 1e-3 * np.maximum(col.q, 1e-6 * q0))).sum() / col.m0), "min_J": float(J.min()),
           "field_recheck": float(np.max(np.abs(Jf - J) * col.wn / wJ.sum(1)[:, None])),
           "independent_J_bol_max": float(np.max(np.abs((Ji * col.wn).sum(1) / wJ.sum(1) - 1))),
           "independent_J_bol_max_tau_1e-3_up": float(np.max(np.abs((Ji * col.wn).sum(1) / wJ.sum(1) - 1)[tes > 1e-3])),
           "photon_number_defect_max": float(np.max(np.abs(num))),
           "exchange": {"int_C/F0": float((r["compton"] * dm).sum() / F0), "int_abs_C/F0": float((np.abs(r["compton"]) * dm).sum() / F0),
                        "int_gross_cooling/F0": float((cg * dm).sum() / F0), "int_gross_heating/F0": float((hg * dm).sum() / F0),
                        "int_abs_C_minus_moment/F0": float((np.abs(r["compton"] - lam * ana) * dm).sum() / F0)},
           "T": {"max": T.max(), "min": T.min(), "surface": T[0], "tau_es_at_max": tes[int(np.argmax(T))], "inversions": int((np.diff(np.sign(np.diff(T[tes > 1e-6]))) != 0).sum())},
           "validity": {"theta_e_max": theta.max(), "mass_fraction_theta_gt_0.05": float((dm * (theta > 0.05)).sum() / col.m0),
                        "tau_es_theta_gt_0.05": float(tes[theta > 0.05].max()) if (theta > 0.05).any() else None,
                        "mean_photon_energy_over_mc2_max": float(np.max((wJ * eps).sum(1) / wJ.sum(1))),
                        "surface_flux_share_above_0.1mc2": float((col.wn * h * Jf[0])[eps > 0.1].sum() / (col.wn * h * Jf[0]).sum()), "cool_T_below_1e4_to_tau_es": float(tes[T < 1e4].max()) if (T < 1e4).any() else None},
           "rows": {}, "forces": {}, "depths": {}}
    at = lambda y, x: float(np.interp(math.log(x), np.log(tes), y))
    for x in (1e-6, 1e-4, 1e-3, 1e-2, 0.1, 0.3, 1, 3, 10, 30, 100, 300, 1000):
        if x < tes[-1]:
            out["rows"][f"{x:g}"] = {"T": at(T, x), "T_C": at(TC, x), "T12": at(col.T12, x), "q": at(col.q, x), "compton": at(r["compton"], x), "compton_cooling": at(cg, x) * lam,
                                     "compton_heating": at(hg, x) * lam, "ff_emission": at(r["ff_em"], x), "ff_absorption": at(r["ff_abs"], x)}
    for a, b in ((1e-6, 1e-4), (1e-4, 1e-3), (1e-3, 1e-2), (1e-2, 0.1), (0.1, 1), (1, 10), (10, 100)):
        s = (tes >= a) & (tes < b) & np.isfinite(force)
        if s.any():
            out["forces"][f"{a:g}-{b:g}"] = {"max": float(np.abs(force[s]).max()), "median": float(np.median(np.abs(force[s])))}
    chi_, S_, ka_, _ = spectrum(col, [550.0, 2000.0])
    I_ = emergent(col, [550.0, 2000.0], [0.1, 0.5, 1.0])
    for k, l_ in enumerate((550.0, 2000.0)):
        th = A.cumulative(np.sqrt(3 * ka_[:, k] * chi_[:, k]), col.m)
        tn = A.cumulative(chi_[:, k], col.m)
        nu = A.C_L / (l_ * 1e-9)
        B = float(A.planck_nu(nu, col.Teff))
        cf = A.cumulative(S_[:, k] * np.exp(-np.minimum(tn, 700)), tn)
        out["depths"][f"{l_:g}nm"] = {"thermalisation": float(np.interp(1, th, tes)) if th[-1] > 1 else None, "last_scattering": float(np.interp(1, tn, tes)),
                                      "contribution_10_50_90_u1": [float(np.interp(p, cf / cf[-1], tes)) for p in (0.1, 0.5, 0.9)],
                                      "I(u=0.1,0.5,1)/B(Teff)": (I_[k] / B).tolist(), "limb_0.1/1": float(I_[k][0] / I_[k][2])}
    if bands:
        out["band_ratio_u0.5"] = {f"{g:g}": band_ratio(col, g, 0.5) for g in (1.0, 4.4, 7.0)}
    return out


def solve(out, lam, rs, laws, cases):
    for case in cases:
        for r in rs:
            for law in laws:
                c = state(case, r, law, lam)
                e = {"case": case, "r": r, "law": law, "lam": lam, "Teff": c.Teff, "tau0": KES * c.m0, **check(c)}
                write(Path(out) / f"check-{case}-{law}-{r:.8g}{'' if lam == 1 else '-lam%g' % lam}.json", e)
                print("%-12s %-7s r %-8.6g lam %g conv %s it %d %.0fs | emergent %+.1e depth %.1e |res| %.1e | T %.3g-%.3g th %.2g | C %+.3f |C| %.3f | g1 %.4f g4.4 %.4f g7 %.4f" % (
                    case, law, r, lam, c.converged, e["iterations"], c.seconds, e["emergent_formal/F0-1"], e["depth_flux_error/F0"], e["int_abs_residual/F0"], e["T"]["min"], e["T"]["max"],
                    e["validity"]["theta_e_max"], e["exchange"]["int_C/F0"], e["exchange"]["int_abs_C/F0"], *e["band_ratio_u0.5"].values()), flush=True)


REFINE = {"main": {}, "depth x2": {"grid": dict(per_decade=28, dense=56, dlnrho=0.06, mid=72)}, "frequency x2": {"dlny": 0.04}, "angles 16": {"nmu": 16}, "tail low /10": {"y_lo": 1e-4},
          "tail high x3": {"y_scale": 3.0}, "surface cut 1e-8": {"grid": dict(tau_top=1e-8)}, "isothermal start": {"T0": lambda c: np.full(c.T12.size, c.Teff), "start": "none", "tag": "iso"},
          "hot start": {"T0": lambda c: np.full(c.T12.size, 5e5), "start": "none", "tag": "hot"}}


def refine(out, case, law, names=None):
    res = {}
    f = Path(out) / f"refine-{case}-{law}.json"
    ref = state(case, BL.R14, law)
    lt = np.log(KES * ref.m)
    for name in names or REFINE:
        c = state(case, BL.R14, law, **REFINE[name])
        d = np.interp(lt, np.log(KES * c.m), np.log(c.T)) - np.log(ref.T)
        s = lambda a, b: float(np.max(np.abs(d[(np.exp(lt) > a) & (np.exp(lt) < b)]), initial=0))
        k = check(c)
        res[name] = {"converged": c.converged, "iterations": k["iterations"], "emergent_formal/F0-1": k["emergent_formal/F0-1"], "int_abs_residual/F0": k["int_abs_residual/F0"],
                     "max_dlnT_tau_1e-8_1e-2": s(1e-8, 1e-2), "max_dlnT_tau_1e-2_300": s(1e-2, 300), "band_ratio_u0.5": k["band_ratio_u0.5"], "band_ratio_u0.1_g4.4": band_ratio(c, 4.4, 0.1),
                     "int_C/F0": k["exchange"]["int_C/F0"], "independent_J_bol": k["independent_J_bol_max_tau_1e-3_up"], "limb_550": k["depths"]["550nm"]["limb_0.1/1"]}
        write(f.with_name(f.stem + ("" if names is None else "-" + "-".join(n.split()[0] + n.split()[-1].replace("/", "") for n in names)) + ".json"), res)
        print("%-12s %-7s %-17s conv %s emergent %+.1e dlnT %.1e / %.1e bands %s" % (case, law, name, c.converged, k["emergent_formal/F0-1"], res[name]["max_dlnT_tau_1e-8_1e-2"],
              res[name]["max_dlnT_tau_1e-2_300"], " ".join("%.5f" % v for v in k["band_ratio_u0.5"].values())), flush=True)


def oldfield(out, cases):
    res = {}
    for case in cases:
        st = structure(case, BL.R14)
        for law in ("rho", "ramp"):
            z = np.load(S14 / "balance" / case / "bench" / f"{case}-{law}.npz")
            for name, g, h in (("main", {}, 0.08), ("fine", dict(per_decade=56, dense=112, mid=100), 0.04)):
                c = C.Column(st, heat(law, st), grid=C.depth_grid(st, **g), y_hi=2000.0, dlny=h, nmu=10)
                T = np.exp(np.interp(np.log(c.m), np.log(z["m"]), np.log(z["T"])))
                J = c.coherent(T, iters=200)
                r = c.rates(J, T, 1.0)
                a, cg, hg, TC = c.compton_analytic(J, T)
                q = lambda v: float((v * c.dm).sum() / c.F0)
                res[f"{case}-{law}-{name}"] = {"int_C/F0": q(r["compton"]), "int_abs_C/F0": q(np.abs(r["compton"])), "moment_int_C/F0": q(a), "moment_int_abs_C/F0": q(np.abs(a)),
                                               "gross_cooling/F0": q(cg), "gross_heating/F0": q(hg), "D": c.m.size, "F": c.y.size}
                e = res[f"{case}-{law}-{name}"]
                print("%-12s %-5s %-5s C %+.5f |C| %.5f (moment %+.5f %.5f)" % (case, law, name, e["int_C/F0"], e["int_abs_C/F0"], e["moment_int_C/F0"], e["moment_int_abs_C/F0"]), flush=True)
    if "skin70-C0.1" in cases:
        for r in (6.0002, 6.0005, 6.001, 6.003, 6.01):
            st = structure("skin70-C0.1", r)
            for law in ("rho", "ramp"):
                z = np.load(S14 / "source" / law / "skin70-C0.1.npz")
                i = int(np.argmin(np.abs(z["main_r"] - r)))
                c = C.Column(st, heat("uniform", st), y_hi=2000.0 * max(1.0, 26474 / st["Teff"]))
                T = np.exp(np.interp(np.log(c.m / c.m0), np.log(z["mu_s"]), np.log(z["main_T"][i])))
                J = c.coherent(T, iters=200)
                J4 = 4 * math.pi * float((J[0] * c.wn).sum())
                res[f"tenuous-{r:g}-{law}"] = {"k(T-T_C)/mc2": C.tenuous(st, 1.0, J4), "4piJ/F0": J4 / st["F0"], "tau0": st["tau0"], "Teff": st["Teff"]}
                print("tenuous", r, law, res[f"tenuous-{r:g}-{law}"], flush=True)
    write(Path(out) / ("oldfield-%s.json" % "_".join(cases)), res)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "solve":
        solve(a[2], float(a[3]), [float(x) for x in a[4].split(",")], a[5].split(","), a[6:])
    elif a[1] == "refine":
        refine(a[2], a[3], a[4], [a[5].replace("_", " ")] if len(a) > 5 else None)
    elif a[1] == "oldfield":
        oldfield(a[2], a[3:])
