"""SKY-01/03 section 9 (P2): forward mapping of significant stellar images. A CPU float64 feasibility experiment.

Spherical symmetry reduces the inverse map to one dimension: a ray launched at angle alpha from the outward radial (+z)
in the falling observer's frame, in the plane of azimuth psi, escapes at orbit angle Phi(alpha) (tools/ring02_orbit.py,
closed form, the renderer's conventions), and its source direction is cos(Phi) z + sin(Phi) t(psi). The table
Phi(alpha) depends only on the observer radius, so one table per frame serves every star. A source at polar angle
Phi_s and azimuth psi_s has images where
    Phi(alpha) = Phi_s + 2 pi k        (azimuth psi_s; k = 0 primary, 1, 2, ... higher orders)
    Phi(alpha) = 2 pi (k + 1) - Phi_s  (azimuth psi_s + pi; the secondary and its higher orders)
and the point-source magnification in the observer's frame is mu = sin(alpha) / (|sin Phi_s| |dPhi/dalpha|).
mu diverges at Phi_s -> 0 or pi (the caustics: a source on the axis behind or in front of the hole forms an Einstein
ring): there forward mapping of a point is not a finite ordinary image and the inverse-mapped kernel (or a source-size
model) must be used; the experiment flags such sources and does not draw rings.

Validation against the accepted inverse-mapped renders (SKY-01/02 bright-star study: one catalogue star, the
renderer's exact direct kernel 'solo', ring view stars, geometry only, 7680 x 3840 equirectangular, photon-sphere
vicinity and horizon; the brightest star within 25 degrees of the hole and one near 60 degrees): every predicted image
(k <= 3) is placed in the frame, matched to the rendered images, and compared in position (px) and flux (mu F). Disk
crossings: every disk-plane crossing before escape (ring02_orbit.first_crossing, then every pi), and whether one lies
in the disk annulus (6-18 r_g); images the renderer does not show should be exactly those.
Workload: the table (2 x 10^5 alphas, log-refined toward the critical angle) and the inversion for the 4,096
significant stars of the sky02 catalogue, timed on one CPU process; and the fraction of significant stars within
caustic zones (|sin Phi_s| small enough that mu > 10 for the primary or secondary).
Run from the project venv: python tools/sky03_forward.py
"""
import json
import sys
import time
from math import pi
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import ring02_orbit as orb  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/03/forward"
BRIGHT = ROOT / "renders/refinements/SKY-01/02/bright"
LUMA = np.array([0.2126, 0.7152, 0.0722])


def radius(state):
    from cosmic_engine.offline import InfallTimeline, RadialInfall
    import sky02_galaxy_path as GP
    fall, tl = RadialInfall(60.0), InfallTimeline(300.0)
    return float(fall.radius_at_time(tl.proper_time_at(GP.film_time(state), fall)))


