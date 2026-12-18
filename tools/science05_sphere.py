"""SCIENCE-01/05 sections 2-3: whole-sphere integrals of the thin disk and the raised surfaces, in matched transfer stages (CPU, float64).

Quadrature: for R > 3 midpoints in launch angle a and screen azimuth psi (weights sin a); for R <= 3 only directions inside the escape cone
can reach the disk (inside the photon sphere a captured ray never comes out to r >= 6), so a = a_c (1 - x^3), x midpoints in (0, 1), with
the Jacobian 3 a_c x^2 and the whole sphere as denominator (the review's quadrature). Per surface (C200 k = 0, 1, 4, 7; O563 at selected radii):
  cover      sharp first contact (any entry), the rim's share, the sky still seen (no entry, escaped), unresolved at 12 pi with a bound on
             its light (unresolved solid angle x the largest per-ray light of the state)
  stages     at the first face entry (rim: absorbed, no light): proxy F(rho) (the ring-mean Page-Thorne flux; /04's steady light);
             isotropic bolometric g^4 F; limb g^4 F (1 + 2.06 mu) / 2.373; visible band: a blackbody at g T(rho) (T = 29,225 K (F / F_max)^1/4,
             scenario B) times the limb law, CIE 1931 XYZ (cosmic_engine.spectral). Sphere means; ratios to the thin disk.
  taper      the accepted point-ray opacity smoothstep((outer - rho) / width) at each entry radius, composited over up to three entries; light
             and sky transmission (a rim entry has opacity 0 at rho = outer: never a lamp)
  movement   against the thin disk on the same ray: the first radius moved by more than 5 / 20%, a different image (plane-crossing count) or
             face, a newly covered ray; light-weighted mean delay change
  annular    a sensitivity: the same light with each face's local flux scaled by dA_thin / dA_face = 1 / sqrt(1 + (k H')^2) per side
             (annular power preserved instead of fixed local flux)
Run: python tools/science05_sphere.py survey N [radii] | converge | interior  -> renders/refinements/SCIENCE-01/05/sphere/"""
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science05_surface as SF  # noqa: E402

OUT = SF.OUT / "sphere"
T_PEAK = 29225.0
LAST = 0.750363429512
RADII = (300.0, 200.0, 150.0, 100.0, 60.0, 40.0, 30.0, 20.0, 14.0, 10.0, 8.0, 6.0, 5.0, 4.0, 3.0, 2.5, 2.0, 1.6, 1.25, 1.0, LAST, 0.75)
O563_AT = (300.0, 150.0, 60.0, 30.0, 14.0, 3.0, LAST)
KS = (0.0, 1.0, 4.0, 7.0)


def flux(rho):
    import light02_scenario as LS
    r = np.clip(np.nan_to_num(rho, nan=7.0), 6.0 + 1e-12, None)
    return np.where(np.isfinite(rho) & (rho >= 6.0), LS.pt_closed(r), 0.0)


F_MAX = float(flux(np.linspace(6.001, 40, 200001)).max())


def bb_table():
    from cosmic_engine import spectral as S
    T = np.geomspace(200.0, 5.0e6, 3000)
    lam = S.grid(1.0)
    xyz = np.stack([S.xyz(lam, S.planck_lam(lam, t)) for t in T])
    return np.log(T), np.log(np.maximum(xyz, 1e-300))


LNT, LNXYZ = bb_table()


def bb_xyz(t):
    lt = np.log(np.clip(t, 200.0, 5.0e6))
    return np.stack([np.exp(np.interp(lt, LNT, LNXYZ[:, i])) for i in range(3)], -1)


