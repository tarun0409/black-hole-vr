"""SCIENCE-01/16: size of what models A-D leave out.
  python tools/science16_limits.py estimate OUT        solved model C states -> OUT/limits.json
  python tools/science16_limits.py test OUT CASE R T [LAW]   one matched model C solve with a changed opacity (T from TESTS) -> OUT/test-CASE-R-T[-LAW].json
Metals are not in any solve. Two textbook scales bound them:
  deep gas   Kramers laws (Schwarzschild 1958; Carroll & Ostlie eqs 9.22-9.23, m^2/kg): bf 4.34e21 (g/t) Z (1+X) rho T^-3.5, ff 3.68e18 g_ff (1-Z)(1+X) rho T^-3.5, so bf/ff = 1179 Z/(1-Z)/t with the
             guillotine factor t = 1 to 100, Z = 0.0134 (Asplund et al. 2009)
  photosphere  neutral silicon (8.152 eV, Si/H = 3.2e-5, partition functions 10 and 6) is the largest UV metal continuum of a cool H/He photosphere; it starts at 152.1 nm, so the share of the Planck
             flux emitted shortward of 152.1 nm bounds the energy it can move
The matched solves ask how far such opacity moves the bands. They are opacity tests: every layer keeps an LTE source function, and the added absorber has the free-free frequency shape. None is a metal or
non-LTE model.
Also listed: departure coefficients b_n estimated from the solved field (tools/science16_solve.departure), H- share, molecular hydrogen and Rayleigh scattering of the same layers.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science16_solve as S  # noqa: E402

Z, SI, CHI, EDGE = 0.0134, 3.2e-5, 8.1517, 152.1e-9
RADII = (6.1, 6.3, 8.0, 14.149450944479696, 30.0, 50.32557370786742, 68.37623628738322, 79.70092170867146, 100.0)


HOT = 4e4                                                                    # K, where the added metal-like opacity switches on (smoothly, as (T/HOT)^6)
TESTS = {"base": {}, "metal2": {"ff": 2.0}, "metal10": {"ff": 10.0}, "b2b3": {"levels": (2.8, 2.2)}, "b2b3low": {"levels": (0.88, 1.4)},
         "bf0.3": {"scale": 0.3}, "bf0.1": {"scale": 0.1}, "bf0.03": {"scale": 0.03}, "bf0.01": {"scale": 0.01}}


def test(out, case, r, name, law="uniform"):
    r = min(np.concatenate([*S.main_radii(), S.EXTRA]), key=lambda x: abs(x - r))
    c, q = S.state(case, float(r), "C", law), TESTS[name]
    col = S.column(case, float(r), "C", law, dict(S.OPTS))
    col.cont.sH = col.cont.sH * q.get("scale", 1.0)
    if "levels" in q:
        col.cont.sH[1:3] *= np.array(q["levels"])[:, None]
    if "ff" in q:
        old = col.cont.parts

        def parts(rho, T, model, p=None):
            k, es, p = old(rho, T, model, p)
            return k | {"metal-like": k["ff"] * (q["ff"] / (1 + (HOT / np.atleast_1d(T)) ** 6))[:, None]}, es, p
        col.cont.parts = parts
    with np.errstate(all="ignore"):
        col.solve(np.exp(np.interp(np.log(col.m), np.log(c.m), np.log(c.T))), iters=70, start="none")
    h = S.clean(col.hist)[-1]
    e = {"case": case, "r": float(r), "law": law, "test": name, "change": q, "accepted": S.C.accepted(col.hist), "settled": S.settled(h), "int_abs": h["int_abs"], "dlnT": h["dlnT"], "emergent/F0-1": S.formal_flux(col),
         "band": {g: float(S.band_ratio(col, float(g), [0.5])[0]) for g in ("1", "4.4", "7")}, "T_tau_0.1_1_3_10_100": np.exp(np.interp(np.log([0.1, 1, 3, 10, 100]), np.log(S.KES * col.m), np.log(col.T))).tolist()}
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / f"test-{case}-{r:.6g}-{name}{'' if law == 'uniform' else '-' + law}.json").write_text(json.dumps(e, indent=1), encoding="utf-8", newline="\n")
    print("%-12s r %-8.5g %-7s %-8s ok %s emerg %+.1e | g1 %.4f g4.4 %.4f g7 %.4f | T %s" % (case, r, law, name, e["accepted"] or e["settled"], e["emergent/F0-1"], *e["band"].values(), " ".join("%.0f" % t for t in e["T_tau_0.1_1_3_10_100"])), flush=True)


def planck_share(T, lam):
    x = S.H_PL * S.C_L / (lam * S.KB * T)
    return 15 / math.pi ** 4 * sum(math.exp(-n * x) * (x ** 3 / n + 3 * x ** 2 / n ** 2 + 6 * x / n ** 3 + 6 / n ** 4) for n in range(1, 60))


def silicon(T, ne):
    """Neutral fraction of Si I / Si II in LTE, ne in cm^-3."""
    ion = 2.4146e15 * T ** 1.5 * 2 * 6 / 10 * math.exp(-CHI * S.I.EV / (S.KB * T)) / ne
    return 1 / (1 + ion)


def main(out):
    lo, hi = (1179 * Z / (1 - Z) / t for t in (100, 1))
    res = {"kramers_metal_bf_over_ff": [lo, hi], "states": {}}
    near = lambda r: min(np.concatenate([*S.main_radii(), S.EXTRA]), key=lambda x: abs(x - r))
    for case in ("skin70-C0.1", "skinmu-C0.1", "none-C1"):
        for r in map(near, RADII):
            c = S.state(case, float(r), "C")
            p = S.I.populations(c.rho, c.T, c.cont.lv)
            fo = dict(zip(S.VIEWS, S.formation(c, np.array(list(S.VIEWS.values())))))
            told = S.KES * c.m
            e = {"Teff": c.Teff, "tau_old_below_which_T>1e5": float(told[np.flatnonzero(c.T < 1e5)[-1]]) if (c.T[-1] > 1e5 and (c.T < 1e5).any()) else None}
            b = S.departure(c, p)
            for v in ("550", "obs550 g4.4", "obs550 g7"):
                f = fo[v]
                x = f["contribution_10_50_90"][1]
                at = lambda y: float(np.interp(math.log(x), np.log(told), y))
                T, ne = at(c.T), at(p["ne"])
                nh2 = float(np.interp(math.log(x), np.log(told), 4 * np.exp(-10.1988 * S.I.EV / (S.KB * c.T)) * p["HI"] / (p["HI"] + p["HII"])))
                si = silicon(T, ne)
                e[v] = {"tau_old_10_50_90": f["contribution_10_50_90"], "T": T, "ne_cm3": ne, "b1_b2_b3": [at(b[n]) for n in (1, 2, 3)], "H-": f["Hminus/(ka+Hminus)"], "H2": f["H2/HI"], "Rayleigh": f["Rayleigh/chi"], "SiI_fraction": si,
                        "SiI_over_HI_n2_per_H": SI * si / nh2, "flux_share_below_152nm": planck_share(T, EDGE), "flux_share_below_152nm_at_Teff": planck_share(c.Teff, EDGE)}
            res["states"][f"{case}-{r:.6g}"] = e
            q = e["obs550 g4.4"]
            print("%-12s r %-8.5g Teff %-6.0f T>1e5 K below tau_old %-6s | 550 T %-6.0f b %.2f %.2f %.2f H- %.3f <152nm %.1e | g4.4 T %-6.0f b %.2f %.2f %.2f <152nm %.1e" % (
                case, r, c.Teff, "none" if e["tau_old_below_which_T>1e5"] is None else "%.3g" % e["tau_old_below_which_T>1e5"], e["550"]["T"], *e["550"]["b1_b2_b3"], e["550"]["H-"], e["550"]["flux_share_below_152nm"], q["T"], *q["b1_b2_b3"], q["flux_share_below_152nm"]), flush=True)
    print("Kramers metal bound-free over free-free, Z = %.4f: %.2f (t = 100) to %.1f (t = 1)" % (Z, lo, hi))
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "limits.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    a = sys.argv
    main(a[2]) if a[1] == "estimate" else test(a[2], a[3], float(a[4]), *a[5:])