class Table:
    """Phi(alpha) for escaping rays at observer radius r: monotone branch from alpha ~ 0 to the critical angle."""

    def __init__(self, r, n=200000):
        self.r = r
        ac = orb.critical_alpha(r)
        self.ac = ac
        lin = np.linspace(1e-7, ac * (1 - 1e-3), n // 2)
        near = ac - np.geomspace(ac * 1e-3, ac * 1e-13, n // 2)      # log-refined toward the critical curve
        a = np.concatenate([lin, near])
        o = orb.Orbits(r, a, ac)
        ok = o.kind == 0
        self.alpha, self.phi = a[ok], o.phi_end[ok]
        order = np.argsort(self.alpha)
        self.alpha, self.phi = self.alpha[order], self.phi[order]
        self.monotone = bool(np.all(np.diff(self.phi) > 0))

    def invert(self, target):
        """alpha with Phi(alpha) = target (array), by interpolation then two Newton steps on the closed form."""
        a = np.interp(target, self.phi, self.alpha, left=np.nan, right=np.nan)
        for _ in range(2):
            ok = np.isfinite(a)
            if not ok.any():
                break
            h = 1e-9
            o0, o1 = orb.Orbits(self.r, a[ok], self.ac), orb.Orbits(self.r, a[ok] + h, self.ac)
            slope = (o1.phi_end - o0.phi_end) / h
            a[ok] = a[ok] - (o0.phi_end - target[ok]) / slope
        return a

    def slope(self, a):
        h = np.maximum(1e-9, 1e-7 * np.abs(self.ac - a))
        return (orb.Orbits(self.r, a + h, self.ac).phi_end - orb.Orbits(self.r, a - h, self.ac).phi_end) / (2 * h)


def images(table, s, kmax=3):
    """Images of unit source directions s (N, 3): list of (star index, order k, side, alpha, psi, mu, direction)."""
    phis = np.arccos(np.clip(s[:, 2], -1, 1))
    psis = np.arctan2(s[:, 1], s[:, 0])
    out = []
    for k in range(kmax + 1):
        for side, target, psi in ((+1, phis + 2 * pi * k, psis), (-1, 2 * pi * (k + 1) - phis, psis + pi)):
            a = table.invert(target)
            ok = np.isfinite(a)
            if not ok.any():
                continue
            idx = np.nonzero(ok)[0]
            mu = np.sin(a[ok]) / (np.abs(np.sin(phis[ok])) * np.abs(table.slope(a[ok])))
            d = np.stack([np.sin(a[ok]) * np.cos(psi[ok]), np.sin(a[ok]) * np.sin(psi[ok]), np.cos(a[ok])], 1)
            for j, i in enumerate(idx):
                out.append(dict(star=int(i), k=k, side=side, alpha=float(a[i]), psi=float(psi[i]), mu=float(mu[j]), direction=d[j]))
    return out


DISK = (6.0, 18.0)          # black_hole.frag inner_radius; RenderConfig.disk_outer_radius (D09)


def disk_crossings(r, alpha, psi):
    """Radii of every disk-plane crossing before escape (phi_k = phi_1 + (k - 1) pi < Phi_end), and whether any lies
    within the disk annulus (the D09 disk is optically thick there: the sky behind is occulted)."""
    phi1 = float(orb.first_crossing(np.array([psi]), orb.disk_normal())[0])
    o = orb.Orbits(r, np.array([alpha]))
    phis = phi1 + pi * np.arange(8)
    phis = phis[phis < o.phi_end[0]]
    if not phis.size:
        return False, []
    u = o.u_at(phis[None, :])[0]
    radii = [float(1 / x) if x > 0 else float("inf") for x in u]
    return any(DISK[0] <= x <= DISK[1] for x in radii), radii


def equirect_px(d, w, h):
    lon = np.arctan2(d[0], -d[2]); lat = np.arcsin(np.clip(d[1], -1, 1))
    return (0.5 - lat / pi) * h - 0.5, (lon / (2 * pi) + 0.5) * w - 0.5


def validate():
    import sky02_bright as B
    picks = B.stars()
    result = {}
    for state in ("photon-sphere", "horizon"):
        r = radius(state)
        table = Table(r)
        w, h = 7680, 3840
        lat = (0.5 - (np.arange(h) + 0.5) / h) * pi
        sa = (np.cos(lat) * (2 * pi / w) * (pi / h))[:, None]
        for sname, star in picks.items():
            ref = np.load(BRIGHT / f"{state}-{w}-{sname}-ref.npy")[::-1]          # saved bottom-up
            flux = float(np.asarray(star["rgb"]) @ LUMA)
            s = np.asarray(star["direction"], float)[None]
            imgs = images(table, s)
            lab, n = B.components(ref > 0.01 * ref.max())
            rendered = []
            for k in range(1, n + 1):
                m = lab == k
                grown = m.copy()
                for _ in range(3):
                    grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
                yy, xx = np.nonzero(grown)
                wgt = (ref * sa)[yy, xx]
                rendered.append(dict(flux=float(wgt.sum()), y=float((wgt * yy).sum() / wgt.sum()), x=float((wgt * xx).sum() / wgt.sum()), used=False))
            rows = []
            for im in imgs:
                py, px = equirect_px(im["direction"], w, h)
                best = min(rendered, key=lambda e: np.hypot(e["y"] - py, ((e["x"] - px + w / 2) % w) - w / 2), default=None)
                dist = float(np.hypot(best["y"] - py, ((best["x"] - px + w / 2) % w) - w / 2)) if best else None
                occulted, radii = disk_crossings(r, im["alpha"], im["psi"])
                row = dict(k=im["k"], side=im["side"], mu=im["mu"], predicted_flux=im["mu"] * flux, px=[float(py), float(px)],
                           plane_crossing_radii=radii, crosses_disk=occulted)
                if best is not None and dist < 3.0:
                    best["used"] = True
                    row.update(matched=True, offset_px=dist, rendered_over_predicted=best["flux"] / (im["mu"] * flux))
                else:
                    row.update(matched=False, nearest_px=dist)
                rows.append(row)
            result[f"{state} {sname}"] = dict(radius=r, critical_alpha_deg=float(np.degrees(table.ac)), table_monotone=table.monotone,
                                              star_flux=flux, predicted=rows,
                                              unmatched_rendered=[e for e in rendered if not e["used"]],
                                              rendered_total_over_predicted_total=sum(e["flux"] for e in rendered) / max(sum(x["predicted_flux"] for x in rows), 1e-30))
            print(state, sname, json.dumps({k: v for k, v in result[f"{state} {sname}"].items() if k != "predicted"})[:400], flush=True)
            for row in rows:
                print("   ", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items() if k != "px"}), flush=True)
    return result


def workload():
    from cosmic_engine import sky_catalogue as SC
    a = SC.build(SC.preset("sky02"))
    bp = a.bright[0].reshape(-1, 4)
    s = bp[:, :3].astype(float)
    s = s[np.linalg.norm(s, axis=1) > 0.5]
    s /= np.linalg.norm(s, axis=1, keepdims=True)
    out = {}
    for state in ("14", "photon-sphere", "horizon", "interior", "end"):
        r = radius(state)
        t0 = time.perf_counter(); table = Table(r); t1 = time.perf_counter()
        imgs = images(table, s, kmax=2); t2 = time.perf_counter()
        mus = np.array([i["mu"] for i in imgs])
        phis = np.arccos(np.clip(s[:, 2], -1, 1))
        out[state] = dict(radius=r, stars=int(s.shape[0]), table_s=t1 - t0, inversion_s=t2 - t1, images=len(imgs),
                          images_per_order={str(k): int(sum(1 for i in imgs if i["k"] == k)) for k in range(3)},
                          mu_over_10=int((mus > 10).sum()), mu_p50_p99_max=[float(x) for x in np.percentile(mus, [50, 99, 100])],
                          stars_within_1deg_of_axis=int((np.minimum(phis, pi - phis) < np.radians(1.0)).sum()))
        print("workload", state, json.dumps(out[state]), flush=True)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = dict(validation=validate(), workload=workload())
    (OUT / "forward.json").write_text(json.dumps(result, indent=1, default=float))


if __name__ == "__main__":
    main()