def directions(R, n, focus=None):
    """(d (N,3), weights (N,)) of a quadrature, weights summing to the covered share of the sphere."""
    psi = (np.arange(n) + 0.5) * 2 * np.pi / n
    focus = (R <= 3.0) if focus is None else focus
    if focus:
        ac = SF.critical_angle(R)
        x = (np.arange(n) + 0.5) / n
        a = ac * (1 - x ** 3)
        wa = 3 * ac * x ** 2 / n
    else:
        a = (np.arange(n) + 0.5) * np.pi / n
        wa = np.full(n, np.pi / n)
    A, P = np.meshgrid(a, psi, indexing="ij")
    d = np.stack([np.sin(A) * np.cos(P), np.sin(A) * np.sin(P), np.cos(A)], -1).reshape(-1, 3)
    w = (np.sin(A) * wa[:, None] * (2 * np.pi / n) / (4 * np.pi)).ravel()
    return d, w


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def lights(em, k):
    """Per ray light of each stage at one entry (zero where it is not a face)."""
    f = em["face"]
    F = np.where(f, flux(em["rho"]), 0.0)
    g, mu = np.where(f, em["g"], 1.0), np.where(f, em["mu"], 1.0)
    limb = (1 + SF.LIMB * mu) / SF.LIMB_NORM
    t = np.where(f, T_PEAK * (F / F_MAX) ** 0.25, 1.0)
    xyz = np.where(f[:, None], bb_xyz(g * t) * limb[:, None], 0.0)
    slope = SF.dH(np.where(f, em["rho"], 7.0))
    area = 1.0 / np.sqrt(1.0 + (k * slope) ** 2)
    return {"proxy": F, "iso": g ** 4 * F, "limb": g ** 4 * F * limb, "visY": xyz[:, 1], "visX": xyz[:, 0], "visZ": xyz[:, 2],
            "limb_annular": g ** 4 * F * limb * area}


def survey_radius(R, n, h=math.pi / 512, focus=None, o563=None):
    d, w = directions(R, n, focus)
    surf = [("C200", k) for k in KS]
    if o563 if o563 is not None else any(abs(R - x) < 1e-9 for x in O563_AT):
        surf += [("O563", k) for k in KS]
    began = time.perf_counter()
    tr = SF.trace(R, d, surf, h=h)
    out = {"R": R, "n": n, "h": h, "focus": bool((R <= 3.0) if focus is None else focus), "rays": int(d.shape[0]), "weight_sum": float(w.sum()),
           "counters": tr["counters"], "ends": {k: float(w[tr["end"] == v].sum()) for k, v in (("escape", 1), ("horizon", 2), ("dark_E_le_0", 3), ("unresolved", 4))},
           "surfaces": {}}
    thin = {}
    for si, (e, k) in enumerate(surf):
        ems = [SF.emission(R, tr, si, m) for m in range(SF.MAX_ENTRIES)]
        em = ems[0]
        L0 = lights(em, k)
        has = tr["entries"][si] > 0
        kind = tr["kind"][si, 0]
        rec = {"cover_sharp": float(w[has].sum()), "rim": float(w[(kind == 2) | (kind == 3)].sum()), "face": float(w[em["face"]].sum()),
               "sky_seen_sharp": float(w[~has & (tr["end"] == 1)].sum()), "max_entries_reached": float(w[tr["entries"][si] >= SF.MAX_ENTRIES].sum()),
               "invalid_mu": int(((em["mu"] <= 0) | (em["mu"] > 1 + 1e-12))[em["face"]].sum()), "min_timelike": float(np.nanmin(np.where(em["face"], em["timelike"], np.inf))) if em["face"].any() else None,
               "stages": {s: float((v * w).sum()) for s, v in L0.items()},
               "by_face": {f: {s: float((v * w)[kind == kv].sum()) for s, v in L0.items() if s in ("limb", "visY")} for f, kv in (("top", 1), ("bottom", -1))},
               "by_order": {}}
        cr = tr["crossings"][si, 0]
        for o in np.unique(cr[em["face"]]):
            sel = em["face"] & (cr == o)
            rec["by_order"][int(o)] = {"solid_angle": float(w[sel].sum()), "limb": float((L0["limb"] * w)[sel].sum()), "visY": float((L0["visY"] * w)[sel].sum())}
        # unresolved: the largest per-ray light of this state times the unresolved solid angle
        un = tr["end"] == 4
        rec["unresolved_light_bound"] = {s: float(w[un].sum() * (np.nanmax(v[em["face"]]) if em["face"].any() else 0.0)) for s, v in L0.items() if s in ("limb", "visY")}
        # tapered opacity over entries
        outer, width = SF.EXTENTS[e]
        trans = np.ones(d.shape[0])
        taper = {s: np.zeros(d.shape[0]) for s in ("limb", "visY")}
        for m, emm in enumerate(ems):
            inn = tr["entries"][si] > m
            o = np.where(inn, smoothstep((outer - np.nan_to_num(emm["rho"], nan=outer)) / width), 0.0)
            Lm = lights(emm, k) if m else L0
            for s in taper:
                taper[s] += trans * o * Lm[s]
            trans *= 1 - o
        rec["taper"] = {"limb": float((taper["limb"] * w).sum()), "visY": float((taper["visY"] * w).sum()),
                        "sky_transmission": float((trans * w)[tr["end"] == 1].sum()), "cover": float(((1 - trans) * w).sum()),
                        "residual_after_max_entries": float((trans * w)[tr["entries"][si] >= SF.MAX_ENTRIES].sum())}
        if k == 0:
            thin[e] = (em, has, cr, L0)
        else:
            em0, has0, cr0, L00 = thin[e]
            same = has & has0 & em["face"] & em0["face"] & (cr == cr0) & (kind == tr["kind"][surf.index((e, 0.0)), 0])
            mv = np.abs(em["rho"] - em0["rho"]) / em0["rho"]
            lw = L0["limb"] * w
            rec["movement"] = {"new_cover": float(w[has & ~has0].sum()), "moved_over_5pct": float(w[same & (mv > 0.05)].sum()), "moved_over_20pct": float(w[same & (mv > 0.2)].sum()),
                               "image_or_face_changed": float(w[has & has0 & ~same].sum()),
                               "light_weighted_delay_change_M": float((lw * np.where(same, em["delay"] - em0["delay"], 0.0)).sum() / max(lw[same].sum(), 1e-300)),
                               "light_weighted_abs_delay_change_M": float((lw * np.where(same, np.abs(em["delay"] - em0["delay"]), 0.0)).sum() / max(lw[same].sum(), 1e-300)),
                               "light_weighted_g_ratio": float((lw * np.where(same, em["g"] / em0["g"], 0.0)).sum() / max(lw[same].sum(), 1e-300)),
                               "light_weighted_mu": float((lw * np.where(em["face"], em["mu"], 0.0)).sum() / max(lw.sum(), 1e-300)),
                               "thin_light_weighted_mu": float((L00["limb"] * w * np.where(em0["face"], em0["mu"], 0.0)).sum() / max((L00["limb"] * w).sum(), 1e-300))}
        out["surfaces"][f"{e} k={k:g}"] = rec
    out["seconds"] = time.perf_counter() - began
    return out


