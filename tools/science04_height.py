"""SCIENCE-01/04 section 4: what a disk of finite height hides, as geometry only (float64, CPU).

Coordinates: the black hole at the origin, the disk's normal n (68 degrees from the observer's outward radial direction, as in
tools/science04_geometry.py), cylindrical rho = sqrt(r^2 - z^2) and z = x.n. The emitting surface is z = +-Z(rho) for 6 <= rho <= outer:
  Z(rho) = k H(rho), H the one-zone alpha-disk half-thickness of scenario B (tools/light02_scenario.vertical with the Page-Thorne flux;
  JOURNEY-01/01), k in KS: 0 is the thin disk, 1 the pressure scale height, 4 about where electron scattering depth 1 lies above a
  Gaussian atmosphere with tau_es ~ 10^3-10^4, 7 the photosphere of radiation-MHD shearing boxes (Hirose, Krolik & Stone 2006).
  H -> 0 at 6 r_g (zero torque): no inner wall. At the outer edge the slab simply ends; a ray entering through that rim face counts as
  covered and is reported separately (rim), never as emission.
A ray is followed in its orbital plane (u(phi) as tools/science04_geometry.py). Its height relative to the disk plane, z/r, vanishes only at
the plane crossings phi_k, and |z|/r <= Z/rho <= eps (the largest aspect, about 0.08 for k = 7) holds only within |phi - phi_k| <=
asin(eps / A) of them (A: the amplitude of z/r on the ray's plane). Each such window is sampled with SUB points (Hermite u) and the first
sample inside the slab is refined by bisection. Covered: any encounter (sharp) or 1 - product of (1 - smooth opacity at the entry rho).
Also recorded: a steady-source light (the ring-mean Page-Thorne flux at the radius first seen, per solid angle; no texture, Doppler or
gravitational shift, limb law or later images: it shows how far height moves the visible emission, nothing more), and which crossing's window holds the first encounter, against the thin disk's first hit (a later image replaced by an earlier one).
Run: python tools/science04_height.py survey [N] [SUB]  -> renders/refinements/SCIENCE-01/04/height/"""
import json
import warnings
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science04_geometry as G  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
OUT = ROOT / "renders/refinements/SCIENCE-01/04/height"
KS = (0.0, 1.0, 4.0, 7.0)
RADII = (300.0, 200.0, 150.0, 60.0, 30.0, 14.0, 8.0, 5.0, 3.0)


def thickness():
    """(rho, H) of scenario B's one-zone alpha disk, rho from 6 to 600 r_g, H in r_g; cached."""
    path = OUT / "thickness.json"
    if path.exists():
        d = json.loads(path.read_text())
        return np.array(d["rho"]), np.array(d["H"])
    import light02_scenario as LS
    from journey01_disk import LAMBDA, M, scenario
    sc = scenario()
    rho = np.unique(np.concatenate([6 + np.geomspace(1e-4, 2.0, 40), np.geomspace(8.0, 600.0, 160)]))
    flux = LS.pt_closed(rho) * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2
    H = []
    for x, f in zip(rho, flux):
        v = LS.vertical(M, float(x), float(f)) if f > 0 else []
        H.append(v[-1]["H_over_r"] * x if v else 0.0)
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"scenario": {"M_sun": M, "L_over_L_Edd": LAMBDA, "alpha": 0.1}, "rho": rho.tolist(), "H": H}, indent=1))
    return rho, np.array(H)


def cover(R, n, ks=KS, sub=64, h=None, extents=G.EXTENTS, chunk=256):
    h = h or np.pi / 512
    rho_t, H_t = thickness()
    zmax = lambda rho, k: k * np.interp(rho, rho_t, H_t, left=0.0, right=H_t[-1])  # noqa: E731
    alpha = (np.arange(n) + 0.5) * np.pi / n
    psi = (np.arange(n) + 0.5) * 2 * np.pi / n
    w_alpha = np.sin(alpha) * (np.pi / n) * (2 * np.pi / n) / (4 * np.pi)
    i = G.INCLINATION
    # In the ray's plane (radial e0, tangential e1 at azimuth psi from the normal's projection): z/r = cos(phi) cos i + sin(phi) sin i cos psi.
    a_c, a_s = np.cos(i), np.sin(i) * np.cos(psi)
    amp = np.hypot(a_c, a_s)
    phi0 = np.arctan2(np.cos(i), -np.sin(i) * np.cos(psi))
    aspect = float((H_t / rho_t).max()) * 1.05
    sub += 1 - sub % 2                                     # odd: the window's centre (the plane crossing) is always a sample
    s = np.linspace(-1.0, 1.0, sub)
    keys = [(e, k) for e in extents for k in ks]
    tot = {f"{e} k={k:g} {m}": 0.0 for e, k in keys for m in ("sharp", "smooth", "rim", "earlier_image", "moved_over_5pct", "moved_over_20pct", "steady_light")}
    import light02_scenario as LS
    flux = lambda rho: np.where(np.isfinite(rho), LS.pt_closed(np.clip(np.nan_to_num(rho, nan=7.0, posinf=7.0), 6.0 + 1e-9, None)), 0.0)  # noqa: E731
    cols = None
    for a in range(0, n, chunk):
        al = alpha[a:a + chunk]
        cols = np.arange(al.size)
        U, D, end = G.orbits(R, al, h)
        wa = w_alpha[a:a + chunk][None, :]
        first = {key: np.full((n, al.size), np.inf) for key in keys}       # orbital angle of the first encounter
        order = {key: np.full((n, al.size), -1) for key in keys}
        rim = {key: np.zeros((n, al.size), bool) for key in keys}
        seen = {key: np.full((n, al.size), np.nan) for key in keys}         # rho of the first encounter
        trans = {key: np.ones((n, al.size)) for key in keys}
        for k in ks:
            # where |z| / r <= k * max(H / rho): at most this far from a crossing; no further than half a turn (windows never overlap)
            half = np.arcsin(np.minimum(1.0, k * aspect / amp)) * 0.999 if k else np.zeros(n)
            for kk in range(int(np.ceil(G.PHI_MAX / np.pi)) + 1):
                centre = phi0 + kk * np.pi
                if (centre - half >= end.max()).all():
                    break
                for q in range(n):
                    phis = centre[q] + half[q] * s[:, None] * np.ones((1, al.size))          # (sub, alpha)
                    ok = (phis >= 0) & (phis < end[None, :])
                    u = np.stack([G.hermite(U, D, h, np.clip(np.minimum(p, end - 1e-12), 0, None)) for p in phis])
                    r = np.where(ok & (u > 0), 1.0 / np.where(ok & (u > 0), u, 1.0), np.inf)
                    z = np.where(np.isfinite(r), r * (np.cos(phis) * a_c + np.sin(phis) * a_s[q]), np.inf)
                    rho = np.where(np.isfinite(r), np.sqrt(np.maximum(r * r - z * z, 0.0)), np.inf)
                    for e in extents:
                        outer, width = extents[e]
                        if k == 0:
                            inside = (np.arange(sub) == sub // 2)[:, None] & (rho >= G.INNER) & (rho <= outer)
                        else:
                            inside = np.isfinite(r) & (rho >= G.INNER) & (rho <= outer) & (np.abs(z) <= zmax(rho, k))
                        hit = inside.any(0)
                        j = np.argmax(inside, 0)
                        at = np.where(hit, phis[j, cols], np.inf)
                        rho_hit = rho[j, cols]
                        prev = np.maximum(j - 1, 0)
                        is_rim = hit & (j > 0) & (rho[prev, cols] > outer) & np.isfinite(rho[prev, cols])
                        key = (e, k)
                        new = hit & (at < first[key][q])
                        first[key][q] = np.where(new, at, first[key][q])
                        order[key][q] = np.where(new, kk, order[key][q])
                        rim[key][q] = np.where(new, is_rim, rim[key][q])
                        seen[key][q] = np.where(new, rho_hit, seen[key][q])
                        x = np.clip((outer - rho_hit) / width, 0.0, 1.0)
                        trans[key][q] *= np.where(hit, 1.0 - x * x * (3 - 2 * x), 1.0)
        for e, k in keys:
            key, thin = (e, k), (e, 0.0)
            covered = np.isfinite(first[key])
            tot[f"{e} k={k:g} sharp"] += float((covered * wa).sum())
            tot[f"{e} k={k:g} smooth"] += float(((1 - trans[key]) * wa).sum())
            tot[f"{e} k={k:g} rim"] += float((rim[key] * wa).sum())
            # a later image of the thin disk now hidden behind an earlier crossing's slab (both cover the ray; the slab is seen first)
            tot[f"{e} k={k:g} earlier_image"] += float((((order[key] >= 0) & (order[thin] > order[key])) * wa).sum())
            # the same image, first seen at another radius (the slab's top face before the mid-plane): the visible material moves
            same = (order[key] >= 0) & (order[key] == order[thin])
            moved = np.abs(seen[key] - seen[thin]) / np.where(same, seen[thin], 1.0)
            tot[f"{e} k={k:g} moved_over_5pct"] += float(((same & (moved > 0.05)) * wa).sum())
            tot[f"{e} k={k:g} moved_over_20pct"] += float(((same & (moved > 0.20)) * wa).sum())
            # steady source: the ring-mean Page-Thorne flux at the radius first seen (no texture, shifts, limb law or later images)
            tot[f"{e} k={k:g} steady_light"] += float((np.where(np.isfinite(first[key]) & ~rim[key], flux(seen[key]), 0.0) * wa).sum())
    return tot


def survey(n=512, sub=64):
    OUT.mkdir(parents=True, exist_ok=True)
    rows, began = {}, time.perf_counter()
    for R in RADII:
        rows[f"{R:g}"] = cover(R, n, sub=sub)
        print(n, sub, R, {k: round(v, 5) for k, v in rows[f"{R:g}"].items() if "smooth" not in k}, round(time.perf_counter() - began), flush=True)
    rho, H = thickness()
    (OUT / f"height-{n}-{sub}.json").write_text(json.dumps({"grid": f"{n} x {n}", "window_samples": sub, "ks": KS, "rows": rows,
                                                            "H_at": {f"{x:g}": float(np.interp(x, rho, H)) for x in (6.5, 10, 18, 30, 60, 100, 200, 400, 563)},
                                                            "seconds": time.perf_counter() - began}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "survey":
        survey(*(int(v) for v in sys.argv[2:]))