def _job(args):
    return survey_radius(*args)


def velocity(n=384, radii=(60.0, 30.0, 14.0, 8.0, 5.0, 3.0, 2.0, LAST)):
    """Sensitivity to the assumed rotation off the plane: limb and visible light with Omega = r^-3/2 against rho^-3/2 (C200)."""
    out = {}
    for R in radii:
        d, w = directions(R, n)
        surf = [("C200", k) for k in KS]
        tr = SF.trace(R, d, surf)
        rec = {}
        for si, (e, k) in enumerate(surf):
            a, b = lights(SF.emission(R, tr, si), k), lights(SF.emission(R, tr, si, omega="sph"), k)
            em = SF.emission(R, tr, si, omega="sph")
            rec[f"k={k:g}"] = {s: [float((a[s] * w).sum()), float((b[s] * w).sum())] for s in ("limb", "visY")} | {
                "min_timelike_sph": float(np.nanmin(np.where(em["face"], em["timelike"], np.inf))) if em["face"].any() else None}
        out[f"{R:.9g}"] = rec
        print(R, {k: {s: round(v[s][1] / v[s][0] - 1, 5) for s in ("limb", "visY")} for k, v in rec.items()}, flush=True)
    (OUT / f"velocity-{n}.json").write_text(json.dumps(out, indent=1))


def survey(n=768, radii=RADII, workers=6, tag=""):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"survey-{n}{tag}.json"
    res = json.loads(path.read_text()) if path.exists() else {}
    todo = [R for R in radii if f"{R:.9g}" not in res]
    with ProcessPoolExecutor(workers) as ex:
        for R, r in zip(todo, ex.map(_job, [(R, n) for R in todo])):
            res[f"{R:.9g}"] = r
            path.write_text(json.dumps(res, indent=1))
            s = r["surfaces"]
            print(n, R, round(r["seconds"]), {k: round(s[f"C200 k={k:g}"]["stages"]["limb"] / s["C200 k=0"]["stages"]["limb"] - 1, 4) for k in KS[1:]},
                  "unres", r["ends"]["unresolved"], flush=True)


def converge(workers=6):
    """Numerical variants at selected radii: grid N, step h, quadrature (uniform against escape-cone focus at R <= 3)."""
    jobs = []
    for R in (30.0, 5.0, 3.0, 2.0, LAST):
        for n in (384, 1024):
            jobs.append(((R, n), f"n={n}"))
        jobs.append(((R, 384, math.pi / 1024), "n=384 h=pi/1024"))
        jobs.append(((R, 768, math.pi / 256), "n=768 h=pi/256"))
        if R <= 3.0:
            jobs.append(((R, 768, math.pi / 512, False), "n=768 uniform"))
            jobs.append(((R, 1536, math.pi / 512, False), "n=1536 uniform"))
    path = OUT / "converge.json"
    res = json.loads(path.read_text()) if path.exists() else {}
    todo = [(a, t) for a, t in jobs if f"{a[0]:.9g} {t}" not in res]
    with ProcessPoolExecutor(workers) as ex:
        for (a, t), r in zip(todo, ex.map(_job, [a for a, _ in todo])):
            res[f"{a[0]:.9g} {t}"] = r
            path.write_text(json.dumps(res, indent=1))
            print(a[0], t, round(r["seconds"]), flush=True)


def interior():
    """The review's interior distinction at R = 0.75 and the last stored radius: zero-E boundary, critical angle, a 125 degree ray."""
    out = {}
    for R in (0.75, LAST):
        a0 = math.degrees(math.acos(-1 / math.sqrt(2 / R)))
        ac = math.degrees(SF.critical_angle(R))
        cap = lambda deg: (1 + math.cos(math.radians(deg))) / 2  # noqa: E731
        rays = {}
        for deg in (120.0, 122.0, 123.0, 125.0, 127.0, 128.0, 130.0):
            a = math.radians(deg)
            d = np.array([[math.sin(a), 0.0, math.cos(a)]])
            tr = SF.trace(R, d, [("C200", 0.0)], h=math.pi / 4096)
            al, E, L, u0, w0, e2 = SF.launch(R, d)
            # follow u to its smallest value (largest r) for the record
            u, w, umin, phi = u0, float(w0[0]), u0, 0.0
            if E[0] > 0:
                for _ in range(200000):
                    u, w, _ = (float(v[0]) for v in SF._rk4(np.array([u]), np.array([w]), np.array([0.0]), E, L, math.pi / 4096))
                    phi += math.pi / 4096
                    umin = min(umin, u)
                    if u <= 0 or (u >= 0.5 and w > 0) or phi > SF.PHI_MAX:
                        break
            rays[f"{deg:g}"] = {"E": float(E[0]), "end": {0: "-", 1: "escaped", 2: "back to r = 2 (no exterior source)", 3: "E <= 0 (dark)", 4: "unresolved"}[int(tr["end"][0])],
                                "largest_r": (1 / umin if umin > 0 else math.inf) if E[0] > 0 else None, "disk_entries": int(tr["entries"][0, 0])}
        out[f"{R:.9g}"] = {"zero_E_angle_deg": a0, "critical_angle_deg": ac, "inward_cap_zero_E": cap(a0), "inward_cap_critical": cap(ac), "difference_points": 100 * (cap(ac) - cap(a0)), "rays": rays}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "interior.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "survey":
        n = int(sys.argv[2])
        radii = tuple(float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else RADII
        survey(n, radii, workers=int(sys.argv[4]) if len(sys.argv) > 4 else 6)
    elif cmd == "converge":
        converge()
    elif cmd == "velocity":
        velocity()
    elif cmd == "interior":
        interior()
